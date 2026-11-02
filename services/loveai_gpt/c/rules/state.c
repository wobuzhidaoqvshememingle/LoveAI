// state.c - LoveAI 跨学科规则全局状态实现
#include "state.h"
#include <string.h>
#include <stdio.h>

void state_init(LoveAIState *s) {
    memset(s, 0, sizeof(*s));
    s->oxytocin_level = 10;       // 新用户起点
    s->cwnd = 2;                  // TCP 慢启动：新用户第一句只回短句
    s->novelty_budget = 60;
    s->emotional_bank = 0;
    s->relationship_mode = REL_LONG_TERM;
    s->session_count = 1;
    s->current_intent = INTENT_UNKNOWN;
    s->attachment_style = ATTACH_UNKNOWN;
    s->emotion_label = EMO_NEUTRAL;
    s->emotion_stage = ESTAGE_CALM;
    s->reciprocity = RECIP_WARM;
}

void state_reset(LoveAIState *s) {
    uint8_t sess = s->session_count + 1;
    state_init(s);
    s->session_count = sess;
}

void state_on_user_message(LoveAIState *s, const char *text, uint32_t now_ts) {
    s->turn_count++;
    s->last_user_ts = now_ts;
    s->repair_detected = 0;
    s->test_detected = 0;
    s->closing_sent = 0;
    s->agg_score = 0;
    if (text) {
        strncpy(s->last_user_text, text, sizeof(s->last_user_text) - 1);
        s->last_user_text[sizeof(s->last_user_text) - 1] = 0;
    }
    // 沉默轮数清零（用户说话了）
    s->user_silent_turns = 0;
}

void state_on_ai_reply(LoveAIState *s, const char *reply, uint32_t now_ts) {
    (void)now_ts;
    // cwnd 慢启动：每轮成功回复 cwnd+1（上限 10）
    if (s->cwnd < 10) s->cwnd++;
    // 记录回复 hash（简单 djb2）
    if (reply) {
        uint32_t h = 5381;
        for (const char *p = reply; *p; p++) h = h * 33 + (unsigned char)*p;
        // 环形写入
        s->recent_hash[s->recent_hash_n % 3] = h;
        s->recent_hash_n++;
    }
    // 冷却中不解释：cooling_down 由 escalate 模块控制，这里不重置
}
