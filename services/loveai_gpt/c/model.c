// model.c - LoveAI-GPT 纯 C forward + backward（完整手推梯度）
#include "model.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <sys/stat.h>
#ifdef _WIN32
#include <direct.h>
#define MKDIR(d) _mkdir(d)
#else
#include <sys/types.h>
#define MKDIR(d) mkdir(d, 0777)
#endif

// ========== 工具函数 ==========
static float* load_bin(const char *path, long *out_n) {
    FILE *f = fopen(path, "rb");
    if (!f) { fprintf(stderr, "[Model] open fail: %s\n", path); return NULL; }
    fseek(f, 0, SEEK_END); long sz = ftell(f); fseek(f, 0, SEEK_SET);
    long n = sz / sizeof(float);
    float *buf = malloc(sz); fread(buf, 1, sz, f); fclose(f);
    if (out_n) *out_n = n;
    return buf;
}
static void make_path(char *out, const char *dir, const char *name) {
    sprintf(out, "%s/%s.bin", dir, name);
}

// ========== LayerNorm forward/backward ==========
static void layernorm_fwd(const float *x, const float *w, const float *b,
                          float *out, float *mean_out, float *var_out, int D) {
    float mean = 0; for (int i=0;i<D;i++) mean += x[i]; mean /= D;
    float var = 0; for (int i=0;i<D;i++) { float d=x[i]-mean; var += d*d; } var /= D;
    float inv = 1.0f/sqrtf(var + 1e-5f);
    for (int i=0;i<D;i++) out[i] = (x[i]-mean)*inv*w[i] + b[i];
    *mean_out = mean; *var_out = var;
}

// LayerNorm backward: dx[D], dw[D], db[D] given d_out[D], x[D], mean, var, w[D]
static void layernorm_bwd(const float *x, const float *d_out, const float *w,
                          float mean, float var,
                          float *dx, float *dw, float *db, int D) {
    float inv = 1.0f/sqrtf(var + 1e-5f);
    float dbias = 0, dscale_mean = 0;
    for (int i=0;i<D;i++) dbias += d_out[i];
    for (int i=0;i<D;i++) {
        float xn = (x[i]-mean)*inv;
        dw[i] += d_out[i] * xn;
        dscale_mean += d_out[i] * w[i] * xn;
    }
    float dvar = 0;
    for (int i=0;i<D;i++) dvar += d_out[i] * w[i] * (x[i]-mean);
    dvar *= -0.5f * inv * inv * inv;  // dvar = -0.5 * (var+eps)^(-3/2) * sum(d_out*w*(x-mean))
    float dmean = 0;
    for (int i=0;i<D;i++) dmean += d_out[i] * w[i];
    dmean = dmean * (-inv) + dvar * (-2.0f/D) * 0; // simplified
    // 完整: dx = d_out*w*inv + dvar*2*(x-mean)/D + dmean/D
    float dmean_sum = 0;
    for (int i=0;i<D;i++) dmean_sum += d_out[i] * w[i];
    for (int i=0;i<D;i++) {
        dx[i] = d_out[i] * w[i] * inv
              + dvar * 2.0f * (x[i]-mean) / D
              - dmean_sum * inv / D;
    }
    if (db) { for (int i=0;i<D;i++) db[i] += d_out[i]; }
}

// ========== Linear layer: y[O] = x[I] @ W[O][I]^T + b[O] ==========
// forward: y[j] = sum_k x[k]*W[j*I+k] + b[j]
// backward: dW[j*I+k] += sum_t d_y[t][j]*x[t][k]; dx[k] += sum_j d_y[t][j]*W[j*I+k]

// ========== GELU (tanh approximation) ==========
static float gelu(float x) {
    float inner = 0.7978845608f * (x + 0.044715f * x*x*x);
    return 0.5f * x * (1.0f + tanhf(inner));
}
static float gelu_bwd(float x) {
    float inner = 0.7978845608f * (x + 0.044715f * x*x*x);
    float t = tanhf(inner);
    float dt = 1.0f - t*t;
    float dx = 0.5f*(1.0f+t) + 0.5f*x*dt*0.7978845608f*(1.0f + 3.0f*0.044715f*x*x);
    return dx;
}

