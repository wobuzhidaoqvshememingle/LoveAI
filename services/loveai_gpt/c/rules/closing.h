// closing.h - 结尾器 + 首次会话 3 轮保护（规则 20）
#ifndef LOVEAI_RULES_CLOSING_H
#define LOVEAI_RULES_CLOSING_H

#include "state.h"

#ifdef __cplusplus
extern "C" {
#endif

// 检测用户是否要结束（"睡了"/"晚安"）
// 若要结束，把结尾语写入 buf（"好，我等你回来"）
// 返回 1=触发结尾，0=不触发
int closing_detect(LoveAIState *s, const char *user_text, char *buf, int bufsz);

// 首次会话前 3 轮：禁止调情/查户口
// 返回 1=允许发调情类内容，0=禁止
int closing_allow_flirt_early(const LoveAIState *s);

#ifdef __cplusplus
}
#endif

#endif
