/* test_gpt_c_cfg.c - 通宵活F：C 侧参数化 GPT 推理（维度从 config_d512_l8.json 读取）
 *
 * 与 test_gpt_c.c 的区别：
 *   1) D/L/N_HEAD/BLOCK/V 不再编译期写死，从 config JSON（默认 config_d512_l8.json）读取；
 *   2) 全部张量动态分配（malloc），支持 D384/L6 与 D512/L8 两种架构；
 *   3) 权重加载时读取 bin 头部真实 v/d/l，与配置不一致则打印卡点并优雅退出（不崩、不越界）；
 *   4) MLP 中间宽度 = 4*D（D384→1536，D512→2048）。
 *
 * 用法：
 *   test_gpt_c_cfg.exe                     # 默认 config_d512_l8.json
 *   test_gpt_c_cfg.exe --config <json>     # 指定配置
 *   test_gpt_c_cfg.exe --dims 384,6,6      # 覆盖 D,L,N_HEAD（用于现有 D384/L6 权重验证动态路径）
 * 必须 cd 到 c\ 目录运行（vocab/weights 相对路径与旧程序一致）。
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>

/* ---- 配置（运行时读取） ---- */
static int V = 4420;
static int D = 384;
static int L = 6;
static int N_HEAD = 6;
static int BLOCK = 384;
static int D_HEAD = 64;

/* 简易 JSON 数值提取："key": <number> */
static int json_get_int(const char *json, const char *key, int def) {
    const char *p = strstr(json, key);
    if (!p) return def;
    p = strchr(p, ':'); if (!p) return def;
    p++;
    while (*p == ' ' || *p == '\t') p++;
    if (*p == '-') p++;
    if (*p < '0' || *p > '9') return def;
    return atoi(p);
}

/* 简易 JSON 科学计数提取（LR 等不需要，只取整数参数） */

static int load_config(const char *path, const char *dims_override) {
    if (dims_override) {
        int d, l, nh;
        if (sscanf(dims_override, "%d,%d,%d", &d, &l, &nh) == 3) {
            D = d; L = l; N_HEAD = nh; D_HEAD = D / N_HEAD;
            printf("[cfg] dims override: D=%d L=%d N_HEAD=%d D_HEAD=%d\n", D, L, N_HEAD, D_HEAD);
            return 0;
        }
        fprintf(stderr, "[cfg] --dims 格式错误，应为 D,L,N_HEAD\n");
        return -1;
    }
    FILE *f = fopen(path, "r");
    if (!f) {
        fprintf(stderr, "[cfg] 打开配置失败 %s（按默认 D=%d/L=%d 继续）\n", path, D, L);
        return 0;
    }
    long sz;
    fseek(f, 0, SEEK_END); sz = ftell(f); fseek(f, 0, SEEK_SET);
    char *buf = malloc((size_t)sz + 1);
    size_t got = fread(buf, 1, (size_t)sz, f);
    buf[got] = 0; fclose(f);
    V = json_get_int(buf, "V", V);
    D = json_get_int(buf, "D", D);
    L = json_get_int(buf, "L", L);
    N_HEAD = json_get_int(buf, "N_HEAD", N_HEAD);
    BLOCK = json_get_int(buf, "BLOCK", BLOCK);
    D_HEAD = D / N_HEAD;
    printf("[cfg] %s: V=%d D=%d L=%d N_HEAD=%d BLOCK=%d D_HEAD=%d\n",
           path, V, D, L, N_HEAD, BLOCK, D_HEAD);
    free(buf);
    return 0;
}

/* ---- 权重（动态分配） ---- */
static float *wte, *wpe;
static float **layer_w;   /* L*12 个块 */
static float *lnf_w, *lnf_b;
static float *buf;