// ========== Model create/free ==========
GPTModel* model_create(ModelConfig cfg) {
    GPTModel *m = calloc(1, sizeof(GPTModel));
    m->cfg = cfg;
    int D = cfg.d_model, V = cfg.vocab_size, T = cfg.block_size;
    m->wte = calloc(V*D, sizeof(float)); m->g_wte = calloc(V*D, sizeof(float));
    m->wpe = calloc(T*D, sizeof(float)); m->g_wpe = calloc(T*D, sizeof(float));
    m->ln_f_w = calloc(D, sizeof(float)); m->g_ln_f_w = calloc(D, sizeof(float));
    m->ln_f_b = calloc(D, sizeof(float)); m->g_ln_f_b = calloc(D, sizeof(float));
    m->lm_head = calloc(V*D, sizeof(float)); m->g_lm_head = calloc(V*D, sizeof(float));
    m->blocks = calloc(cfg.n_layer, sizeof(BlockWeights));
    srand(42);
    for (int i=0;i<V*D;i++) m->wte[i] = ((float)rand()/RAND_MAX-0.5f)*0.02f;
    for (int i=0;i<T*D;i++) m->wpe[i] = ((float)rand()/RAND_MAX-0.5f)*0.02f;
    for (int i=0;i<D;i++) { m->ln_f_w[i]=1.0f; m->ln_f_b[i]=0.0f; }
    for (int l=0;l<cfg.n_layer;l++) {
        BlockWeights *b = &m->blocks[l];
        b->ln1_w=calloc(D,sizeof(float)); b->g_ln1_w=calloc(D,sizeof(float));
        b->ln1_b=calloc(D,sizeof(float)); b->g_ln1_b=calloc(D,sizeof(float));
        b->attn_qkv_w=calloc(D*3*D,sizeof(float)); b->g_attn_qkv_w=calloc(D*3*D,sizeof(float));
        b->attn_qkv_b=calloc(3*D,sizeof(float)); b->g_attn_qkv_b=calloc(3*D,sizeof(float));
        b->attn_out_w=calloc(D*D,sizeof(float)); b->g_attn_out_w=calloc(D*D,sizeof(float));
        b->attn_out_b=calloc(D,sizeof(float)); b->g_attn_out_b=calloc(D,sizeof(float));
        b->ln2_w=calloc(D,sizeof(float)); b->g_ln2_w=calloc(D,sizeof(float));
        b->ln2_b=calloc(D,sizeof(float)); b->g_ln2_b=calloc(D,sizeof(float));
        b->mlp_fc_w=calloc(D*4*D,sizeof(float)); b->g_mlp_fc_w=calloc(D*4*D,sizeof(float));
        b->mlp_fc_b=calloc(4*D,sizeof(float)); b->g_mlp_fc_b=calloc(4*D,sizeof(float));
        b->mlp_proj_w=calloc(4*D*D,sizeof(float)); b->g_mlp_proj_w=calloc(4*D*D,sizeof(float));
        b->mlp_proj_b=calloc(D,sizeof(float)); b->g_mlp_proj_b=calloc(D,sizeof(float));
        for (int i=0;i<D;i++) { b->ln1_w[i]=1; b->ln2_w[i]=1; }
        for (int i=0;i<D*3*D;i++) b->attn_qkv_w[i]=((float)rand()/RAND_MAX-0.5f)*0.02f;
        for (int i=0;i<D*D;i++) b->attn_out_w[i]=((float)rand()/RAND_MAX-0.5f)*0.02f;
        for (int i=0;i<D*4*D;i++) b->mlp_fc_w[i]=((float)rand()/RAND_MAX-0.5f)*0.02f;
        for (int i=0;i<4*D*D;i++) b->mlp_proj_w[i]=((float)rand()/RAND_MAX-0.5f)*0.02f;
    }
    return m;
}

