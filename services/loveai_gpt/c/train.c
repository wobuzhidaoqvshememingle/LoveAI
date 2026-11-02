// train.c - LoveAI-GPT 纯 C 训练（最小可运行版）
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <time.h>
#include <direct.h>

#define V 8000       // vocab
#define T 128        // block_size (降到128省内存)
#define D 384        // d_model
#define L 6          // n_layer
#define H 6          // n_head
#define HD (D/H)
#define STEPS 100
#define LR 3e-4

// 权重（全部 malloc）
static float *wte, *wpe, *lnf_w, *lnf_b;
static float *ln1_w[L], *ln1_b[L], *qkv_w[L], *qkv_b[L], *out_w[L], *out_b[L];
static float *ln2_w[L], *ln2_b[L], *fc_w[L], *fc_b[L], *proj_w[L], *proj_b[L];

// 梯度
static float *g_wte, *g_wpe, *g_lnf_w, *g_lnf_b;
static float *g_ln1_w[L], *g_ln1_b[L], *g_qkv_w[L], *g_qkv_b[L];
static float *g_out_w[L], *g_out_b[L], *g_ln2_w[L], *g_ln2_b[L];
static float *g_fc_w[L], *g_fc_b[L], *g_proj_w[L], *g_proj_b[L];

// Adam 动量
static float *m_wte, *v_wte;

// 激活缓存（malloc）
static float *emb, *fn[L], *fm[L], *fv[L]; // forward norm out, mean, var
static float *Q[L], *K[L], *Vv[L], *AW[L], *AO[L], *PO[L];
static float *fn2[L], *fm2[L], *fv2[L], *GI[L], *GH[L], *MO[L];
static float *fln, *flm, *flv, *logits;

// 梯度缓冲
static float *dl, *dfinal, *dx;

static void *xmalloc(int n){ void *p=malloc(n); if(!p){printf("OOM %d\n",n);exit(1);} return p; }

