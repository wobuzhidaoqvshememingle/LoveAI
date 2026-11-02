// attachment.c - 依恋类型推断 + 模板池切换
// 落库批次一/项目10：好感度 0-1000 六段（affection_* 系列）
#include "attachment.h"
#include <string.h>

static int contains(const char *hay, const char *needle) {
    return strstr(hay, needle) != NULL;
}

void attachment_update(LoveAIState *s, const char *text) {
    if (!text) return;
    // 焦虑型信号：反复确认、害怕被抛弃
    if (contains(text, "你是不是") || contains(text, "你不爱") || contains(text, "烦我") ||
        contains(text, "谁会喜欢") || contains(text, "又不理") || contains(text, "分手")) {
        s->attachment_votes[0]++;  // anxious
    }
    // 回避型信号：要空间、拒绝亲密、冷淡
    if (contains(text, "别管我") || contains(text, "我想静静") || contains(text, "不用你管") ||
        contains(text, "没事") || contains(text, "算了") || contains(text, "随便")) {
        s->attachment_votes[1]++;  // avoidant
    }
    // 安全型信号：直接表达需求、不极端
    if (contains(text, "我希望") || contains(text, "我觉得") || contains(text, "我想")) {
        s->attachment_votes[2]++;  // secure
    }
    attachment_infer(s);
}

void attachment_infer(LoveAIState *s) {
    // 前 10 轮内不强制判定；超过 10 轮取最高票
    if (s->turn_count < 10) {
        // 仍可预判
    }
    uint8_t a = s->attachment_votes[0];
    uint8_t b = s->attachment_votes[1];
    uint8_t c = s->attachment_votes[2];
    if (a == 0 && b == 0 && c == 0) {
        s->attachment_style = ATTACH_UNKNOWN;
        return;
    }
    if (a >= b && a >= c && a > 0) s->attachment_style = ATTACH_ANXIOUS;
    else if (b >= a && b >= c && b > 0) s->attachment_style = ATTACH_AVOIDANT;
    else s->attachment_style = ATTACH_SECURE;
}

int attachment_check_reply(const LoveAIState *s, const char *reply) {
    if (!reply) return 1;
    // 焦虑型：禁用"你想多了"
    if (s->attachment_style == ATTACH_ANXIOUS) {
        if (contains(reply, "你想多了")) return 0;
        if (contains(reply, "你太敏感")) return 0;
    }
    // 回避型：回复 ≤ 40 字（UTF-8 字节数粗算，40 字 ≈ 120 字节）
    if (s->attachment_style == ATTACH_AVOIDANT) {
        if (strlen(reply) > 120) return 0;
    }
    return 1;
}

/* ---------- 好感度六段（0-1000） ---------- */

/* 六段分界数组（AFF_COUNT+1=7 个边界点，段 i 对应 [BOUNDS[i], BOUNDS[i+1])）：
 * 陌生 <28 <眼熟 <150 <熟人 <400 <亲近 <700 <挚友 <900 <密友 ≤1000 */
static const int AFFECTION_BOUNDS[AFF_COUNT + 1] = {
    0, 28, 150, 400, 700, 900, 1000
};

int affection_stage(int score) {
    if (score <= 0) return AFF_STRANGER;
    for (int i = 1; i <= AFF_COUNT; i++) {
        if (score < AFFECTION_BOUNDS[i]) return i - 1;
    }
    return AFF_INTIMATE; /* >=1000 归密友 */
}

float affection_talk_prob(int score) {
    /* 陌生→密友 概率从 0.05 平滑升到 0.95（段内线性插值） */
    static const float prob[AFF_COUNT]  = { 0.05f, 0.15f, 0.35f, 0.55f, 0.75f, 0.95f };
    if (score <= 0) return prob[AFF_STRANGER];
    if (score >= AFFECTION_MAX) return prob[AFF_INTIMATE];
    for (int i = 0; i < AFF_COUNT; i++) {
        if (score < AFFECTION_BOUNDS[i + 1]) {
            int seg = i;
            int lo = AFFECTION_BOUNDS[seg];
            int hi = AFFECTION_BOUNDS[seg + 1];
            float t = (float)(score - lo) / (float)(hi - lo);
            if (t < 0.0f) t = 0.0f;
            if (t > 1.0f) t = 1.0f;
            return prob[seg] + (prob[seg + 1] - prob[seg]) * t;
        }
    }
    return prob[AFF_INTIMATE];
}

float affection_template_weight(int score) {
    /* 亲密段话术权重：挚友以上快速升高（0.2 → 1.0，段内线性插值） */
    static const float w[AFF_COUNT]     = { 0.20f, 0.30f, 0.45f, 0.60f, 0.80f, 1.00f };
    if (score <= 0) return w[AFF_STRANGER];
    if (score >= AFFECTION_MAX) return w[AFF_INTIMATE];
    for (int i = 0; i < AFF_COUNT; i++) {
        if (score < AFFECTION_BOUNDS[i + 1]) {
            int seg = i;
            int lo = AFFECTION_BOUNDS[seg];
            int hi = AFFECTION_BOUNDS[seg + 1];
            float t = (float)(score - lo) / (float)(hi - lo);
            if (t < 0.0f) t = 0.0f;
            if (t > 1.0f) t = 1.0f;
            return w[seg] + (w[seg + 1] - w[seg]) * t;
        }
    }
    return w[AFF_INTIMATE];
}

int affection_update(LoveAIState *s, int delta) {
    if (!s) return -1;
    int v = s->affection_score + delta;
    if (v < 0) v = 0;
    if (v > AFFECTION_MAX) v = AFFECTION_MAX;
    s->affection_score = v;
    return v;
}

int affection_decay(LoveAIState *s, int days_since_last_interact) {
    if (!s || days_since_last_interact < 0) return -1;
    /* 好感度慢衰减：每 30 天无互动 -1，关系是长期契约（远慢于记忆衰减） */
    int lose = days_since_last_interact / 30;
    if (lose > 0 && s->affection_score > 0) {
        s->affection_score -= lose;
        if (s->affection_score < 0) s->affection_score = 0;
    }
    return s->affection_score;
}
