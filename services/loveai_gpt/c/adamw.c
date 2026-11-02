// adamw.c - AdamW 优化器实现
#include "adamw.h"
#include <stdlib.h>
#include <string.h>
#include <math.h>

static float* alloc_like(float *src, int n) { (void)src; return calloc(n, sizeof(float)); }

AdamW* adamw_create(GPTModel *m, float lr, float weight_decay) {
    AdamW *o=calloc(1,sizeof(AdamW));
    o->lr=lr; o->beta1=0.9f; o->beta2=0.95f; o->eps=1e-8f;
    o->weight_decay=weight_decay; o->step=0;
    int D=m->cfg.d_model,V=m->cfg.vocab_size,T=m->cfg.block_size,L=m->cfg.n_layer;
    o->m_wte=calloc(V*D,sizeof(float));o->v_wte=calloc(V*D,sizeof(float));
    o->m_wpe=calloc(T*D,sizeof(float));o->v_wpe=calloc(T*D,sizeof(float));
    o->m_ln_f_w=calloc(D,sizeof(float));o->v_ln_f_w=calloc(D,sizeof(float));
    o->m_ln_f_b=calloc(D,sizeof(float));o->v_ln_f_b=calloc(D,sizeof(float));
    o->m_lm_head=calloc(V*D,sizeof(float));o->v_lm_head=calloc(V*D,sizeof(float));
    o->m_ln1_w=calloc(L,sizeof(float*));o->v_ln1_w=calloc(L,sizeof(float*));
    o->m_ln1_b=calloc(L,sizeof(float*));o->v_ln1_b=calloc(L,sizeof(float*));
    o->m_qkv_w=calloc(L,sizeof(float*));o->v_qkv_w=calloc(L,sizeof(float*));
    o->m_qkv_b=calloc(L,sizeof(float*));o->v_qkv_b=calloc(L,sizeof(float*));
    o->m_out_w=calloc(L,sizeof(float*));o->v_out_w=calloc(L,sizeof(float*));
    o->m_out_b=calloc(L,sizeof(float*));o->v_out_b=calloc(L,sizeof(float*));
    o->m_ln2_w=calloc(L,sizeof(float*));o->v_ln2_w=calloc(L,sizeof(float*));
    o->m_ln2_b=calloc(L,sizeof(float*));o->v_ln2_b=calloc(L,sizeof(float*));
    o->m_fc_w=calloc(L,sizeof(float*));o->v_fc_w=calloc(L,sizeof(float*));
    o->m_fc_b=calloc(L,sizeof(float*));o->v_fc_b=calloc(L,sizeof(float*));
    o->m_proj_w=calloc(L,sizeof(float*));o->v_proj_w=calloc(L,sizeof(float*));
    o->m_proj_b=calloc(L,sizeof(float*));o->v_proj_b=calloc(L,sizeof(float*));
    for(int l=0;l<L;l++){
        BlockWeights *b=&m->blocks[l];
        o->m_ln1_w[l]=calloc(D,sizeof(float));o->v_ln1_w[l]=calloc(D,sizeof(float));
        o->m_ln1_b[l]=calloc(D,sizeof(float));o->v_ln1_b[l]=calloc(D,sizeof(float));
        o->m_qkv_w[l]=calloc(D*3*D,sizeof(float));o->v_qkv_w[l]=calloc(D*3*D,sizeof(float));
        o->m_qkv_b[l]=calloc(3*D,sizeof(float));o->v_qkv_b[l]=calloc(3*D,sizeof(float));
        o->m_out_w[l]=calloc(D*D,sizeof(float));o->v_out_w[l]=calloc(D*D,sizeof(float));
        o->m_out_b[l]=calloc(D,sizeof(float));o->v_out_b[l]=calloc(D,sizeof(float));
        o->m_ln2_w[l]=calloc(D,sizeof(float));o->v_ln2_w[l]=calloc(D,sizeof(float));
        o->m_ln2_b[l]=calloc(D,sizeof(float));o->v_ln2_b[l]=calloc(D,sizeof(float));
        o->m_fc_w[l]=calloc(D*4*D,sizeof(float));o->v_fc_w[l]=calloc(D*4*D,sizeof(float));
        o->m_fc_b[l]=calloc(4*D,sizeof(float));o->v_fc_b[l]=calloc(4*D,sizeof(float));
        o->m_proj_w[l]=calloc(4*D*D,sizeof(float));o->v_proj_w[l]=calloc(4*D*D,sizeof(float));
        o->m_proj_b[l]=calloc(D,sizeof(float));o->v_proj_b[l]=calloc(D,sizeof(float));
    }
    return o;
}

static void adamw_update(float *p, float *g, float *m, float *v, int n,
                          float lr, float b1, float b2, float eps, float wd, int step) {
    float bc1=1.0f-powf(b1,step);
    float bc2=1.0f-powf(b2,step);
    for(int i=0;i<n;i++){
        float gi=g[i];
        m[i]=b1*m[i]+(1-b1)*gi;
        v[i]=b2*v[i]+(1-b2)*gi*gi;
        float mhat=m[i]/bc1;
        float vhat=v[i]/bc2;
        p[i]-=lr*(mhat/(sqrtf(vhat)+eps)+wd*p[i]);
    }
}