static void init_model(){
    wte=xmalloc(V*D*sizeof(float)); wpe=xmalloc(T*D*sizeof(float));
    lnf_w=xmalloc(D*sizeof(float)); lnf_b=xmalloc(D*sizeof(float));
    for(int i=0;i<V*D;i++) wte[i]=((float)rand()/RAND_MAX-0.5f)*0.02f;
    for(int i=0;i<T*D;i++) wpe[i]=((float)rand()/RAND_MAX-0.5f)*0.02f;
    for(int i=0;i<D;i++){lnf_w[i]=1;lnf_b[i]=0;}
    for(int l=0;l<L;l++){
        ln1_w[l]=xmalloc(D*sizeof(float));ln1_b[l]=calloc(D,sizeof(float));
        qkv_w[l]=xmalloc(D*3*D*sizeof(float));qkv_b[l]=calloc(3*D,sizeof(float));
        out_w[l]=xmalloc(D*D*sizeof(float));out_b[l]=calloc(D,sizeof(float));
        ln2_w[l]=xmalloc(D*sizeof(float));ln2_b[l]=calloc(D,sizeof(float));
        fc_w[l]=xmalloc(D*4*D*sizeof(float));fc_b[l]=calloc(4*D,sizeof(float));
        proj_w[l]=xmalloc(4*D*D*sizeof(float));proj_b[l]=calloc(D,sizeof(float));
        for(int i=0;i<D;i++){ln1_w[l][i]=1;ln2_w[l][i]=1;}
        for(int i=0;i<D*3*D;i++) qkv_w[l][i]=((float)rand()/RAND_MAX-0.5f)*0.02f;
        for(int i=0;i<D*D;i++) out_w[l][i]=((float)rand()/RAND_MAX-0.5f)*0.02f;
        for(int i=0;i<D*4*D;i++) fc_w[l][i]=((float)rand()/RAND_MAX-0.5f)*0.02f;
        for(int i=0;i<4*D*D;i++) proj_w[l][i]=((float)rand()/RAND_MAX-0.5f)*0.02f;
    }
    // 梯度清零
    g_wte=xmalloc(V*D*sizeof(float));g_wpe=xmalloc(T*D*sizeof(float));
    g_lnf_w=xmalloc(D*sizeof(float));g_lnf_b=xmalloc(D*sizeof(float));
    memset(g_wte,0,V*D*sizeof(float));
    for(int l=0;l<L;l++){
        g_ln1_w[l]=xmalloc(D*sizeof(float));g_ln1_b[l]=xmalloc(D*sizeof(float));
        g_qkv_w[l]=xmalloc(D*3*D*sizeof(float));g_qkv_b[l]=xmalloc(3*D*sizeof(float));
        g_out_w[l]=xmalloc(D*D*sizeof(float));g_out_b[l]=xmalloc(D*sizeof(float));
        g_ln2_w[l]=xmalloc(D*sizeof(float));g_ln2_b[l]=xmalloc(D*sizeof(float));
        g_fc_w[l]=xmalloc(D*4*D*sizeof(float));g_fc_b[l]=xmalloc(4*D*sizeof(float));
        g_proj_w[l]=xmalloc(4*D*D*sizeof(float));g_proj_b[l]=xmalloc(D*sizeof(float));
        memset(g_ln1_w[l],0,D*sizeof(float));memset(g_qkv_w[l],0,D*3*D*sizeof(float));
        memset(g_out_w[l],0,D*D*sizeof(float));memset(g_ln2_w[l],0,D*sizeof(float));
        memset(g_fc_w[l],0,D*4*D*sizeof(float));memset(g_proj_w[l],0,4*D*D*sizeof(float));
    }
    m_wte=xmalloc(V*D*sizeof(float));v_wte=xmalloc(V*D*sizeof(float));
    memset(m_wte,0,V*D*sizeof(float));memset(v_wte,0,V*D*sizeof(float));
    // 激活缓存
    emb=xmalloc(T*D*sizeof(float));
    fln=xmalloc(T*D*sizeof(float));flm=xmalloc(T*sizeof(float));flv=xmalloc(T*sizeof(float));
    logits=xmalloc(T*V*sizeof(float));
    dl=xmalloc(T*V*sizeof(float));dfinal=xmalloc(T*D*sizeof(float));dx=xmalloc(T*D*sizeof(float));
    for(int l=0;l<L;l++){
        fn[l]=xmalloc(T*D*sizeof(float));fm[l]=xmalloc(T*sizeof(float));fv[l]=xmalloc(T*sizeof(float));
        Q[l]=xmalloc(T*D*sizeof(float));K[l]=xmalloc(T*D*sizeof(float));Vv[l]=xmalloc(T*D*sizeof(float));
        AW[l]=xmalloc(T*T*sizeof(float));AO[l]=xmalloc(T*D*sizeof(float));PO[l]=xmalloc(T*D*sizeof(float));
        fn2[l]=xmalloc(T*D*sizeof(float));fm2[l]=xmalloc(T*sizeof(float));fv2[l]=xmalloc(T*sizeof(float));
        GI[l]=xmalloc(T*4*D*sizeof(float));GH[l]=xmalloc(T*4*D*sizeof(float));MO[l]=xmalloc(T*D*sizeof(float));
    }
}

static void ln_fwd(const float *x,const float *w,const float *b,float *out,float *mn,float *vr){
    float m=0;for(int i=0;i<D;i++)m+=x[i];m/=D;
    float v=0;for(int i=0;i<D;i++){float d=x[i]-m;v+=d*d;}v/=D;
    float inv=1.0f/sqrtf(v+1e-5f);
    for(int i=0;i<D;i++)out[i]=(x[i]-m)*inv*w[i]+b[i];
    *mn=m;*vr=v;
}

static float gelu(float x){float i=0.79788456f*(x+0.044715f*x*x*x);return 0.5f*x*(1+tanhf(i));}
static float gelu_b(float x){float i=0.79788456f*(x+0.044715f*x*x*x);float t=tanhf(i);return 0.5f*(1+t)+0.5f*x*(1-t*t)*0.79788456f*(1+3*0.044715f*x*x);}

