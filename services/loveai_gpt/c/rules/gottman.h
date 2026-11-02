// gottman.h - Gottman 四骑士输出侧硬约束（规则 17）
#ifndef LOVEAI_RULES_GOTTMAN_H
#define LOVEAI_RULES_GOTTMAN_H

#include "state.h"

#ifdef __cplusplus
extern "C" {
#endif

// 检查候选回复是否含四骑士禁语（你总是/你从来/辩护/冷战）
// 返回 1=通过，0=违规
int gottman_check_reply(const LoveAIState *s, const char *reply);

// 用户连续沉默轮数 +1，返回是否需要主动发"还在吗"
int gottman_needs_probe(LoveAIState *s);

#ifdef __cplusplus
}
#endif

#endif
