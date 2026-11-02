// emotion.h - 情绪标签 + 强度 + Gross 五阶段（规则 6/7/8）
#ifndef LOVEAI_RULES_EMOTION_H
#define LOVEAI_RULES_EMOTION_H

#include "state.h"

#ifdef __cplusplus
extern "C" {
#endif

// 分析用户文本，更新 s->emotion_label / emotion_intensity / emotion_stage
void emotion_update(LoveAIState *s, const char *text);

// 爆发时命名模板：把 emotion_label 转成"听上去你现在挺____的"
// 写入 buf（至少 64 字节）
void emotion_name_template(const LoveAIState *s, char *buf, int bufsz);

// 强度匹配：根据用户强度返回建议的回复句长上限（字数）
int emotion_reply_length_cap(const LoveAIState *s);

// 硬锁：情绪爆发前 2 轮（PEAK/AROUSING）禁止给建议
// 返回 1=允许给建议，0=禁止
int emotion_advice_allowed(const LoveAIState *s);

#ifdef __cplusplus
}
#endif

#endif