static int load_weights(const char *path) {
    FILE *f = fopen(path, "rb");
    if (!f) { printf("[w] open fail %s\n", path); return -1; }
    char magic[6]; int v, d, l, b, n;
    if (fread(magic, 1, 6, f) != 6) { fclose(f); return -1; }
    fread(&v, 4, 1, f); fread(&d, 4, 1, f); fread(&l, 4, 1, f);
    fread(&b, 4, 1, f); fread(&n, 4, 1, f);
    printf("[w] magic=%.*s V=%d D=%d L=%d tensors=%d\n", 6, magic, v, d, l, n);

    /* 维度校验：配置与权重必须一致 */
    if (v != V || d != D || l != L) {
        printf("[w] 卡点：权重维度 (V=%d,D=%d,L=%d) 与配置 (V=%d,D=%d,L=%d) 不匹配；\n", v, d, l, V, D, L);
        printf("[w]      D512/L8 的 C 侧权重 bin 尚未导出（训练停 step3700，只有 .pt checkpoint），\n");
        printf("[w]      需先对 d512_l8_step*.pt 跑 export_weights_v4 生成 weights_c 格式 bin 再跑。\n");
        fclose(f);
        return -2; /* 卡点，非崩溃 */
    }

    int idx = 0, tlen;
    fread(&tlen, 4, 1, f); wte = malloc((size_t)tlen*4); fread(wte, 4, tlen, f); idx++;
    fread(&tlen, 4, 1, f); wpe = malloc((size_t)tlen*4); fread(wpe, 4, tlen, f); idx++;

    layer_w = malloc(sizeof(float*) * (size_t)L * 12);
    for (int i = 0; i < L; i++) {
        for (int j = 0; j < 12; j++) {
            fread(&tlen, 4, 1, f);
            layer_w[i*12+j] = malloc((size_t)tlen*4);
            fread(layer_w[i*12+j], 4, tlen, f);
            idx++;
        }
    }
    fread(&tlen, 4, 1, f); lnf_w = malloc((size_t)tlen*4); fread(lnf_w, 4, tlen, f); idx++;
    fread(&tlen, 4, 1, f); lnf_b = malloc((size_t)tlen*4); fread(lnf_b, 4, tlen, f); idx++;
    fclose(f);
    printf("[w] loaded %d tensors (dynamic dims)\n", idx);
    return 0;
}

/* ---- 字符级 tokenizer（同旧版） ---- */
static int *tok_id;
static char (*tok_char)[8];
static int vocab_n;

static int load_vocab(const char *path) {
    FILE *f = fopen(path, "r");
    if (!f) { fprintf(stderr, "[tok] open fail %s\n", path); return -1; }
    tok_id = calloc((size_t)V, sizeof(int));
    tok_char = calloc((size_t)V, 8);
    char line[64]; vocab_n = 0;
    while (fgets(line, sizeof(line), f)) {
        char *tab = strchr(line, '\t'); if (!tab) continue;
        *tab = 0; int id = atoi(tab+1);
        if (id >= V) continue;
        strncpy(tok_char[id], line, 7);
        vocab_n = vocab_n > id ? vocab_n : id+1;
    }
    fclose(f);
    printf("[tok] %d tokens\n", vocab_n);
    return 0;
}

static int encode_char(const char *text, int *ids, int maxn) {
    int n = 0; const unsigned char *p = (const unsigned char*)text;
    while (*p && n < maxn) {
        int cl = (*p<0x80)?1:(*p<0xE0)?2:(*p<0xF0)?3:4;
        char ch[8]={0}; memcpy(ch, p, cl);
        int found = -1;
        for (int i = 3; i < vocab_n; i++) if (strcmp(tok_char[i], ch)==0) { found=i; break; }
        ids[n++] = found>=0 ? found : 2;
        p += cl;
    }
    return n;
}

/* ---- GPT forward（参数化维度） ---- */
static float *last_logits;

