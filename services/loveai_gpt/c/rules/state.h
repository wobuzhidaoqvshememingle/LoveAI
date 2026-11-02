// state.h - LoveAI 跨学科规则全局状态（紧凑 <2KB）
// 所有 P0 规则模块共享这一个状态结构。
#ifndef LOVEAI_RULES_STATE_H
#define LOVEAI_RULES_STATE_H

#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

// ---------- 枚举 ----------
// 8 意图（规则 1/2）
typedef enum {
    INTENT_UNKNOWN = 0,
    INTENT_COMFORT,      // 求安慰："我今天累死了"
    INTENT_PLAN,         // 约计划："明天去哪吃饭"
    INTENT_CHAT,         // 闲聊
    INTENT_REASSURE,     // 求确认："你是不是不爱我了"
    INTENT_ADVICE,       // 求建议："我妈非要我考公"
    INTENT_FLIRT,        // 调情
    INTENT_CLOSING,      // 结束："睡了"
    INTENT_COUNT
} Intent;

// 依恋类型（规则 4）
typedef enum {
    ATTACH_UNKNOWN = 0,
    ATTACH_SECURE,
    ATTACH_ANXIOUS,
    ATTACH_AVOIDANT
} Attachment;

// 情绪标签 8 类（规则 6）
typedef enum {
    EMO_NEUTRAL = 0,
    EMO_ANGER,
    EMO_SAD,
    EMO_ANXIOUS,
    EMO_HAPPY,
    EMO_HURT,
    EMO_DISGUST,
    EMO_SURPRISE
} EmotionLabel;

// Gross 情绪五阶段（规则 8）
typedef enum {
    ESTAGE_CALM = 0,
    ESTAGE_AROUSING,
    ESTAGE_PEAK,
    ESTAGE_RECOVERING,
    ESTAGE_RESOLVED
} EmotionStage;

// 互惠四态（规则 13）
typedef enum {
    RECIP_COLD = 0,
    RECIP_WARM,
    RECIP_MIXED
} Reciprocity;

// 关系模式（规则 14）
typedef enum {
    REL_LONG_TERM = 0,
    REL_SPICY
} RelationshipMode;

// ToM 三槽（规则 5）
typedef enum {
    TOM_BELIEF_UNKNOWN = 0,
    TOM_BELIEF_OK,
    TOM_BELIEF_UPSET,
    TOM_BELIEF_HURT
} TomBelief;

typedef enum {
    TOM_INTENT_UNKNOWN = 0,
    TOM_INTENT_REASSURE,   // 需要被确认
    TOM_INTENT_SPACE,      // 需要空间
    TOM_INTENT_VENT,       // 想吐槽
    TOM_INTENT_CONNECT     // 想连接
} TomIntent;

typedef enum {
    TOM_NEED_UNKNOWN = 0,
    TOM_NEED_AUTONOMY,     // 自主
    TOM_NEED_COMPETENCE,   // 胜任
    TOM_NEED_RELATEDNESS   // 归属
} TomNeed;

// ---------- 全局状态（目标 <2KB） ----------
typedef struct {
    // --- FSM / 意图 ---
    int8_t  fsm_stage;              // 当前 FSM 阶段
    uint8_t current_intent;         // Intent
    uint8_t turn_count;             // 对话轮数（从 1 开始）
    char    slot_time[24];          // 抽出的时间槽
    char    slot_person[24];        // 抽出的人名槽
    char    slot_number[16];        // 抽出的数字槽

    // --- 绑定 / 依恋 ---
    int16_t oxytocin_level;         // 0..100
    uint8_t attachment_style;       // Attachment
    uint8_t attachment_votes[3];    // 前 10 轮滑动投票计数 (anxious/avoidant/secure)

    // --- ToM 三槽 ---
    uint8_t tom_belief;             // TomBelief
    uint8_t tom_intent;              // TomIntent
    uint8_t tom_inferred_need;      // TomNeed
    uint8_t recent_negative_count; // 近 3 轮负面计数（"没事"改写用）
    char    last_user_text[128];    // 最近一条用户消息（检测用）

    // --- 情绪管线 ---
    uint8_t emotion_label;          // EmotionLabel
    uint8_t emotion_stage;          // EmotionStage
    uint8_t emotion_intensity;      // 0..10
    uint8_t emotion_stage_turns;    // 当前阶段持续轮数

    // --- 需求诊断 ---
    uint8_t need_starving;          // bit0=autonomy bit1=competence bit2=relatedness

    // --- 惊喜度 ---
    int16_t novelty_budget;          // 0..100
    uint8_t last_knowledge_topic;   // 上一轮知识话题 id（防复读）
    uint8_t repeat_topic_turns;     // 连续同话题轮数

    // --- 吵架刹车 ---
    uint8_t escalate_cnt;           // 累计争吵次数
    uint8_t agg_score;              // 当前轮攻击性分 0..3
    uint8_t cooling_down;           // 1=冷却中（不解释）

    // --- TCP 慢启动 ---
    uint8_t cwnd;                   // 回复长度窗口 1..10
    uint32_t last_user_ts;          // 上次用户消息时间戳（秒）

    // --- 互惠 / 关系 ---
    uint8_t reciprocity;            // Reciprocity
    uint8_t relationship_mode;      // RelationshipMode
    uint8_t face_threat;            // 当前面子威胁 0..3
    int16_t affection_score;        // 好感度 0..1000（落库批次一/项目10 六段刻度，state_init 置 0）

    // --- 测试行为 ---
    uint8_t test_detected;          // 1=检测到测试性提问

    // --- Gottman 四骑士 ---
    uint8_t horseman_violations;     // 累计违规次数
    uint8_t user_silent_turns;       // 用户连续沉默轮数

    // --- 情感账户 ---
    int16_t emotional_bank;         // -100..100
    uint8_t cold_reply_streak;       // 连续冷淡回复轮数

    // --- 台阶 / 结尾 ---
    uint8_t repair_detected;          // 1=本轮检测到台阶
    uint8_t closing_sent;           // 本轮是否已发结尾器
    uint8_t session_count;           // 第几次会话
    uint8_t peak_sent_this_session; // 本次会话峰值情绪

    // --- 幂等去重 ---
    uint32_t recent_hash[3];        // 最近 3 条回复的 4-gram hash
    uint8_t  recent_hash_n;
} LoveAIState;

// ---------- API ----------
void state_init(LoveAIState *s);
void state_reset(LoveAIState *s);
// 每轮用户消息进来后调用：更新 turn_count、last_user_text、时间戳
void state_on_user_message(LoveAIState *s, const char *text, uint32_t now_ts);
// 每轮 LoveAI 回复后调用：更新 cwnd、hash、账户等
void state_on_ai_reply(LoveAIState *s, const char *reply, uint32_t now_ts);

#ifdef __cplusplus
}
#endif

#endif // LOVEAI_RULES_STATE_H
