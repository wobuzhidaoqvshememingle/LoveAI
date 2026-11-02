// model.h - LoveAI-GPT 纯 C GPT 模型（forward + backward + 梯度缓冲区）
#ifndef LOVEAI_MODEL_H
#define LOVEAI_MODEL_H

typedef struct {
    int vocab_size;
    int block_size;
    int d_model;
    int n_layer;
    int n_head;
} ModelConfig;

// 单个 transformer block 的权重 + 梯度
typedef struct {
    float *ln1_w, *ln1_b;
    float *attn_qkv_w, *attn_qkv_b;
    float *attn_out_w, *attn_out_b;
    float *ln2_w, *ln2_b;
    float *mlp_fc_w, *mlp_fc_b;
    float *mlp_proj_w, *mlp_proj_b;
    // 梯度（与权重同形状）
    float *g_ln1_w, *g_ln1_b;
    float *g_attn_qkv_w, *g_attn_qkv_b;
    float *g_attn_out_w, *g_attn_out_b;
    float *g_ln2_w, *g_ln2_b;
    float *g_mlp_fc_w, *g_mlp_fc_b;
    float *g_mlp_proj_w, *g_mlp_proj_b;
} BlockWeights;

// 模型权重 + 全局梯度
typedef struct {
    ModelConfig cfg;
    float *wte, *g_wte;
    float *wpe, *g_wpe;
    float *ln_f_w, *ln_f_b, *g_ln_f_w, *g_ln_f_b;
    float *lm_head, *g_lm_head;
    BlockWeights *blocks;
} GPTModel;

// 前向激活缓存
typedef struct {
    float *x_emb;        // (T, D)
    float *ln1_mean, *ln1_var;   // [n_layer](T,) layernorm1 均值方差
    float *ln1_norm;     // [n_layer](T, D) layernorm1 归一化后
    float **q_all, **k_all, **v_all;  // [n_layer](T, D)
    float **attn_w;      // [n_layer](T, T) attention weights
    float **attn_residual; // [n_layer](T, D) attention 残差前的输入
    float *ln2_mean, *ln2_var;
    float *ln2_norm;
    float **mlp_hidden;  // [n_layer](T, 4D) GELU 后
    float **mlp_gelu_in; // [n_layer](T, 4D) GELU 前
    float **mlp_residual; // [n_layer](T, D)
    float *final_mean, *final_var; // (T,)
    float *final_norm;   // (T, D)
    float *logits;       // (T, V)
} FwdCache;

GPTModel* model_create(ModelConfig cfg);
void model_free(GPTModel *m);
GPTModel* model_load(const char *weights_dir, ModelConfig cfg);
void model_save(GPTModel *m, const char *weights_dir);
float* model_forward(GPTModel *m, const int *idx, int T, FwdCache *cache);
void model_backward(GPTModel *m, const int *idx, const int *targets, int T, FwdCache *cache);
void model_zero_grad(GPTModel *m);
FwdCache* cache_create(ModelConfig cfg);
void cache_free(FwdCache *c, ModelConfig cfg);

#endif