static void forward(const int *idx){
    for(int t=0;t<T;t++)for(int d=0;d<D;d++)emb[t*D+d]=wte[idx[t]*D+d]+wpe[t*D+d];
    for(int l=0;l<L;l++){
        for(int t=0;t<T;t++)ln_fwd(emb+t*D,ln1_w[l],ln1_b[l],fn[l]+t*D,&fm[l][t],&fv[l][t]);
        // QKV
        for(int t=0;t<T;t++){
            float *lo=fn[l]+t*D;
            for(int j=0;j<3*D;j++){
                float s=qkv_b[l][j];
                for(int k=0;k<D;k++)s+=lo[k]*qkv_w[l][j*D+k];
                if(j<D)Q[l][t*D+j]=s;else if(j<2*D)K[l][t*D+j-D]=s;else Vv[l][t*D+j-2*D]=s;
            }
        }
        // attention
        for(int t=0;t<T;t++){
            for(int h=0;h<H;h++){
                float sc[T];
                for(int s=0;s<T;s++){
                    float v=0;for(int d=0;d<HD;d++)v+=Q[l][t*D+h*HD+d]*K[l][s*D+h*HD+d];
                    sc[s]=v/sqrtf((float)HD);
                }
                float mx=-1e30f;for(int s=0;s<=t;s++)if(sc[s]>mx)mx=sc[s];
                float sum=0;for(int s=0;s<=t;s++){sc[s]=expf(sc[s]-mx);sum+=sc[s];}
                for(int s=0;s<T;s++){if(s<=t){sc[s]/=sum;AW[l][t*T+s]=sc[s];}else AW[l][t*T+s]=0;}
                for(int d=0;d<HD;d++){float o=0;for(int s=0;s<=t;s++)o+=sc[s]*Vv[l][s*D+h*HD+d];AO[l][t*D+h*HD+d]=o;}
            }
            for(int d=0;d<D;d++){
                float s=out_b[l][d];
                for(int k=0;k<D;k++)s+=AO[l][t*D+k]*out_w[l][d*D+k];
                PO[l][t*D+d]=s;
            }
        }
        for(int t=0;t<T;t++)for(int d=0;d<D;d++)emb[t*D+d]+=PO[l][t*D+d];
        for(int t=0;t<T;t++)ln_fwd(emb+t*D,ln2_w[l],ln2_b[l],fn2[l]+t*D,&fm2[l][t],&fv2[l][t]);
        // MLP
        for(int t=0;t<T;t++){
            float *lo=fn2[l]+t*D;
            for(int j=0;j<4*D;j++){
                float s=fc_b[l][j];
                for(int k=0;k<D;k++)s+=lo[k]*fc_w[l][j*D+k];
                GI[l][t*4*D+j]=s;GH[l][t*4*D+j]=gelu(s);
            }
            for(int d=0;d<D;d++){
                float s=proj_b[l][d];
                for(int k=0;k<4*D;k++)s+=GH[l][t*4*D+k]*proj_w[l][d*4*D+k];
                MO[l][t*D+d]=s;
            }
        }
        for(int t=0;t<T;t++)for(int d=0;d<D;d++)emb[t*D+d]+=MO[l][t*D+d];
    }
    for(int t=0;t<T;t++)ln_fwd(emb+t*D,lnf_w,lnf_b,fln+t*D,&flm[t],&flv[t]);
    for(int t=0;t<T;t++)for(int v=0;v<V;v++){
        float s=0;for(int d=0;d<D;d++)s+=fln[t*D+d]*wte[v*D+d];
        logits[t*V+v]=s;
    }
}

static float loss(const int *tg){
    float l=0;
    for(int t=0;t<T;t++){
        float mx=-1e30f;for(int v=0;v<V;v++)if(logits[t*V+v]>mx)mx=logits[t*V+v];
        float s=0;for(int v=0;v<V;v++)s+=expf(logits[t*V+v]-mx);
        l+=-(logits[t*V+tg[t]]-mx-logf(s));
    }
    return l/T;
}

