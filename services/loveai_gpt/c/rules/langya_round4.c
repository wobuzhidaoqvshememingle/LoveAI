// langya_round4.c - 第五轮 8 个神经科学/进化/系统论机制
#include <string.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>

// 33. dopamine_timing
int dopamine_timing(void) { srand((unsigned)time(NULL)); return 30 + rand()%91; }

// 34. entropy_decay
int entropy_decay(int day) { return day * 2; }

// 35. mirror_style
void mirror_style_apply(const char *theirs, char *out, int outsz) {
    strncpy(out, theirs, outsz-1);
}

// 36. habituation
void habituation_check(int goodness, char *out, int outsz) {
    if (goodness > 80) strcpy(out, "波动");
    else strcpy(out, "保持");
}

// 37. gender_strategy
void gender_detect(const char *msg, char *out, int outsz) {
    strcpy(out, "通用策略");
}

// 38. positive_loop
int g_loop = 0; int g_trend = 1;
void positive_loop_check(int *in_loop, int *trend) {
    *in_loop = g_loop; *trend = g_trend;
}

// 39. growth_after_stress
void growth_after_stress(char *out, int outsz) {
    strcpy(out, "我们一起走过来了");
}

// 40. deinhibition_postconflict
void deinhibition_postconflict(char *out, int outsz) {
    strcpy(out, "能跟你吵架说明我信任你");
}