static void gpt_forward(int *ids, int len) {
    float *h = malloc((size_t)BLOCK * D * 4);        /* h[t][d] */
    for (int t = 0; t < len; t++) {
        for (int i = 0; i < D; i++)
            h[t*D+i] = wte[ids[t]*D+i] + wpe[t*D+i];
    }

    float *q = malloc((size_t)D*4);
    float *k_all = malloc((size_t)BLOCK*D*4);
    float *v_all = malloc((size_t)BLOCK*D*4);
    float *attn_out = calloc((size_t)D, 4);
    float *scores = malloc((size_t)BLOCK*4);
    float *attn_proj = malloc((size_t)D*4);
    float *h2 = malloc((size_t)D*4);
    float *mlp1 = malloc((size_t)(4*D)*4);
    float *mlp2 = malloc((size_t)D*4);

    for (int layer = 0; layer < L; layer++) {
        float *qkv_w = layer_w[layer*12+0];
        float *qkv_b = layer_w[layer*12+1];
        float *out_w = layer_w[layer*12+2];
        float *out_b = layer_w[layer*12+3];
        float *l1_w = layer_w[layer*12+4]; float *l1_b = layer_w[layer*12+5];
        float *l2_w = layer_w[layer*12+6]; float *l2_b = layer_w[layer*12+7];
        float *n1_w = layer_w[layer*12+8]; float *n1_b = layer_w[layer*12+9];
        float *n2_w = layer_w[layer*12+10]; float *n2_b = layer_w[layer*12+11];

        int t = len - 1;
        for (int i = 0; i < 3*D; i++) {
            float s = 0;
            for (int j = 0; j < D; j++) s += h[t*D+j] * qkv_w[i*D+j];
            if (i < D) q[i] = s + qkv_b[i];
        }
        for (int ti = 0; ti < len; ti++) {
            for (int i = 0; i < D; i++) {
                float sk=0, sv=0;
                for (int j = 0; j < D; j++) {
                    sk += h[ti*D+j] * qkv_w[(D+i)*D+j];
                    sv += h[ti*D+j] * qkv_w[(2*D+i)*D+j];
                }
                k_all[ti*D+i] = sk + qkv_b[D+i];
                v_all[ti*D+i] = sv + qkv_b[2*D+i];
            }
        }

        memset(attn_out, 0, (size_t)D*4);
        float scale = 1.0f / sqrtf((float)D_HEAD);
        for (int hh = 0; hh < N_HEAD; hh++) {
            int off = hh * D_HEAD;
            for (int ti = 0; ti < len; ti++) {
                float s = 0;
                for (int i = 0; i < D_HEAD; i++) s += q[off+i] * k_all[ti*D+off+i];
                scores[ti] = s * scale;
            }
            float mx = scores[0];
            for (int ti = 1; ti < len; ti++) if (scores[ti]>mx) mx=scores[ti];
            float ss = 0;
            for (int ti = 0; ti < len; ti++) { scores[ti] = expf(scores[ti]-mx); ss += scores[ti]; }
            for (int ti = 0; ti < len; ti++) scores[ti] /= ss;
            for (int i = 0; i < D_HEAD; i++) {
                float s = 0;
                for (int ti = 0; ti < len; ti++) s += scores[ti] * v_all[ti*D+off+i];
                attn_out[off+i] = s;
            }
        }
        for (int i = 0; i < D; i++) {
            float s = out_b[i];
            for (int j = 0; j < D; j++) s += attn_out[j] * out_w[i*D+j];
            attn_proj[i] = s;
        }
        for (int i = 0; i < D; i++) h2[i] = h[t*D+i] + attn_proj[i];
        float mean=0, var=0;
        for (int i=0;i<D;i++) mean+=h2[i]; mean/=D;
        for (int i=0;i<D;i++) var+=(h2[i]-mean)*(h2[i]-mean); var/=D;
        for (int i=0;i<D;i++) h2[i]=(h2[i]-mean)/(sqrtf(var+1e-5f))*n1_w[i]+n1_b[i];

        int M = 4*D;
        for (int i=0;i<M;i++) {
            float s=l1_b[i];
            for (int j=0;j<D;j++) s+=h2[j]*l1_w[i*D+j];
            mlp1[i] = s>0 ? s : 0;
        }
        for (int i=0;i<D;i++) {
            float s=l2_b[i];
            for (int j=0;j<M;j++) s+=mlp1[j]*l2_w[i*M+j];
            mlp2[i]=s;
        }
        for (int i=0;i<D;i++) h[t*D+i] = h2[i] + mlp2[i];
        mean=0; var=0;
        for (int i=0;i<D;i++) mean+=h[t*D+i]; mean/=D;
        for (int i=0;i<D;i++) var+=(h[t*D+i]-mean)*(h[t*D+i]-mean); var/=D;
        for (int i=0;i<D;i++) h[t*D+i]=(h[t*D+i]-mean)/(sqrtf(var+1e-5f))*n2_w[i]+n2_b[i];
    }

    float mean=0, var=0;
    for (int i=0;i<D;i++) mean+=h[(len-1)*D+i]; mean/=D;
    for (int i=0;i<D;i++) var+=(h[(len-1)*D+i]-mean)*(h[(len-1)*D+i]-mean); var/=D;
    float *final = malloc((size_t)D*4);
    for (int i=0;i<D;i++) final[i]=(h[(len-1)*D+i]-mean)/(sqrtf(var+1e-5f))*lnf_w[i]+lnf_b[i];

    float *logits = malloc((size_t)V*4);
    for (int vv=0; vv<V; vv++) {
        float s=0;
        for (int i=0;i<D;i++) s+=final[i]*wte[vv*D+i];
        logits[vv]=s;
    }
    last_logits = logits;

    free(final); free(h); free(q); free(k_all); free(v_all);
    free(attn_out); free(scores); free(attn_proj); free(h2);
    free(mlp1); free(mlp2);
}