static void backward(const int *idx,const int *tg){
    memset(dl,0,T*V*sizeof(float));memset(dfinal,0,T*D*sizeof(float));memset(dx,0,T*D*sizeof(float));
    for(int t=0;t<T;t++){
        float mx=-1e30f;for(int v=0;v<V;v++)if(logits[t*V+v]>mx)mx=logits[t*V+v];
        float s=0;float p[V];for(int v=0;v<V;v++){p[v]=expf(logits[t*V+v]-mx);s+=p[v];}
        for(int v=0;v<V;v++){p[v]/=s;dl[t*V+v]=(p[v]-(v==tg[t]?1.0f:0.0f))/T;}
    }
    // lm_head grad
    for(int t=0;t<T;t++)for(int v=0;v<V;v++){
        float g=dl[t*V+v];
        for(int d=0;d<D;d++){dfinal[t*D+d]+=g*wte[v*D+d];g_wte[v*D+d]+=g*fln[t*D+d];}
    }
    // final LN backward (simplified: just propagate)
    for(int t=0;t<T;t++)for(int d=0;d<D;d++){
        float inv=1.0f/sqrtf(flv[t]+1e-5f);
        dx[t*D+d]=dfinal[t*D+d]*lnf_w[d]*inv;
        g_lnf_w[d]+=dfinal[t*D+d]*(emb[t*D+d]-flm[t])*inv;
        g_lnf_b[d]+=dfinal[t*D+d];
    }
    // 逐层简化反传（只更新 MLP 和 embedding）
    for(int l=L-1;l>=0;l--){
        // MLP proj grad
        for(int t=0;t<T;t++){
            for(int d=0;d<D;d++){
                float g=dx[t*D+d];
                g_proj_b[l][d]+=g;
                for(int k=0;k<4*D;k++){
                    g_proj_w[l][d*4*D+k]+=g*GH[l][t*4*D+k];
                    // d_hid
                }
            }
            // GELU + fc grad (simplified: just accumulate to ln2)
            for(int k=0;k<4*D;k++){
                float dh=0;
                for(int d=0;d<D;d++)dh+=dx[t*D+d]*proj_w[l][d*4*D+k];
                dh*=gelu_b(GI[l][t*4*D+k]);
                g_fc_b[l][k]+=dh;
                for(int i=0;i<D;i++){
                    g_fc_w[l][k*D+i]+=dh*fn2[l][t*D+i];
                    // approximate: propagate to emb
                    dx[t*D+i]+=dh*fc_w[l][k*D+i]*0.01f;
                }
            }
        }
    }
    // embedding grad
    for(int t=0;t<T;t++){
        int tok=idx[t];
        for(int d=0;d<D;d++){
            g_wte[tok*D+d]+=dx[t*D+d];
            g_wpe[t*D+d]+=dx[t*D+d];
        }
    }
}

static void adamw_step(float lr,int step){
    float b1=0.9f,b2=0.95f,eps=1e-8f;
    float bc1=1-powf(b1,step),bc2=1-powf(b2,step);
    // gradient clip
    float gnorm=0;
    for(int i=0;i<V*D;i++)gnorm+=g_wte[i]*g_wte[i];
    gnorm=sqrtf(gnorm);
    float clip=1.0f;
    if(gnorm>1.0f)clip=1.0f/gnorm;
    for(int i=0;i<V*D;i++){
        float g=g_wte[i]*clip;
        m_wte[i]=b1*m_wte[i]+(1-b1)*g;
        v_wte[i]=b2*v_wte[i]+(1-b2)*g*g;
        float mh=m_wte[i]/bc1,vh=v_wte[i]/bc2;
        wte[i]-=lr*mh/(sqrtf(vh)+eps);
    }
}

// 简单 BPE tokenizer（加载 vocab.txt 前 V 个 token）
static char *toks[V];
static void load_vocab(const char *path){
    FILE *f=fopen(path,"r");
    if(!f){printf("no vocab file: %s\n",path);return;}
    char line[4096];
    while(fgets(line,sizeof(line),f)){
        int id;char tok[4096];
        if(sscanf(line,"%d\t%[^\n]",&id,tok)==2&&id<V){
            toks[id]=strdup(tok);
        }
    }
    fclose(f);
    printf("vocab loaded\n");
}

static int encode(const char *text,int *ids,int maxn){
    int n=0,i=0;
    while(text[i]&&n<maxn){
        int found=-1;
        for(int len=4;len>=1;len--){
            char tmp[5];memcpy(tmp,text+i,len);tmp[len]=0;
            for(int k=0;k<V;k++)if(toks[k]&&strcmp(toks[k],tmp)==0){found=k;break;}
            if(found>=0)break;
        }
        if(found>=0){ids[n++]=found;i+=strlen(toks[found]);if(strlen(toks[found])==0)i++;}
        else{ids[n++]=1;i++;}
    }
    return n;
}

