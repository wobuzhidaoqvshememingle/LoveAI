// generate.c - LoveAI-GPT C 推理 CLI
// 编译: gcc -O2 -o loveai_gpt_cli.exe generate.c -lm
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <shellapi.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <time.h>

// 竞品核心规则落库层（rules_integration.c）：--rules-selftest 时自检
void rules_selftest(void);
// rules/ 模块接线：在推理主循环里真实调用
#include "state.h"
#include "fsm.h"
#include "emotion.h"
#include "attachment.h"
#include "gottman.h"
#include "repair.h"
#include "trust_gate.h"

#define V 2000
#define T 64
#define D 64
#define L 2
#define H 4
#define HD (D/H)

static float *wte,*wpe,*lnf_w,*lnf_b;
static float *ln1_w[L],*ln1_b[L],*qkv_w[L],*qkv_b[L],*out_w[L],*out_b[L];
static float *ln2_w[L],*ln2_b[L],*fc_w[L],*fc_b[L],*proj_w[L],*proj_b[L];
static float *emb,*fln,*flm,*flv,*logits;
static float *fn[L],*fm[L],*fv[L];
static float *Q[L],*K[L],*Vv[L],*AW[L],*AO[L],*PO[L];
static float *fn2[L],*fm2[L],*fv2[L],*GI[L],*GH[L],*MO[L];
static char *toks[V];

static void load_f(float *p,int n,const char *path){
    FILE *f=fopen(path,"rb");
    if(!f){fprintf(stderr,"no file: %s\n",path);exit(1);}
    fread(p,sizeof(float),n,f);fclose(f);
}

static void load_weights(){
    char base[512];snprintf(base,sizeof(base),"models/loveai_gpt/weights_c");
    wte=malloc(V*D*sizeof(float));wpe=malloc(T*D*sizeof(float));
    lnf_w=malloc(D*sizeof(float));lnf_b=malloc(D*sizeof(float));
    char p[512];
    snprintf(p,sizeof(p),"%s/wte.bin",base);load_f(wte,V*D,p);
    snprintf(p,sizeof(p),"%s/wpe.bin",base);load_f(wpe,T*D,p);
    snprintf(p,sizeof(p),"%s/lnf_w.bin",base);load_f(lnf_w,D,p);
    snprintf(p,sizeof(p),"%s/lnf_b.bin",base);load_f(lnf_b,D,p);
    for(int l=0;l<L;l++){
        ln1_w[l]=malloc(D*sizeof(float));ln1_b[l]=malloc(D*sizeof(float));
        qkv_w[l]=malloc(D*3*D*sizeof(float));qkv_b[l]=malloc(3*D*sizeof(float));
        out_w[l]=malloc(D*D*sizeof(float));out_b[l]=malloc(D*sizeof(float));
        ln2_w[l]=malloc(D*sizeof(float));ln2_b[l]=malloc(D*sizeof(float));
        fc_w[l]=malloc(D*4*D*sizeof(float));fc_b[l]=malloc(4*D*sizeof(float));
        proj_w[l]=malloc(4*D*D*sizeof(float));proj_b[l]=malloc(D*sizeof(float));
        snprintf(p,sizeof(p),"%s/l%d_ln1_w.bin",base,l);load_f(ln1_w[l],D,p);
        snprintf(p,sizeof(p),"%s/l%d_ln1_b.bin",base,l);load_f(ln1_b[l],D,p);
        snprintf(p,sizeof(p),"%s/l%d_qkv_w.bin",base,l);load_f(qkv_w[l],D*3*D,p);
        snprintf(p,sizeof(p),"%s/l%d_qkv_b.bin",base,l);load_f(qkv_b[l],3*D,p);
        snprintf(p,sizeof(p),"%s/l%d_out_w.bin",base,l);load_f(out_w[l],D*D,p);
        snprintf(p,sizeof(p),"%s/l%d_out_b.bin",base,l);load_f(out_b[l],D,p);
        snprintf(p,sizeof(p),"%s/l%d_ln2_w.bin",base,l);load_f(ln2_w[l],D,p);
        snprintf(p,sizeof(p),"%s/l%d_ln2_b.bin",base,l);load_f(ln2_b[l],D,p);
        snprintf(p,sizeof(p),"%s/l%d_fc_w.bin",base,l);load_f(fc_w[l],D*4*D,p);
        snprintf(p,sizeof(p),"%s/l%d_fc_b.bin",base,l);load_f(fc_b[l],4*D,p);
        snprintf(p,sizeof(p),"%s/l%d_proj_w.bin",base,l);load_f(proj_w[l],4*D*D,p);
        snprintf(p,sizeof(p),"%s/l%d_proj_b.bin",base,l);load_f(proj_b[l],D,p);
    }
    emb=malloc(T*D*sizeof(float));fln=malloc(T*D*sizeof(float));
    flm=malloc(T*sizeof(float));flv=malloc(T*sizeof(float));
    logits=malloc(T*V*sizeof(float));
    for(int l=0;l<L;l++){
        fn[l]=malloc(T*D*sizeof(float));fm[l]=malloc(T*sizeof(float));fv[l]=malloc(T*sizeof(float));
        Q[l]=malloc(T*D*sizeof(float));K[l]=malloc(T*D*sizeof(float));Vv[l]=malloc(T*D*sizeof(float));
        AW[l]=malloc(T*T*sizeof(float));AO[l]=malloc(T*D*sizeof(float));PO[l]=malloc(T*D*sizeof(float));
        fn2[l]=malloc(T*D*sizeof(float));fm2[l]=malloc(T*sizeof(float));fv2[l]=malloc(T*sizeof(float));
        GI[l]=malloc(T*4*D*sizeof(float));GH[l]=malloc(T*4*D*sizeof(float));MO[l]=malloc(T*D*sizeof(float));
    }
}