int main(int argc, char **argv) {
    const char *config_path = "../../../models/loveai_gpt/config_d512_l8.json";
    const char *dims_override = NULL;
    const char *weights_path = "../../../models/loveai_gpt/weights_c_v4.bin";
    const char *vocab_path = "../../../models/loveai_gpt/vocab_char.txt";

    for (int i = 1; i < argc; i++) {
        if (strcmp(argv[i], "--config") == 0 && i+1 < argc) config_path = argv[++i];
        else if (strcmp(argv[i], "--dims") == 0 && i+1 < argc) dims_override = argv[++i];
        else if (strcmp(argv[i], "--weights") == 0 && i+1 < argc) weights_path = argv[++i];
        else if (strcmp(argv[i], "--vocab") == 0 && i+1 < argc) vocab_path = argv[++i];
        else if (strcmp(argv[i], "--help") == 0) {
            printf("用法: test_gpt_c_cfg [--config <json>] [--dims D,L,N_HEAD] [--weights <bin>] [--vocab <txt>]\n");
            return 0;
        }
    }

    if (load_config(config_path, dims_override) != 0) return 1;

    printf("[main] loading weights %s ...\n", weights_path);
    int wrc = load_weights(weights_path);
    if (wrc == -2) return 0;   /* 维度卡点：已打印说明，正常退出（非崩溃） */
    if (wrc != 0) return 1;

    printf("[main] loading vocab %s ...\n", vocab_path);
    if (load_vocab(vocab_path) != 0) return 1;
    printf("[main] vocab_n=%d\n", vocab_n);

    const char *tests[] = {
        "你好 在吗",
        "今天好累啊",
        "你在干嘛",
        "我们周末去看电影吧",
        "我想你了",
    };

    for (int t = 0; t < 5; t++) {
        int *ids = malloc((size_t)BLOCK * 4);
        int len = encode_char(tests[t], ids, BLOCK);
        printf("\n[输入] %s\n", tests[t]);

        char output[512] = {0};
        int out_len = 0;
        for (int step = 0; step < 50; step++) {
            gpt_forward(ids, len);
            int best = 0; float best_v = -1e9f;
            for (int vv = 3; vv < V; vv++) {
                if (last_logits[vv] > best_v) { best_v = last_logits[vv]; best = vv; }
            }
            strncat(output, tok_char[best], sizeof(output)-strlen(output)-1);
            ids[len] = best;
            len++;
            if (len >= BLOCK) break;
        }
        printf("[C输出] %s\n", output);
        free(ids); free(last_logits);
    }
    return 0;
}