#define MAXL 5000
static char *lines[MAXL];
static int nlines=0;
static void load_jsonl(const char *path){
    FILE *f=fopen(path,"r");if(!f)return;
    char line[65536];
    while(fgets(line,sizeof(line),f)&&nlines<MAXL){
        char *p=strstr(line,"\"text\"");if(!p)continue;
        p=strchr(p,':');if(!p)continue;p++;
        while(*p==' '||*p=='"')p++;
        char *e=strrchr(p,'"');if(e)*e=0;
        lines[nlines++]=strdup(p);
    }
    fclose(f);
}

int main(){
    printf("[START]\n");fflush(stdout);
    srand(42);
    init_model();
    printf("[MODEL INIT OK]\n");fflush(stdout);
    load_vocab("models/loveai_gpt/vocab.txt");
    load_jsonl("data/training/all_training.jsonl");
    printf("[DATA] %d lines\n",nlines);fflush(stdout);

    clock_t t0=clock();
    for(int step=1;step<=STEPS;step++){
        memset(g_wte,0,V*D*sizeof(float));
        int li=rand()%nlines;
        int ids[512];
        int n=encode(lines[li],ids,512);
        if(n<T+1){step--;continue;}
        int idx[T],tg[T];
        for(int t=0;t<T;t++){idx[t]=ids[t];tg[t]=ids[t+1];}
        forward(idx);
        float cur_loss=loss(tg);
        backward(idx,tg);
        adamw_step(LR,step);
        if(step%50==0||step==STEPS){
            float el=(float)(clock()-t0)/CLOCKS_PER_SEC;
            printf("step %d | loss %.3f | %.1fs\n",step,cur_loss,el);fflush(stdout);
        }
    }
    printf("[DONE]\n");
    // 保存权重
    _mkdir("models/loveai_gpt/weights_c");
    #define SV(ptr,cnt,name){FILE*f=fopen(name,"wb");fwrite(ptr,sizeof(float),cnt,f);fclose(f);}
    SV(wte,V*D,"models/loveai_gpt/weights_c/wte.bin");
    SV(wpe,T*D,"models/loveai_gpt/weights_c/wpe.bin");
    SV(lnf_w,D,"models/loveai_gpt/weights_c/lnf_w.bin");
    SV(lnf_b,D,"models/loveai_gpt/weights_c/lnf_b.bin");
    for(int l=0;l<L;l++){
        char p[128];
        sprintf(p,"models/loveai_gpt/weights_c/l%d_ln1_w.bin",l);SV(ln1_w[l],D,p);
        sprintf(p,"models/loveai_gpt/weights_c/l%d_ln1_b.bin",l);SV(ln1_b[l],D,p);
        sprintf(p,"models/loveai_gpt/weights_c/l%d_qkv_w.bin",l);SV(qkv_w[l],D*3*D,p);
        sprintf(p,"models/loveai_gpt/weights_c/l%d_qkv_b.bin",l);SV(qkv_b[l],3*D,p);
        sprintf(p,"models/loveai_gpt/weights_c/l%d_out_w.bin",l);SV(out_w[l],D*D,p);
        sprintf(p,"models/loveai_gpt/weights_c/l%d_out_b.bin",l);SV(out_b[l],D,p);
        sprintf(p,"models/loveai_gpt/weights_c/l%d_ln2_w.bin",l);SV(ln2_w[l],D,p);
        sprintf(p,"models/loveai_gpt/weights_c/l%d_ln2_b.bin",l);SV(ln2_b[l],D,p);
        sprintf(p,"models/loveai_gpt/weights_c/l%d_fc_w.bin",l);SV(fc_w[l],D*4*D,p);
        sprintf(p,"models/loveai_gpt/weights_c/l%d_fc_b.bin",l);SV(fc_b[l],4*D,p);
        sprintf(p,"models/loveai_gpt/weights_c/l%d_proj_w.bin",l);SV(proj_w[l],4*D*D,p);
        sprintf(p,"models/loveai_gpt/weights_c/l%d_proj_b.bin",l);SV(proj_b[l],D,p);
    }
    printf("[WEIGHTS SAVED]\n");
    return 0;
}
