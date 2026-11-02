// tom.h - ToM 三槽（belief/intent/inferred_need）+ "没事"改写（规则 5）
#ifndef LOVEAI_RULES_TOM_H
#define LOVEAI_RULES_TOM_H

#include "state.h"

#ifdef __cplusplus
extern "C" {
#endif

// 每轮更新 ToM 三槽
void tom_update(LoveAIState *s, const char *user_text);

// "没事/算了" + 近3轮负面 → 强制改写为 INTENT_REASSURE
// 返回 1=触发改写，0=不触发
int tom_rewrite_when_fine(LoveAIState *s, const char *user_text);

#ifdef __cplusplus
}
#endif

#endif