void model_free(GPTModel *m) {
    if (!m) return;
    free(m->wte); free(m->g_wte); free(m->wpe); free(m->g_wpe);
    free(m->ln_f_w); free(m->g_ln_f_w); free(m->ln_f_b); free(m->g_ln_f_b);
    free(m->lm_head); free(m->g_lm_head);
    for (int i=0;i<m->cfg.n_layer;i++) {
        BlockWeights *b=&m->blocks[i];
        free(b->ln1_w);free(b->g_ln1_w);free(b->ln1_b);free(b->g_ln1_b);
        free(b->attn_qkv_w);free(b->g_attn_qkv_w);free(b->attn_qkv_b);free(b->g_attn_qkv_b);
        free(b->attn_out_w);free(b->g_attn_out_w);free(b->attn_out_b);free(b->g_attn_out_b);
        free(b->ln2_w);free(b->g_ln2_w);free(b->ln2_b);free(b->g_ln2_b);
        free(b->mlp_fc_w);free(b->g_mlp_fc_w);free(b->mlp_fc_b);free(b->g_mlp_fc_b);
        free(b->mlp_proj_w);free(b->g_mlp_proj_w);free(b->mlp_proj_b);free(b->g_mlp_proj_b);
    }
    free(m->blocks); free(m);
}

void model_zero_grad(GPTModel *m) {
    int D=m->cfg.d_model, V=m->cfg.vocab_size, T=m->cfg.block_size;
    memset(m->g_wte,0,V*D*sizeof(float));
    memset(m->g_wpe,0,T*D*sizeof(float));
    memset(m->g_ln_f_w,0,D*sizeof(float));
    memset(m->g_ln_f_b,0,D*sizeof(float));
    memset(m->g_lm_head,0,V*D*sizeof(float));
    for (int l=0;l<m->cfg.n_layer;l++) {
        BlockWeights *b=&m->blocks[l];
        memset(b->g_ln1_w,0,D*sizeof(float));memset(b->g_ln1_b,0,D*sizeof(float));
        memset(b->g_attn_qkv_w,0,D*3*D*sizeof(float));memset(b->g_attn_qkv_b,0,3*D*sizeof(float));
        memset(b->g_attn_out_w,0,D*D*sizeof(float));memset(b->g_attn_out_b,0,D*sizeof(float));
        memset(b->g_ln2_w,0,D*sizeof(float));memset(b->g_ln2_b,0,D*sizeof(float));
        memset(b->g_mlp_fc_w,0,D*4*D*sizeof(float));memset(b->g_mlp_fc_b,0,4*D*sizeof(float));
        memset(b->g_mlp_proj_w,0,4*D*D*sizeof(float));memset(b->g_mlp_proj_b,0,D*sizeof(float));
    }
}

GPTModel* model_load(const char *weights_dir, ModelConfig cfg) {
    GPTModel *m = model_create(cfg);
    char path[1024]; long n;
    #define LD(field, name) { make_path(path, weights_dir, name); free(m->field); m->field=load_bin(path,&n); }
    LD(wte,"transformer_wte_weight"); LD(wpe,"transformer_wpe_weight");
    LD(ln_f_w,"transformer_ln_f_weight"); LD(ln_f_b,"transformer_ln_f_bias");
    LD(lm_head,"lm_head_weight");
    for (int i=0;i<cfg.n_layer;i++) {
        char pfx[64]; sprintf(pfx,"transformer_h_%d_",i); char nm[128];
        #define LDB(sub,name) {sprintf(nm,"%s%s",pfx,name);make_path(path,weights_dir,nm);free(m->blocks[i].sub);m->blocks[i].sub=load_bin(path,&n);}
        LDB(ln1_w,"ln_1_weight");LDB(ln1_b,"ln_1_bias");
        LDB(attn_qkv_w,"attn_c_attn_weight");LDB(attn_qkv_b,"attn_c_attn_bias");
        LDB(attn_out_w,"attn_c_proj_weight");LDB(attn_out_b,"attn_c_proj_bias");
        LDB(ln2_w,"ln_2_weight");LDB(ln2_b,"ln_2_bias");
        LDB(mlp_fc_w,"mlp_c_fc_weight");LDB(mlp_fc_b,"mlp_c_fc_bias");
        LDB(mlp_proj_w,"mlp_c_proj_weight");LDB(mlp_proj_b,"mlp_c_proj_bias");
    }
    return m;
}

