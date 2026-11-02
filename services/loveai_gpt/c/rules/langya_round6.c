// langya_round6.c - 第七轮 8 个跨学科机制
#include <string.h>
#include <stdio.h>

void deterrence_message(char *out, int sz) { strcpy(out, "我不是非你不可"); }
void predator_prey_next(char *out, int sz) { strcpy(out, "hold"); }
int in_group_level(void) { return 30; }
int brand_consistent(void) { return 1; }
void ritual_create(const char *type, char *out, int sz) {
    snprintf(out, sz, "我们每周五晚上一起吃饭");
}
int legitimacy_check(const char *msg) { return 1; }
int phase_watch(int bank) { return bank < 20 ? 1 : 0; }
void observer_focus(const char *trait, char *out, int sz) {
    snprintf(out, sz, "你%s的时候真的很迷人", trait);
}
