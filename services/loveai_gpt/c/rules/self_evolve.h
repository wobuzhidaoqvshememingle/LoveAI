// self_evolve.h - 策略自进化（效果好权重自动提高）
#ifndef LOVEAI_SELF_EVOLVE_H
#define LOVEAI_SELF_EVOLVE_H
#ifdef __cplusplus
extern "C" {
#endif
void self_evolve_log(const char *strategy, int accepted);
double self_evolve_weight(const char *strategy);
void self_evolve_top(int n, char *out, int outsz);
#ifdef __cplusplus
}
#endif
#endif
