// misc.c - 剩余 P0 规则实现
#include "misc.h"
#include <string.h>
#include <stdio.h>

static int contains(const char *hay, const char *needle) {
    return strstr(hay, needle) != NULL;
}

// --- 规则 9：三需求诊断 ---
void need_starving_update(LoveAIState *s, const char *text) {
    if (!text) return;
    s->need_starving = 0;
    if (contains(text, "我自己") || contains(text, "非要我") || contains(text, "凭什么") ||
        contains(text, "我妈非要") || contains(text, "控制")) s->need_starving |= 1;
    if (contains(text, "做不好") || contains(text, "不行") || contains(text, "失败") ||
        contains(text, "我太笨") || contains(text, "没用")) s->need_starving |= 2;
    if (contains(text, "一个人") || contains(text, "孤独") || contains(text, "没人") ||
        contains(text, "想家")) s->need_starving |= 4;
}

// --- 规则 10：惊喜度预算 ---
void novelty_update(LoveAIState *s, const char *user_text) {
    if (!user_text) return;
    // 用户连续回短冷 → budget 降
    if (strlen(user_text) <= 3) s->novelty_budget -= 10;
    else if (strlen(user_text) > 20) s->novelty_budget += 5;
    if (s->novelty_budget < 0) s->novelty_budget = 0;
    if (s->novelty_budget > 100) s->novelty_budget = 100;
}

int novelty_allows_topic(const LoveAIState *s, int topic_id) {
    // 3 轮内不重复同话题
    if (s->last_knowledge_topic == topic_id && s->repeat_topic_turns < 3) return 0;
    return 1;
}

// --- 规则 13：互惠 ---
void reciprocity_update(LoveAIState *s, const char *user_text) {
    if (!user_text) return;
    int short_reply = strlen(user_text) <= 3;
    int cold = contains(user_text, "哦") || contains(user_text, "嗯") ||
               contains(user_text, "随便") || short_reply;
    if (cold) s->reciprocity = RECIP_COLD;
    else if (contains(user_text, "？") || strlen(user_text) > 15) s->reciprocity = RECIP_WARM;
    else s->reciprocity = RECIP_MIXED;
}

// --- 规则 14：关系模式 ---
float relationship_flirt_weight(const LoveAIState *s) {
    if (s->relationship_mode == REL_LONG_TERM) return 0.3f;  // 撩人权重 ×0.3
    return 1.0f;
}

// --- 规则 15：面子威胁 ---
int face_threat_check(const LoveAIState *s, const char *reply) {
    if (!reply) return 1;
    // 焦虑型：不能直接否定
    if (s->attachment_style == ATTACH_ANXIOUS) {
        if (contains(reply, "你错了") || contains(reply, "不对")) return 0;
    }
    // 回避型：不能强制要求
    if (s->attachment_style == ATTACH_AVOIDANT) {
        if (contains(reply, "你必须") || contains(reply, "你应该")) return 0;
    }
    // 不能满足请求时不能说"我不知道"
    if (contains(reply, "我不知道") && s->face_threat > 0) return 0;
    return 1;
}

// --- 规则 16：测试行为 ---
int test_detector_update(LoveAIState *s, const char *text) {
    if (!text) return 0;
    if (contains(text, "你是不是烦我") || contains(text, "我这种人谁会喜欢") ||
        contains(text, "你会不会离开") || contains(text, "你是不是不爱我")) {
        s->test_detected = 1;
        return 1;
    }
    return 0;
}

// --- 规则 18：情感账户 ---
void emotional_bank_update(LoveAIState *s, const char *ai_reply) {
    if (!ai_reply) return;
    int deposit = 0;
    if (contains(ai_reply, "我记得") || contains(ai_reply, "上次你说")) deposit += 3;
    if (contains(ai_reply, "哈哈") || contains(ai_reply, "逗你")) deposit += 1;
    if (contains(ai_reply, "你根本") || contains(ai_reply, "你总是")) deposit -= 5;
    s->emotional_bank = (int16_t)(s->emotional_bank + deposit);
    if (s->emotional_bank < -100) s->emotional_bank = -100;
    if (s->emotional_bank > 100) s->emotional_bank = 100;
}

// --- 规则 21：幂等去重 ---
static uint32_t hash4gram(const char *reply) {
    // 简单 djb2 整句 hash（足够去重用）
    uint32_t h = 5381;
    for (const char *p = reply; *p; p++) h = h * 33 + (unsigned char)*p;
    return h;
}

int dedup_is_duplicate(const LoveAIState *s, const char *reply) {
    if (!reply || !*reply) return 0;
    uint32_t h = hash4gram(reply);
    for (int i = 0; i < s->recent_hash_n && i < 3; i++) {
        if (s->recent_hash[i] == h) return 1;
    }
    return 0;
}
