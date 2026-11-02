// escalate.h - 吵架断路器（规则 11）
#ifndef LOVEAI_RULES_ESCALATE_H
#define LOVEAI_RULES_ESCALATE_H

#include "state.h"

#ifdef __cplusplus
extern "C" {
#endif

// 分析用户文本，更新 s->agg_score / escalate_cnt / cooling_down
void escalate_update(LoveAIState *s, const char *text);

// 断路器：累计 agg_score>=2 三次 → 进入冷却
// 返回 1=断路器触发，LoveAI 应输出"你先缓缓，我在听"
int escalate_breaker_tripped(const LoveAIState *s);

#ifdef __cplusplus
}
#endif

#endif
