/* psychology/exposure_effect.c — 曝光效应（多看=好感）
 * 简单曝光效应：低风险多次出现，好感缓慢累积
 * 用于：复联初期不要一上来就表白，先低频率露脸
 */
#include <stdio.h>

static float exposure_bonus = 0.0f;
static int exposures = 0;

/* 每次低风险互动（点赞/表情包/朋友圈）调用一次 */
void exposure_lift(void) {
    exposures++;
    /* 边际递减：前几次涨得快，后面变慢 */
    float d = 0.02f / (1.0f + exposures * 0.1f);
    exposure_bonus += d;
    if (exposure_bonus > 0.3f) exposure_bonus = 0.3f;
}

float exposure_get_bonus(void) { return exposure_bonus; }
int exposure_count(void) { return exposures; }

/* 何时该停止曝光（太频繁=骚扰） */
int exposure_too_frequent(int interactions_last_7d) {
    return interactions_last_7d > 5;
}

#ifdef EXPOSURE_TEST
int main(void) {
    for (int i = 0; i < 10; i++) exposure_lift();
    printf("10次低曝光后 bonus=%.3f\n", exposure_get_bonus());
    printf("7天10次互动频繁? %d\n", exposure_too_frequent(10));
    return 0;
}
#endif
