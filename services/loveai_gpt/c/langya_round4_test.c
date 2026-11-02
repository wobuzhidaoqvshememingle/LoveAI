// langya_round4_test.c
#include <stdio.h>
int dopamine_timing(void);
int entropy_decay(int);
void mirror_style_apply(const char*,char*,int);
void habituation_check(int,char*,int);
void gender_detect(const char*,char*,int);
void positive_loop_check(int*,int*);
void growth_after_stress(char*,int);
void deinhibition_postconflict(char*,int);
int main(void) {
    char buf[128]; int a,b;
    printf("=== 第五轮 8 个神经科学/进化机制测试 ===\n\n");
    printf("[33] dopamine: %d秒延迟\n", dopamine_timing());
    printf("[34] entropy: 衰减=%d点\n", entropy_decay(7));
    printf("[35] mirror: "); mirror_style_apply("短句",buf,128); printf("同步=%s\n",buf);
    printf("[36] habituation(goodness=90): "); habituation_check(90,buf,128); printf("%s\n",buf);
    printf("[37] gender: "); gender_detect("hi",buf,128); printf("%s\n",buf);
    positive_loop_check(&a,&b); printf("[38] positive_loop: in=%d trend=%d\n",a,b);
    printf("[39] growth: "); growth_after_stress(buf,128); printf("%s\n",buf);
    printf("[40] deinhibition: "); deinhibition_postconflict(buf,128); printf("%s\n",buf);
    return 0;
}