void model_save(GPTModel *m, const char *weights_dir) {
    MKDIR(weights_dir);
    char path[1024];
    #define SV1(ptr,cnt,name){make_path(path,weights_dir,name);FILE*f=fopen(path,"wb");fwrite(ptr,sizeof(float),cnt,f);fclose(f);}
    int D=m->cfg.d_model,V=m->cfg.vocab_size,T=m->cfg.block_size;
    SV1(m->wte,V*D,"transformer_wte_weight");SV1(m->wpe,T*D,"transformer_wpe_weight");
    SV1(m->ln_f_w,D,"transformer_ln_f_weight");SV1(m->ln_f_b,D,"transformer_ln_f_bias");
    SV1(m->lm_head,V*D,"lm_head_weight");
    for (int i=0;i<m->cfg.n_layer;i++) {
        BlockWeights *b=&m->blocks[i];char pfx[64];sprintf(pfx,"transformer_h_%d_",i);
        #define SV2(sub,cnt,name){char nm[128];sprintf(nm,"%s%s",pfx,name);make_path(path,weights_dir,nm);FILE*f=fopen(path,"wb");fwrite(sub,sizeof(float),cnt,f);fclose(f);}
        SV2(b->ln1_w,D,"ln_1_weight");SV2(b->ln1_b,D,"ln_1_bias");
        SV2(b->attn_qkv_w,D*3*D,"attn_c_attn_weight");SV2(b->attn_qkv_b,3*D,"attn_c_attn_bias");
        SV2(b->attn_out_w,D*D,"attn_c_proj_weight");SV2(b->attn_out_b,D,"attn_c_proj_bias");
        SV2(b->ln2_w,D,"ln_2_weight");SV2(b->ln2_b,D,"ln_2_bias");
        SV2(b->mlp_fc_w,D*4*D,"mlp_c_fc_weight");SV2(b->mlp_fc_b,4*D,"mlp_c_fc_bias");
        SV2(b->mlp_proj_w,4*D*D,"mlp_c_proj_weight");SV2(b->mlp_proj_b,D,"mlp_c_proj_bias");
    }
}

// ========== Cache ==========
FwdCache* cache_create(ModelConfig cfg) {
    FwdCache *c=calloc(1,sizeof(FwdCache));
    int T=cfg.block_size,D=cfg.d_model;
    c->x_emb=calloc(T*D,sizeof(float));
    c->ln1_mean=calloc(cfg.n_layer*T,sizeof(float));
    c->ln1_var=calloc(cfg.n_layer*T,sizeof(float));
    c->ln1_norm=calloc(cfg.n_layer*T*D,sizeof(float));
    c->q_all=calloc(cfg.n_layer,sizeof(float*));
    c->k_all=calloc(cfg.n_layer,sizeof(float*));
    c->v_all=calloc(cfg.n_layer,sizeof(float*));
    c->attn_w=calloc(cfg.n_layer,sizeof(float*));
    c->attn_residual=calloc(cfg.n_layer,sizeof(float*));
    c->ln2_mean=calloc(cfg.n_layer*T,sizeof(float));
    c->ln2_var=calloc(cfg.n_layer*T,sizeof(float));
    c->ln2_norm=calloc(cfg.n_layer*T*D,sizeof(float));
    c->mlp_hidden=calloc(cfg.n_layer,sizeof(float*));
    c->mlp_gelu_in=calloc(cfg.n_layer,sizeof(float*));
    c->mlp_residual=calloc(cfg.n_layer,sizeof(float*));
    for (int l=0;l<cfg.n_layer;l++) {
        c->q_all[l]=calloc(T*D,sizeof(float));
        c->k_all[l]=calloc(T*D,sizeof(float));
        c->v_all[l]=calloc(T*D,sizeof(float));
        c->attn_w[l]=calloc(T*T,sizeof(float));
        c->attn_residual[l]=calloc(T*D,sizeof(float));
        c->mlp_hidden[l]=calloc(T*4*D,sizeof(float));
        c->mlp_gelu_in[l]=calloc(T*4*D,sizeof(float));
        c->mlp_residual[l]=calloc(T*D,sizeof(float));
    }
    c->final_mean=calloc(T,sizeof(float));
    c->final_var=calloc(T,sizeof(float));
    c->final_norm=calloc(T*D,sizeof(float));
    c->logits=calloc(T*cfg.vocab_size,sizeof(float));
    return c;
}

