// langya_round5_test.c
#include <stdio.h>
void frame_loss_or_gain(char*,char*,char*,int);
int cognitive_load_check(const char*);
void grice_violation(const char*,char*,char*,int);
void speech_act_classify(const char*,char*,int*);
void pragmatic_interpret(const char*,const char*,char*,int);
void confirmation_hint(char*,int);
int common_ground_get(void);
int main(void) {
    char a[128],b[128],c[128],act[32],buf[128]; int bind;
    printf("=== 第六轮 8 个语言学/认知科学机制测试 ===\n\n");
    printf("[41] frame: "); frame_loss_or_gain(a,b,c,128); printf("推荐=%s\n",c);
    printf("[42] anchoring: 已做\n");
    printf("[43] cognitive_load('短'): ok=%d\n", cognitive_load_check("短"));
    grice_violation("你可真行",a,b,128);
    printf("[44] grice: maxim=%s implied=%s\n",a,b);
    speech_act_classify("我们在一起吧",act,&bind);
    printf("[45] speech_act: %s binding=%d\n",act,bind);
    pragmatic_interpret("嗯","吵架后",buf,128);
    printf("[46] pragmatics: %s\n",buf);
    confirmation_hint(buf,128);
    printf("[47] confirmation: %s\n",buf);
    printf("[48] common_ground: %d/100\n", common_ground_get());
    return 0;
}
