// adamw.h - AdamW 优化器（纯 C）
#ifndef LOVEAI_ADAMW_H
#define LOVEAI_ADAMW_H
#include "model.h"

typedef struct {
    float lr;
    float beta1, beta2, eps, weight_decay;
    int step;
    // 动量缓冲（与模型权重同形状）
    float *m_wte, *v_wte;
    float *m_wpe, *v_wpe;
    float *m_ln_f_w, *v_ln_f_w, *m_ln_f_b, *v_ln_f_b;
    float *m_lm_head, *v_lm_head;
    // 每层
    float **m_ln1_w, **v_ln1_w, **m_ln1_b, **v_ln1_b;
    float **m_qkv_w, **v_qkv_w, **m_qkv_b, **v_qkv_b;
    float **m_out_w, **v_out_w, **m_out_b, **v_out_b;
    float **m_ln2_w, **v_ln2_w, **m_ln2_b, **v_ln2_b;
    float **m_fc_w, **v_fc_w, **m_fc_b, **v_fc_b;
    float **m_proj_w, **v_proj_w, **m_proj_b, **v_proj_b;
} AdamW;

AdamW* adamw_create(GPTModel *m, float lr, float weight_decay);
void adamw_step(AdamW *opt, GPTModel *m);
void adamw_free(AdamW *opt, GPTModel *m);

#endif