static void load_vocab(){
    FILE *f=fopen("models/loveai_gpt/vocab.txt","r");
    if(!f)return;
    char line[4096];
    while(fgets(line,sizeof(line),f)){
        int id;char tok[4096];
        if(sscanf(line,"%d\t%[^\n]",&id,tok)==2&&id<V)toks[id]=strdup(tok);
    }
    fclose(f);
}

static void ln_fwd(const float *x,const float *w,const float *b,float *out,float *mn,float *vr){
    float m=0;for(int i=0;i<D;i++)m+=x[i];m/=D;
    float v=0;for(int i=0;i<D;i++){float d=x[i]-m;v+=d*d;}v/=D;
    float inv=1.0f/sqrtf(v+1e-5f);
    for(int i=0;i<D;i++)out[i]=(x[i]-m)*inv*w[i]+b[i];
    *mn=m;*vr=v;
}
static float gelu(float x){float i=0.79788456f*(x+0.044715f*x*x*x);return 0.5f*x*(1+tanhf(i));}

static void forward(const int *idx,int tlen){
    for(int t=0;t<tlen;t++)for(int d=0;d<D;d++)emb[t*D+d]=wte[idx[t]*D+d]+wpe[t*D+d];
    for(int l=0;l<L;l++){
        for(int t=0;t<tlen;t++)ln_fwd(emb+t*D,ln1_w[l],ln1_b[l],fn[l]+t*D,&fm[l][t],&fv[l][t]);
        for(int t=0;t<tlen;t++){
            float *lo=fn[l]+t*D;
            for(int j=0;j<3*D;j++){
                float s=qkv_b[l][j];
                for(int k=0;k<D;k++)s+=lo[k]*qkv_w[l][j*D+k];
                if(j<D)Q[l][t*D+j]=s;else if(j<2*D)K[l][t*D+j-D]=s;else Vv[l][t*D+j-2*D]=s;
            }
        }
        for(int t=0;t<tlen;t++){
            for(int h=0;h<H;h++){
                float sc[T];
                for(int s=0;s<tlen;s++){
                    float v=0;for(int d=0;d<HD;d++)v+=Q[l][t*D+h*HD+d]*K[l][s*D+h*HD+d];
                    sc[s]=v/sqrtf((float)HD);
                }
                float mx=-1e30f;for(int s=0;s<=t;s++)if(sc[s]>mx)mx=sc[s];
                float sum=0;for(int s=0;s<=t;s++){sc[s]=expf(sc[s]-mx);sum+=sc[s];}
                for(int s=0;s<tlen;s++){if(s<=t){sc[s]/=sum;AW[l][t*T+s]=sc[s];}else AW[l][t*T+s]=0;}
                for(int d=0;d<HD;d++){float o=0;for(int s=0;s<=t;s++)o+=sc[s]*Vv[l][s*D+h*HD+d];AO[l][t*D+h*HD+d]=o;}
            }
            for(int d=0;d<D;d++){
                float s=out_b[l][d];
                for(int k=0;k<D;k++)s+=AO[l][t*D+k]*out_w[l][d*D+k];
                PO[l][t*D+d]=s;
            }
        }
        for(int t=0;t<tlen;t++)for(int d=0;d<D;d++)emb[t*D+d]+=PO[l][t*D+d];
        for(int t=0;t<tlen;t++)ln_fwd(emb+t*D,ln2_w[l],ln2_b[l],fn2[l]+t*D,&fm2[l][t],&fv2[l][t]);
        for(int t=0;t<tlen;t++){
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
        for(int t=0;t<tlen;t++)for(int d=0;d<D;d++)emb[t*D+d]+=MO[l][t*D+d];
    }
    for(int t=0;t<tlen;t++)ln_fwd(emb+t*D,lnf_w,lnf_b,fln+t*D,&flm[t],&flv[t]);
    for(int t=0;t<tlen;t++)for(int v=0;v<V;v++){
        float s=0;for(int d=0;d<D;d++)s+=fln[t*D+d]*wte[v*D+d];
        logits[t*V+v]=s;
    }
}

static int encode(const char *text,int *ids){
    int n=0,i=0;
    while(text[i]&&n<T-1){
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

static int sample(float *row,float temp){
    float probs[V];float mx=-1e30f;
    for(int v=0;v<V;v++)if(row[v]>mx)mx=row[v];
    float sum=0;
    for(int v=0;v<V;v++){probs[v]=expf((row[v]-mx)/temp);sum+=probs[v];}
    float r=(float)rand()/RAND_MAX*sum;
    for(int v=0;v<V;v++){r-=probs[v];if(r<=0)return v;}
    return V-1;
}

int main(int argc,char **argv){
    // Windows 中文控制台垫片：把 UTF-16 命令行转成 UTF-8，否则 GBK 窄 argv
    // 与 rules 源码里的 UTF-8 中文字面量 strstr 匹配不上。
    {
        int wargc=0; LPWSTR *wargv = CommandLineToArgvW(GetCommandLineW(), &wargc);
        if (wargv) {
            for (int i=0; i<wargc && i<argc; i++) {
                int len = WideCharToMultiByte(CP_UTF8,0,wargv[i],-1,NULL,0,NULL,NULL);
                if (len>0) { char *u=(char*)malloc(len); WideCharToMultiByte(CP_UTF8,0,wargv[i],-1,u,len,NULL,NULL); argv[i]=u; }
            }
            LocalFree(wargv);
        }
    }
    const char *prompt="你在干嘛";
    for(int i=1;i<argc-1;i++)if(strcmp(argv[i],"--prompt")==0)prompt=argv[i+1];
    // 规则落库自检：不加载权重，快速验证 rules/ 模块已链进 exe
    if(argc>=2 && strcmp(argv[1],"--rules-selftest")==0){ rules_selftest(); return 0; }
    srand(time(NULL));
    load_weights();
    load_vocab();
    int idx[T];
    int n=encode(prompt,idx);
    if(n<1){printf("...\n");return 0;}
    int start=n;
    int gen_len=40;
    for(int step=0;step<gen_len;step++){
        forward(idx,n);
        int next=sample(logits+(n-1)*V,0.8f);
        idx[n++]=next;
        if(n>=T)break;
        if(next==2)break;
    }

    // ===== 规则接线：用户消息状态更新 + 候选回复硬约束 =====
    LoveAIState rs;
    state_init(&rs);
    state_on_user_message(&rs, prompt, (uint32_t)time(NULL));
    rs.turn_count = 1;
    fsm_update(&rs, prompt);
    emotion_update(&rs, prompt);
    attachment_update(&rs, prompt);
    printf("[state] intent=%d emotion=%d intensity=%d attachment=%d\n",
           rs.current_intent, rs.emotion_label, rs.emotion_intensity, rs.attachment_style);
    // 台阶检测
    if (repair_detect(&rs, prompt)) {
        printf("[repair] bank=%d (台阶命中，吵架态解除)\n", rs.emotional_bank);
    }
    // 信任门控：计划/邀约意图时检查
    if (rs.current_intent == INTENT_PLAN) {
        GateResult gr = trust_gate_check("invite", rs.oxytocin_level);
        printf("[trust] invite allowed=%d reason=%s\n", gr.allowed, gr.reason);
    }

    // 重建候选回复文本
    char reply[1024]; reply[0]=0;
    for(int i=start;i<n;i++){
        if(toks[idx[i]]){ strncat(reply,toks[idx[i]],sizeof(reply)-strlen(reply)-1); }
    }
    // gottman 四骑士硬约束
    if(!gottman_check_reply(&rs, reply)){
        printf("[gottman] BLOCKED: 四骑士模式命中，替换为安全兜底\n");
        strcpy(reply, "我听到了，你慢慢说");
    }
    // attachment 安全依附检查
    if(!attachment_check_reply(&rs, reply)){
        printf("[attachment] BLOCKED: 不安全依附触发，替换\n");
        strcpy(reply, "我在听，你说");
    }
    printf("%s\n", reply);
    return 0;
}
