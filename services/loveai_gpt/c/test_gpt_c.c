/* test_gpt_c.c - C 纯 C GPT 推理（weights_c_v4.bin + 字符级 tokenizer）
 * 单 token greedy decode，验证 C 侧真推理
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>

#define V 4420
#define D 384
#define L 6
#define N_HEAD 6
#define BLOCK 384
#define D_HEAD (D/N_HEAD)  // 64

// 权重指针
static float *wte, *wpe;
static float *layer_w[L][12]; // 每层12个权重块
static float *lnf_w, *lnf_b;

static float *buf;

// --- 矩阵工具 ---
static void matmul(float *out, float *a, float *b, int M, int N, int K) {
    for (int i = 0; i < M; i++) {
        for (int j = 0; j < N; j++) {
            float s = 0;
            for (int k = 0; k < K; k++) s += a[i*K+k] * b[k*N+j];
            out[i*N+j] = s;
        }
    }
}

// --- 加载权重 ---
static int load_weights(const char *path) {
    FILE *f = fopen(path, "rb");
    if (!f) { printf("open fail %s\n", path); return -1; }
    char magic[6]; int v,d,l,b,n;
    fread(magic, 1, 6, f);
    fread(&v, 4, 1, f); fread(&d, 4, 1, f); fread(&l, 4, 1, f);
    fread(&b, 4, 1, f); fread(&n, 4, 1, f);
    printf("[w] magic=%.*s V=%d D=%d L=%d tensors=%d\n", 6, magic, v, d, l, n);

    int idx = 0;
    int tlen;
    fread(&tlen, 4, 1, f); wte = malloc(tlen*4); fread(wte, 4, tlen, f); idx++;
    fread(&tlen, 4, 1, f); wpe = malloc(tlen*4); fread(wpe, 4, tlen, f); idx++;

    for (int i = 0; i < L; i++) {
        for (int j = 0; j < 12; j++) {
            fread(&tlen, 4, 1, f);
            layer_w[i][j] = malloc(tlen*4);
            fread(layer_w[i][j], 4, tlen, f);
            idx++;
        }
    }
    fread(&tlen, 4, 1, f); lnf_w = malloc(tlen*4); fread(lnf_w, 4, tlen, f);
    fread(&tlen, 4, 1, f); lnf_b = malloc(tlen*4); fread(lnf_b, 4, tlen, f);
    fclose(f);
    printf("[w] loaded %d tensors\n", idx);
    return 0;
}

// --- 字符级 tokenizer ---
static int tok_id[V];
static char tok_char[V][8];
static int vocab_n;

static int load_vocab(const char *path) {
    FILE *f = fopen(path, "r");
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

// --- GPT forward（只跑最后一个位置的 next-token logits） ---
static float *last_logits;

static void gpt_forward(int *ids, int len) {
    // embedding: h[t] = wte[ids[t]] + wpe[t]
    static float h[BLOCK*D];
    for (int t = 0; t < len; t++) {
        for (int i = 0; i < D; i++)
            h[t*D+i] = wte[ids[t]*D+i] + wpe[t*D+i];
    }

    for (int layer = 0; layer < L; layer++) {
        float *qkv_w = layer_w[layer][0]; // [3D, D]
        float *qkv_b = layer_w[layer][1]; // [3D]
        float *out_w = layer_w[layer][2]; // [D, D]
        float *out_b = layer_w[layer][3]; // [D]
        float *l1_w = layer_w[layer][4]; float *l1_b = layer_w[layer][5];
        float *l2_w = layer_w[layer][6]; float *l2_b = layer_w[layer][7];
        float *n1_w = layer_w[layer][8]; float *n1_b = layer_w[layer][9];
        float *n2_w = layer_w[layer][10]; float *n2_b = layer_w[layer][11];

        // self-attention（只算最后位置 t=len-1）
        int t = len - 1;
        static float q[D], k_all[BLOCK*D], v_all[BLOCK*D];
        // Q for last position
        for (int i = 0; i < 3*D; i++) {
            float s = 0;
            for (int j = 0; j < D; j++) s += h[t*D+j] * qkv_w[i*D+j];
            // qkv split: first D = Q
            if (i < D) q[i] = s + qkv_b[i];
        }
        // K, V for all positions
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

        // attention（6 heads）
        static float attn_out[D]; memset(attn_out, 0, D*sizeof(float));
        float scale = 1.0f / sqrtf((float)D_HEAD);
        for (int hh = 0; hh < N_HEAD; hh++) {
            int off = hh * D_HEAD;
            float scores[BLOCK];
            for (int ti = 0; ti < len; ti++) {
                float s = 0;
                for (int i = 0; i < D_HEAD; i++) s += q[off+i] * k_all[ti*D+off+i];
                scores[ti] = s * scale;
            }
            // softmax
            float mx = scores[0];
            for (int ti = 1; ti < len; ti++) if (scores[ti]>mx) mx=scores[ti];
            float ss = 0;
            for (int ti = 0; ti < len; ti++) { scores[ti] = expf(scores[ti]-mx); ss += scores[ti]; }
            for (int ti = 0; ti < len; ti++) scores[ti] /= ss;
            // weighted sum
            for (int i = 0; i < D_HEAD; i++) {
                float s = 0;
                for (int ti = 0; ti < len; ti++) s += scores[ti] * v_all[ti*D+off+i];
                attn_out[off+i] = s;
            }
        }
        // out_proj
        static float attn_proj[D];
        for (int i = 0; i < D; i++) {
            float s = out_b[i];
            for (int j = 0; j < D; j++) s += attn_out[j] * out_w[i*D+j];
            attn_proj[i] = s;
        }
        // residual + norm1
        static float h2[D];
        for (int i = 0; i < D; i++) h2[i] = h[t*D+i] + attn_proj[i];
        float mean=0,var=0;
        for (int i=0;i<D;i++) mean+=h2[i]; mean/=D;
        for (int i=0;i<D;i++) var+=(h2[i]-mean)*(h2[i]-mean); var/=D;
        for (int i=0;i<D;i++) h2[i]=(h2[i]-mean)/(sqrtf(var+1e-5f))*n1_w[i]+n1_b[i];

        // MLP: linear1 -> relu -> linear2
        static float mlp1[1536];
        for (int i=0;i<1536;i++) {
            float s=l1_b[i];
            for (int j=0;j<D;j++) s+=h2[j]*l1_w[i*D+j];
            mlp1[i] = s>0 ? s : 0;  // ReLU
        }
        static float mlp2[D];
        for (int i=0;i<D;i++) {
            float s=l2_b[i];
            for (int j=0;j<1536;j++) s+=mlp1[j]*l2_w[i*1536+j];
            mlp2[i]=s;
        }
        // residual + norm2
        for (int i=0;i<D;i++) h[t*D+i] = h2[i] + mlp2[i];
        mean=0;var=0;
        for (int i=0;i<D;i++) mean+=h[t*D+i]; mean/=D;
        for (int i=0;i<D;i++) var+=(h[t*D+i]-mean)*(h[t*D+i]-mean); var/=D;
        for (int i=0;i<D;i++) h[t*D+i]=(h[t*D+i]-mean)/(sqrtf(var+1e-5f))*n2_w[i]+n2_b[i];
    }

    // ln_f + lm_head (tied wte)
    float mean=0,var=0;
    for (int i=0;i<D;i++) mean+=h[(len-1)*D+i]; mean/=D;
    for (int i=0;i<D;i++) var+=(h[(len-1)*D+i]-mean)*(h[(len-1)*D+i]-mean); var/=D;
    static float final[D];
    for (int i=0;i<D;i++) final[i]=(h[(len-1)*D+i]-mean)/(sqrtf(var+1e-5f))*lnf_w[i]+lnf_b[i];

    // logits = final @ wte.T
    static float logits[V];
    for (int v=0;v<V;v++) {
        float s=0;
        for (int i=0;i<D;i++) s+=final[i]*wte[v*D+i];
        logits[v]=s;
    }
    last_logits = logits;
}

int main() {
    printf("[main] loading weights...\n");
    load_weights("../../../models/loveai_gpt/weights_c_v4.bin");
    printf("[main] loading vocab...\n");
    load_vocab("../../../models/loveai_gpt/vocab_char.txt");
    printf("[main] vocab_n=%d\n", vocab_n);

    const char *tests[] = {
        "你好 在吗",
        "今天好累啊",
        "你在干嘛",
        "我们周末去看电影吧",
        "我想你了",
    };

    for (int t = 0; t < 5; t++) {
        int ids[BLOCK];
        int len = encode_char(tests[t], ids, BLOCK);
        printf("\n[输入] %s\n", tests[t]);

        char output[256] = {0};
        int out_len = 0;
        for (int step = 0; step < 50; step++) {
            gpt_forward(ids, len);
            // greedy: skip pad(0) and unk(2)
            int best = 0; float best_v = -1e9;
            for (int v = 3; v < V; v++) {
                if (last_logits[v] > best_v) { best_v = last_logits[v]; best = v; }
            }
            strncat(output, tok_char[best], sizeof(output)-strlen(output)-1);
            // append and shift
            ids[len] = best;
            len++;
            if (len >= BLOCK) break;
        }
        printf("[C输出] %s\n", output);
    }
    return 0;
}