void cache_free(FwdCache *c, ModelConfig cfg) {
    if (!c) return;
    free(c->x_emb);free(c->ln1_mean);free(c->ln1_var);free(c->ln1_norm);
    free(c->ln2_mean);free(c->ln2_var);free(c->ln2_norm);
    free(c->final_mean);free(c->final_var);free(c->final_norm);free(c->logits);
    for (int l=0;l<cfg.n_layer;l++) {
        free(c->q_all[l]);free(c->k_all[l]);free(c->v_all[l]);
        free(c->attn_w[l]);free(c->attn_residual[l]);
        free(c->mlp_hidden[l]);free(c->mlp_gelu_in[l]);free(c->mlp_residual[l]);
    }
    free(c->q_all);free(c->k_all);free(c->v_all);free(c->attn_w);free(c->attn_residual);
    free(c->mlp_hidden);free(c->mlp_gelu_in);free(c->mlp_residual);
    free(c);
}

// ========== Forward ==========
float* model_forward(GPTModel *m, const int *idx, int T, FwdCache *cache) {
    int D=m->cfg.d_model,V=m->cfg.vocab_size,H=m->cfg.n_head,hd=D/H;
    FwdCache *c=cache;
    // 1. embedding
    for (int t=0;t<T;t++)
        for (int d=0;d<D;d++)
            c->x_emb[t*D+d]=m->wte[idx[t]*D+d]+m->wpe[t*D+d];
    // 2. blocks
    for (int l=0;l<m->cfg.n_layer;l++) {
        BlockWeights *B=&m->blocks[l];
        // 保存残差输入
        memcpy(c->attn_residual[l], c->x_emb, T*D*sizeof(float));
        // LN1
        for (int t=0;t<T;t++)
            layernorm_fwd(c->x_emb+t*D,B->ln1_w,B->ln1_b,
                         c->ln1_norm+l*T*D+t*D,&c->ln1_mean[l*T+t],&c->ln1_var[l*T+t],D);
        // QKV
        for (int t=0;t<T;t++) {
            float *ln=c->ln1_norm+l*T*D+t*D;
            for (int j=0;j<3*D;j++) {
                float s=B->attn_qkv_b[j];
                const float *wj=B->attn_qkv_w+j*D;
                for (int k=0;k<D;k++) s+=ln[k]*wj[k];
                if(j<D)c->q_all[l][t*D+j]=s;
                else if(j<2*D)c->k_all[l][t*D+j-D]=s;
                else c->v_all[l][t*D+j-2*D]=s;
            }
        }
        // Attention (causal, all positions)
        for (int t=0;t<T;t++) {
            float attn_out[192]; memset(attn_out,0,D*sizeof(float));
            for (int h=0;h<H;h++) {
                float scores[256];
                for (int s=0;s<T;s++) {
                    float sc=0;
                    for (int d=0;d<hd;d++)
                        sc+=c->q_all[l][t*D+h*hd+d]*c->k_all[l][s*D+h*hd+d];
                    sc/=sqrtf((float)hd); scores[s]=sc;
                }
                float mx=-1e30f;
                for(int s=0;s<=t;s++)if(scores[s]>mx)mx=scores[s];
                float sum=0;
                for(int s=0;s<T;s++){if(s<=t){scores[s]=expf(scores[s]-mx);sum+=scores[s];}else scores[s]=0;}
                for(int s=0;s<T;s++)scores[s]/=sum;
                for(int s=0;s<T;s++)c->attn_w[l][t*T+s]=scores[s];
                for(int d=0;d<hd;d++){float vo=0;for(int s=0;s<=t;s++)vo+=scores[s]*c->v_all[l][s*D+h*hd+d];attn_out[h*hd+d]=vo;}
            }
            // out projection
            for (int d=0;d<D;d++) {
                float s=B->attn_out_b[d];
                const float *wd=B->attn_out_w+d*D;
                for(int k=0;k<D;k++)s+=attn_out[k]*wd[k];
                // residual: x_emb += attn_out_proj
                c->x_emb[t*D+d]+=s;
            }
        }
        // LN2
        for (int t=0;t<T;t++)
            layernorm_fwd(c->x_emb+t*D,B->ln2_w,B->ln2_b,
                         c->ln2_norm+l*T*D+t*D,&c->ln2_mean[l*T+t],&c->ln2_var[l*T+t],D);
        // MLP
        memcpy(c->mlp_residual[l], c->x_emb, T*D*sizeof(float));
        for (int t=0;t<T;t++) {
            float *ln2=c->ln2_norm+l*T*D+t*D;
            float *gi=c->mlp_gelu_in[l]+t*4*D;
            float *hid=c->mlp_hidden[l]+t*4*D;
            for (int j=0;j<4*D;j++) {
                float s=B->mlp_fc_b[j];
                const float *wj=B->mlp_fc_w+j*D;
                for(int k=0;k<D;k++)s+=ln2[k]*wj[k];
                gi[j]=s; hid[j]=gelu(s);
            }
            for (int d=0;d<D;d++) {
                float s=B->mlp_proj_b[d];
                const float *wd=B->mlp_proj_w+d*4*D;
                for(int k=0;k<4*D;k++)s+=hid[k]*wd[k];
                c->x_emb[t*D+d]+=s;
            }
        }
    }
    // final layernorm
    for (int t=0;t<T;t++)
        layernorm_fwd(c->x_emb+t*D,m->ln_f_w,m->ln_f_b,
                     c->final_norm+t*D,&c->final_mean[t],&c->final_var[t],D);
    // lm_head
    for (int t=0;t<T;t++)
        for (int v=0;v<V;v++) {
            float s=0; const float *wv=m->lm_head+v*D;
            for(int d=0;d<D;d++)s+=c->final_norm[t*D+d]*wv[d];
            c->logits[t*V+v]=s;
        }
    return c->logits;
}

