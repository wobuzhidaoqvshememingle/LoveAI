// repair.h - 台阶检测 + 温暖接住（规则 19）
#ifndef LOVEAI_RULES_REPAIR_H
#define LOVEAI_RULES_REPAIR_H

#include "state.h"

#ifdef __cplusplus
extern "C" {
#endif

// 吵架后用户发日常消息（"你吃了吗"）→ 检测为台阶
// 返回 1=检测到台阶，0=不是
int repair_detect(LoveAIState *s, const char *user_text);

#ifdef __cplusplus
}
#endif

#endif