void adamw_step(AdamW *opt, GPTModel *m) {
    opt->step++;
    int D=m->cfg.d_model,V=m->cfg.vocab_size,T=m->cfg.block_size,L=m->cfg.n_layer;
    adamw_update(m->wte,m->g_wte,opt->m_wte,opt->v_wte,V*D,opt->lr,opt->beta1,opt->beta2,opt->eps,opt->weight_decay,opt->step);
    adamw_update(m->wpe,m->g_wpe,opt->m_wpe,opt->v_wpe,T*D,opt->lr,opt->beta1,opt->beta2,opt->eps,opt->weight_decay,opt->step);
    adamw_update(m->ln_f_w,m->g_ln_f_w,opt->m_ln_f_w,opt->v_ln_f_w,D,opt->lr,opt->beta1,opt->beta2,opt->eps,0,opt->step);
    adamw_update(m->ln_f_b,m->g_ln_f_b,opt->m_ln_f_b,opt->v_ln_f_b,D,opt->lr,opt->beta1,opt->beta2,opt->eps,0,opt->step);
    adamw_update(m->lm_head,m->g_lm_head,opt->m_lm_head,opt->v_lm_head,V*D,opt->lr,opt->beta1,opt->beta2,opt->eps,opt->weight_decay,opt->step);
    for(int l=0;l<L;l++){
        BlockWeights *b=&m->blocks[l];
        adamw_update(b->ln1_w,b->g_ln1_w,opt->m_ln1_w[l],opt->v_ln1_w[l],D,opt->lr,opt->beta1,opt->beta2,opt->eps,0,opt->step);
        adamw_update(b->ln1_b,b->g_ln1_b,opt->m_ln1_b[l],opt->v_ln1_b[l],D,opt->lr,opt->beta1,opt->beta2,opt->eps,0,opt->step);
        adamw_update(b->attn_qkv_w,b->g_attn_qkv_w,opt->m_qkv_w[l],opt->v_qkv_w[l],D*3*D,opt->lr,opt->beta1,opt->beta2,opt->eps,opt->weight_decay,opt->step);
        adamw_update(b->attn_qkv_b,b->g_attn_qkv_b,opt->m_qkv_b[l],opt->v_qkv_b[l],3*D,opt->lr,opt->beta1,opt->beta2,opt->eps,0,opt->step);
        adamw_update(b->attn_out_w,b->g_attn_out_w,opt->m_out_w[l],opt->v_out_w[l],D*D,opt->lr,opt->beta1,opt->beta2,opt->eps,opt->weight_decay,opt->step);
        adamw_update(b->attn_out_b,b->g_attn_out_b,opt->m_out_b[l],opt->v_out_b[l],D,opt->lr,opt->beta1,opt->beta2,opt->eps,0,opt->step);
        adamw_update(b->ln2_w,b->g_ln2_w,opt->m_ln2_w[l],opt->v_ln2_w[l],D,opt->lr,opt->beta1,opt->beta2,opt->eps,0,opt->step);
        adamw_update(b->ln2_b,b->g_ln2_b,opt->m_ln2_b[l],opt->v_ln2_b[l],D,opt->lr,opt->beta1,opt->beta2,opt->eps,0,opt->step);
        adamw_update(b->mlp_fc_w,b->g_mlp_fc_w,opt->m_fc_w[l],opt->v_fc_w[l],D*4*D,opt->lr,opt->beta1,opt->beta2,opt->eps,opt->weight_decay,opt->step);
        adamw_update(b->mlp_fc_b,b->g_mlp_fc_b,opt->m_fc_b[l],opt->v_fc_b[l],4*D,opt->lr,opt->beta1,opt->beta2,opt->eps,0,opt->step);
        adamw_update(b->mlp_proj_w,b->g_mlp_proj_w,opt->m_proj_w[l],opt->v_proj_w[l],4*D*D,opt->lr,opt->beta1,opt->beta2,opt->eps,opt->weight_decay,opt->step);
        adamw_update(b->mlp_proj_b,b->g_mlp_proj_b,opt->m_proj_b[l],opt->v_proj_b[l],D,opt->lr,opt->beta1,opt->beta2,opt->eps,0,opt->step);
    }
}

void adamw_free(AdamW *o, GPTModel *m) {
    if(!o)return;
    free(o->m_wte);free(o->v_wte);free(o->m_wpe);free(o->v_wpe);
    free(o->m_ln_f_w);free(o->v_ln_f_w);free(o->m_ln_f_b);free(o->v_ln_f_b);
    free(o->m_lm_head);free(o->v_lm_head);
    for(int l=0;l<m->cfg.n_layer;l++){
        free(o->m_ln1_w[l]);free(o->v_ln1_w[l]);free(o->m_ln1_b[l]);free(o->v_ln1_b[l]);
        free(o->m_qkv_w[l]);free(o->v_qkv_w[l]);free(o->m_qkv_b[l]);free(o->v_qkv_b[l]);
        free(o->m_out_w[l]);free(o->v_out_w[l]);free(o->m_out_b[l]);free(o->v_out_b[l]);
        free(o->m_ln2_w[l]);free(o->v_ln2_w[l]);free(o->m_ln2_b[l]);free(o->v_ln2_b[l]);
        free(o->m_fc_w[l]);free(o->v_fc_w[l]);free(o->m_fc_b[l]);free(o->v_fc_b[l]);
        free(o->m_proj_w[l]);free(o->v_proj_w[l]);free(o->m_proj_b[l]);free(o->v_proj_b[l]);
    }
    free(o->m_ln1_w);free(o->v_ln1_w);free(o->m_ln1_b);free(o->v_ln1_b);
    free(o->m_qkv_w);free(o->v_qkv_w);free(o->m_qkv_b);free(o->v_qkv_b);
    free(o->m_out_w);free(o->v_out_w);free(o->m_out_b);free(o->v_out_b);
    free(o->m_ln2_w);free(o->v_ln2_w);free(o->m_ln2_b);free(o->v_ln2_b);
    free(o->m_fc_w);free(o->v_fc_w);free(o->m_fc_b);free(o->v_fc_b);
    free(o->m_proj_w);free(o->v_proj_w);free(o->m_proj_b);free(o->v_proj_b);
    free(o);
}