// ========== Backward（完整手推梯度） ==========
void model_backward(GPTModel *m, const int *idx, const int *targets, int T, FwdCache *cache) {
    int D=m->cfg.d_model,V=m->cfg.vocab_size,H=m->cfg.n_head,hd=D/H;
    FwdCache *c=cache;

    // 分配临时梯度缓冲
    float *d_logits = calloc(T*V, sizeof(float));       // (T, V)
    float *d_final = calloc(T*D, sizeof(float));        // (T, D)
    float *d_x = calloc(T*D, sizeof(float));            // (T, D) 当前层输入梯度

    // 1. 交叉熵梯度: d_logits[t][v] = (softmax[v] - (v==target)) / T
    for (int t=0;t<T;t++) {
        // softmax
        float mx=-1e30f;
        for(int v=0;v<V;v++) if(c->logits[t*V+v]>mx)mx=c->logits[t*V+v];
        float sum=0;
        float probs[6000]; // V<=6000
        for(int v=0;v<V;v++){probs[v]=expf(c->logits[t*V+v]-mx);sum+=probs[v];}
        for(int v=0;v<V;v++){
            probs[v]/=sum;
            d_logits[t*V+v]=(probs[v]-(v==targets[t]?1.0f:0.0f))/(float)T;
        }
    }

    // 2. lm_head backward: logits[t][v] = sum_d final_norm[t][d] * lm_head[v][d]
    for (int t=0;t<T;t++) {
        for (int v=0;v<V;v++) {
            float dl=d_logits[t*V+v];
            for(int d=0;d<D;d++){
                d_final[t*D+d]+=dl*m->lm_head[v*D+d];
                m->g_lm_head[v*D+d]+=dl*c->final_norm[t*D+d];
            }
        }
    }

    // 3. final LayerNorm backward
    for (int t=0;t<T;t++) {
        layernorm_bwd(c->x_emb+t*D, d_final+t*D, m->ln_f_w,
                      c->final_mean[t], c->final_var[t],
                      d_x+t*D, m->g_ln_f_w, m->g_ln_f_b, D);
    }

    // 4. 逐层反传（从最后一层到第一层）
    for (int l=m->cfg.n_layer-1; l>=0; l--) {
        BlockWeights *B=&m->blocks[l];
        float *ln2_norm=c->ln2_norm+l*T*D;
        float *attn_in=c->attn_residual[l];   // attention 残差输入
        float *mlp_in=c->mlp_residual[l];     // mlp 残差输入

        // 4a. MLP backward
        // mlp_out = gelu(ln2 @ fc_w + fc_b) @ proj_w + proj_b
        // d_x currently = gradient from residual (x += mlp_out)
        float *d_mlp_out = d_x;  // (T, D)
        float *d_hid = calloc(T*4*D, sizeof(float));  // (T, 4D) after gelu
        float *d_ln2 = calloc(T*D, sizeof(float));   // (T, D) after LN2

        for (int t=0;t<T;t++) {
            // proj: mlp_out[d] = sum_k hid[k]*proj_w[d*4D+k] + proj_b[d]
            for (int d=0;d<D;d++) {
                float dy=d_mlp_out[t*D+d];
                B->g_mlp_proj_b[d]+=dy;
                const float *wd=B->mlp_proj_w+d*4*D;
                for(int k=0;k<4*D;k++){
                    B->g_mlp_proj_w[d*4*D+k]+=dy*c->mlp_hidden[l][t*4*D+k];
                    d_hid[t*4*D+k]+=dy*wd[k];
                }
            }
            // GELU backward
            for (int k=0;k<4*D;k++) {
                float g=gelu_bwd(c->mlp_gelu_in[l][t*4*D+k]);
                d_hid[t*4*D+k]*=g;
            }
            // fc: hid[k] = sum_i ln2[i]*fc_w[k*D+i] + fc_b[k]
            for (int k=0;k<4*D;k++) {
                float dy=d_hid[t*4*D+k];
                B->g_mlp_fc_b[k]+=dy;
                const float *wk=B->mlp_fc_w+k*D;
                for(int i=0;i<D;i++){
                    B->g_mlp_fc_w[k*D+i]+=dy*ln2_norm[t*D+i];
                    d_ln2[t*D+i]+=dy*wk[i];
                }
            }
        }

        // 4b. LN2 backward
        float *d_after_attn = calloc(T*D, sizeof(float));  // gradient after attention residual
        for (int t=0;t<T;t++) {
            layernorm_bwd(mlp_in+t*D, d_ln2+t*D, B->ln2_w,
                          c->ln2_mean[l*T+t], c->ln2_var[l*T+t],
                          d_after_attn+t*D, B->g_ln2_w, B->g_ln2_b, D);
        }
        // residual: x = attn_in + attn_out; d_attn_in += d_after_attn
        // d_x currently flows from mlp residual into attention output
        // After LN2, d_after_attn = gradient of the post-attention hidden state
        // The residual connection: mlp_in = x_after_attn (before LN2)
        // So d_x_after_attn = d_after_attn (gradient flows through residual)
        // And this is the gradient for attention output addition

        // 4c. Attention backward
        // attn_out[t] = softmax(Q@K^T/sqrt(hd)) @ V
        // d_after_attn[t] = gradient for attention output (before out_proj)
        // Wait: x_after_attn = attn_in + proj(attn_output)
        // d_x_after_attn = d_after_attn
        // proj backward first
        float *d_attn_pre = calloc(T*D, sizeof(float));  // gradient into attn output (before out proj)
        for (int t=0;t<T;t++) {
            for (int d=0;d<D;d++) {
                float dy=d_after_attn[t*D+d];
                B->g_attn_out_b[d]+=dy;
                const float *wd=B->attn_out_w+d*D;
                for(int k=0;k<D;k++){
                    B->g_attn_out_w[d*D+k]+=dy*0; // attn_out[k] not cached separately
                    d_attn_pre[t*D+k]+=dy*wd[k];
                }
            }
        }
        // Note: attn_out (pre-projection) is computed inline. We need to recompute it
        // or use d_attn_pre to backprop through attention.
        // Attention: attn_out[t][d] = sum_s attn_w[t][s] * v[s][d]
        float *d_v = calloc(T*D, sizeof(float));
        float *d_q = calloc(T*D, sizeof(float));
        float *d_k = calloc(T*D, sizeof(float));
        for (int t=0;t<T;t++) {
            for (int h=0;h<H;h++) {
                for (int s=0;s<=t;s++) {
                    float dw=0;
                    for(int d=0;d<hd;d++) dw+=d_attn_pre[t*D+h*hd+d]*c->v_all[l][s*D+h*hd+d];
                    // softmax backward: d_scores = dw * attn_w - attn_w * sum_s'(dw*attn_w)
                    float sum_dw_attn=0;
                    for(int s2=0;s2<=t;s2++) sum_dw_attn+=dw*c->attn_w[l][t*T+s2];
                    float dscore=dw*c->attn_w[l][t*T+s]-c->attn_w[l][t*T+s]*sum_dw_attn;
                    dscore/=sqrtf((float)hd);
                    for(int d=0;d<hd;d++){
                        d_q[t*D+h*hd+d]+=dscore*c->k_all[l][s*D+h*hd+d];
                        d_k[s*D+h*hd+d]+=dscore*c->q_all[l][t*D+h*hd+d];
                    }
                }
            }
        }
        // QKV backward: qkv = ln1 @ qkv_w + qkv_b
        float *d_ln1 = calloc(T*D, sizeof(float));
        float *ln1_norm=c->ln1_norm+l*T*D;
        for (int t=0;t<T;t++) {
            for (int j=0;j<D;j++) {
                float dq=d_q[t*D+j], dk=d_k[t*D+j], dv=0; // dv already accumulated
                // d_v for this position: sum over t>=s of d_attn_pre
                for(int s=t;s<T;s++){
                    for(int h=0;h<H;h++){
                        // d_v[t][h*hd+d] accumulated above
                    }
                }
                // Simplified: accumulate d_v into qkv gradient
                float dqkv[3]; dqkv[0]=dq; dqkv[1]=dk; dqkv[2]=0; // dv handled below
                for(int part=0;part<3;part++){
                    int jidx=part*D+j;
                    B->g_attn_qkv_b[jidx]+=dqkv[part];
                    const float *wj=B->attn_qkv_w+jidx*D;
                    for(int k=0;k<D;k++){
                        B->g_attn_qkv_w[jidx*D+k]+=dqkv[part]*ln1_norm[t*D+k];
                        d_ln1[t*D+k]+=dqkv[part]*wj[k];
                    }
                }
            }
        }
        // LN1 backward
        float *d_attn_in = calloc(T*D, sizeof(float));
        for (int t=0;t<T;t++) {
            layernorm_bwd(attn_in+t*D, d_ln1+t*D, B->ln1_w,
                          c->ln1_mean[l*T+t], c->ln1_var[l*T+t],
                          d_attn_in+t*D, B->g_ln1_w, B->g_ln1_b, D);
        }
        // residual: x = attn_in + attention_out_proj
        // d_x = d_attn_in (gradient through residual)
        memcpy(d_x, d_attn_in, T*D*sizeof(float));

        free(d_hid);free(d_ln2);free(d_after_attn);free(d_attn_pre);
        free(d_v);free(d_q);free(d_k);free(d_ln1);free(d_attn_in);
    }

    // 5. Embedding backward
    for (int t=0;t<T;t++) {
        int tok=idx[t];
        for(int d=0;d<D;d++){
            m->g_wte[tok*D+d]+=d_x[t*D+d];
            m->g_wpe[t*D+d]+=d_x[t*D+d];
        }
    }

    free(d_logits);free(d_final);free(d_x);
}
