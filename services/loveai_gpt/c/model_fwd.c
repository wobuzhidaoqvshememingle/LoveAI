// model_fwd.c - LoveAI-GPT forward-only inference（v2 用，不依赖 model.c 的 WIP backward）
// 从 model.c 前 343 行提取：create/free/load/forward/cache
#include "model.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>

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

static void layernorm_fwd(const float *x, const float *w, const float *b,
                          float *out, float *mean_out, float *var_out, int D) {
    float mean = 0; for (int i=0;i<D;i++) mean += x[i]; mean /= D;
    float var = 0; for (int i=0;i<D;i++) { float d=x[i]-mean; var += d*d; } var /= D;
    float inv = 1.0f/sqrtf(var + 1e-5f);
    for (int i=0;i<D;i++) out[i] = (x[i]-mean)*inv*w[i] + b[i];
    *mean_out = mean; *var_out = var;
}

static float gelu(float x) {
    float inner = 0.7978845608f * (x + 0.044715f * x*x*x);
    return 0.5f * x * (1.0f + tanhf(inner));
}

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

float* model_forward(GPTModel *m, const int *idx, int T, FwdCache *cache) {
    int D=m->cfg.d_model,V=m->cfg.vocab_size,H=m->cfg.n_head,hd=D/H;
    FwdCache *c=cache;
    if (!c) { c = cache_create(m->cfg); }  // v2: auto-create if NULL
    for (int t=0;t<T;t++)
        for (int d=0;d<D;d++)
            c->x_emb[t*D+d]=m->wte[idx[t]*D+d]+m->wpe[t*D+d];
    for (int l=0;l<m->cfg.n_layer;l++) {
        BlockWeights *B=&m->blocks[l];
        memcpy(c->attn_residual[l], c->x_emb, T*D*sizeof(float));
        for (int t=0;t<T;t++)
            layernorm_fwd(c->x_emb+t*D,B->ln1_w,B->ln1_b,
                         c->ln1_norm+l*T*D+t*D,&c->ln1_mean[l*T+t],&c->ln1_var[l*T+t],D);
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
            for (int d=0;d<D;d++) {
                float s=B->attn_out_b[d];
                const float *wd=B->attn_out_w+d*D;
                for(int k=0;k<D;k++)s+=attn_out[k]*wd[k];
                c->x_emb[t*D+d]+=s;
            }
        }
        for (int t=0;t<T;t++)
            layernorm_fwd(c->x_emb+t*D,B->ln2_w,B->ln2_b,
                         c->ln2_norm+l*T*D+t*D,&c->ln2_mean[l*T+t],&c->ln2_var[l*T+t],D);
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
    for (int t=0;t<T;t++)
        layernorm_fwd(c->x_emb+t*D,m->ln_f_w,m->ln_f_b,
                     c->final_norm+t*D,&c->final_mean[t],&c->final_var[t],D);
    for (int t=0;t<T;t++)
        for (int v=0;v<V;v++) {
            float s=0; const float *wv=m->lm_head+v*D;
            for(int d=0;d<D;d++)s+=c->final_norm[t*D+d]*wv[d];
            c->logits[t*V+v]=s;
        }
    return c->logits;
}

// 存根：训练用，v2 推理不需要
void model_backward(GPTModel *m, const int *idx, const int *targets, int T, FwdCache *cache) {
    (void)m;(void)idx;(void)targets;(void)T;(void)cache;
}
void model_zero_grad(GPTModel *m) { (void)m; }
void model_save(GPTModel *m, const char *weights_dir) { (void)m;(void)weights_dir; }
