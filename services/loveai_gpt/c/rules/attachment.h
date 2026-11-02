// attachment.h - 依恋类型前 10 轮滑动推断 + 模板池切换（规则 4）
// 落库批次一/项目10：好感度 0-1000 六段刻度（陌生/眼熟/熟人/亲近/挚友/密友）
#ifndef LOVEAI_RULES_ATTACHMENT_H
#define LOVEAI_RULES_ATTACHMENT_H

#include "state.h"

#ifdef __cplusplus
extern "C" {
#endif

// 每轮根据用户文本投票，更新 s->attachment_votes
void attachment_update(LoveAIState *s, const char *text);

// 从投票推断最终 attachment_style（前 10 轮后稳定）
void attachment_infer(LoveAIState *s);

// 硬约束：给定候选回复，检查是否违反依恋类型规则
// 返回 1=允许，0=违反（需要替换）
// 焦虑型：禁用"你想多了"
// 回避型：回复长度 ≤ 40 字
int attachment_check_reply(const LoveAIState *s, const char *reply);

// ---------- 好感度六段（0-1000） ----------
// 六段分界：陌生[0,28) 眼熟[28,150) 熟人[150,400) 亲近[400,700) 挚友[700,900) 密友[900,1000]
enum { AFFECTION_BOUND_STRANGER = 0, AFFECTION_BOUND_FAMILIAR = 28,
       AFFECTION_BOUND_ACQUAINT = 150, AFFECTION_BOUND_CLOSE = 400,
       AFFECTION_BOUND_SOULMATE = 700, AFFECTION_BOUND_INTIMATE = 900,
       AFFECTION_MAX = 1000 };

typedef enum {
    AFF_STRANGER = 0,   // 陌生
    AFF_FAMILIAR,       // 眼熟
    AFF_ACQUAINT,       // 熟人
    AFF_CLOSE,          // 亲近
    AFF_SOULMATE,       // 挚友
    AFF_INTIMATE,       // 密友
    AFF_COUNT
} AffectionStage;

// 按好感度归段（0..1000）
int affection_stage(int score);

// 每段主动搭话概率 0..1（陌生低→密友高，连续递增）
float affection_talk_prob(int score);

// 话术模板权重 0..1（亲密段用更多亲密模板）
float affection_template_weight(int score);

// 好感度增减，夹在 0..1000
int affection_update(LoveAIState *s, int delta);

// 好感度慢衰减：关系长期契约，衰减慢于记忆（每 30 天无互动 -1）
int affection_decay(LoveAIState *s, int days_since_last_interact);

#ifdef __cplusplus
}
#endif

#endif
