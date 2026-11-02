// langya_round6_test.c
#include <stdio.h>
void deterrence_message(char*,int);
void predator_prey_next(char*,int);
int in_group_level(void);
int brand_consistent(void);
void ritual_create(const char*,char*,int);
int legitimacy_check(const char*);
int phase_watch(int);
void observer_focus(const char*,char*,int);
int main(void) {
    char buf[128];
    printf("=== 第七轮 8 个跨学科机制测试 ===\n\n");
    printf("[49] deterrence: "); deterrence_message(buf,128); printf("%s\n",buf);
    printf("[50] predator_prey: "); predator_prey_next(buf,128); printf("%s\n",buf);
    printf("[51] in_group: %d/100\n", in_group_level());
    printf("[52] brand_consistent: %d\n", brand_consistent());
    printf("[53] ritual: "); ritual_create("周五晚饭",buf,128); printf("%s\n",buf);
    printf("[54] legitimacy: %d\n", legitimacy_check("自愿"));
    printf("[55] phase_watch(bank=10): near_critical=%d\n", phase_watch(10));
    printf("[56] observer: "); observer_focus("认真",buf,128); printf("%s\n",buf);
    return 0;
}
