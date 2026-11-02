// oxytocin.h - 绑定进度 + 模板池门控（规则 3）
#ifndef LOVEAI_RULES_OXYTOCIN_H
#define LOVEAI_RULES_OXYTOCIN_H

#include "state.h"

#ifdef __cplusplus
extern "C" {
#endif

// 每轮根据用户消息质量更新 oxytocin_level
// 积极/自我暴露 +，冷淡/争吵 -
void oxytocin_update(LoveAIState *s, const char *user_text, const char *ai_reply);

// 门控：是否允许调情/暧昧模板
// <20 禁调情；>60 解锁专属昵称
int oxytocin_allow_flirt(const LoveAIState *s);
int oxytocin_allow_nickname(const LoveAIState *s);

#ifdef __cplusplus
}
#endif

#endif
