/* rules/multi_factor.c — 多因子关系得分计算器
 *
 * 综合多个因子计算关系得分：
 *   · affection      好感度 (0.0 ~ 1.0)
 *   · reply_speed    回复速度（秒，越小越好）
 *   · mood           情绪状态 (-1.0 ~ 1.0)
 *   · init_freq      主动联系频率（次/天，0~5 归一化）
 *   · consistency    一致性 (0.0 ~ 1.0)
 *
 * 加权求和输出 0.0~1.0 的综合分。
 * 带 main() 自测。
 */
#include <stdio.h>
#include <math.h>

/* 权重（总和 = 1.0） */
#define W_AFFECTION   0.30
#define W_REPLY_SPEED 0.20
#define W_MOOD        0.20
#define W_INIT_FREQ   0.15
#define W_CONSISTENCY 0.15

/* 回复速度归一化：60 秒内满分，超过 300 秒趋近 0 */
static double normalize_reply_speed(double sec) {
    if (sec <= 0.0) return 1.0;
    if (sec >= 300.0) return 0.0;
    /* 线性衰减：60s=1.0, 300s=0.0 */
    double v = 1.0 - (sec - 60.0) / 240.0;
    if (v < 0.0) v = 0.0;
    if (v > 1.0) v = 1.0;
    return v;
}

/* 主动频率归一化：0 次=0，5 次及以上=1 */
static double normalize_init_freq(double freq) {
    if (freq <= 0.0) return 0.0;
    if (freq >= 5.0) return 1.0;
    return freq / 5.0;
}

/* 情绪归一化：-1~1 -> 0~1 */
static double normalize_mood(double mood) {
    double v = (mood + 1.0) / 2.0;
    if (v < 0.0) v = 0.0;
    if (v > 1.0) v = 1.0;
    return v;
}

/* 截断到 [0,1] */
static double clamp01(double v) {
    if (v < 0.0) return 0.0;
    if (v > 1.0) return 1.0;
    return v;
}

double compute_multi_factor_score(
    double affection,
    double reply_speed_sec,
    double mood,
    double init_freq,
    double consistency
) {
    double a = clamp01(affection);
    double r = normalize_reply_speed(reply_speed_sec);
    double m = normalize_mood(mood);
    double f = normalize_init_freq(init_freq);
    double c = clamp01(consistency);

    double score = W_AFFECTION   * a +
                   W_REPLY_SPEED * r +
                   W_MOOD        * m +
                   W_INIT_FREQ   * f +
                   W_CONSISTENCY * c;
    return clamp01(score);
}

#ifdef MULTI_FACTOR_MAIN
int main(void) {
    /* 甜蜜期：好感高、回得快、情绪正、主动多、一致 */
    double s1 = compute_multi_factor_score(0.9, 10.0, 0.8, 3.0, 0.9);
    /* 冷淡期：好感低、回得慢、情绪负、不主动、不一致 */
    double s2 = compute_multi_factor_score(0.3, 600.0, -0.5, 0.2, 0.4);
    /* 普通平稳 */
    double s3 = compute_multi_factor_score(0.6, 60.0, 0.0, 1.0, 0.7);

    printf("甜蜜期: %.3f\n", s1);
    printf("冷淡期: %.3f\n", s2);
    printf("平稳期: %.3f\n", s3);
    return 0;
}
#endif
