// pet_trigger.h - 情境感知触发器
#ifndef LOVEAI_PET_TRIGGER_H
#define LOVEAI_PET_TRIGGER_H

#ifdef __cplusplus
extern "C" {
#endif

typedef enum {
    TRIG_NONE = 0,
    TRIG_FOLLOWUP,        // 追问是否继续分析（刚聊完感情+5分钟无输入）
    TRIG_REST_REMIND,    // 连续2小时无输入 → 休息提醒
    TRIG_QUIET_MODE,      // 用户语气负面 → 安静模式
    TRIG_NEW_MSG,        // 对方新消息提醒
    TRIG_BREAK_LONG,     // 连续聊感情超30分钟 → 刹车休息
} PetTriggerType;

typedef struct {
    long last_user_msg_ts;   // 最近用户输入时间戳
    long last_pet_speak_ts;  // 桌宠最近主动开口时间
    int  in_love_topic;       // 当前是否在聊感情话题
    long love_topic_start_ts; // 感情话题开始时间
    int  muted;               // 用户说"别吵"后锁死
} PetTrigger;

void pet_trigger_init(PetTrigger *t);

// 用户发新消息时调用：重置计时、检测语气
void pet_trigger_on_user_msg(PetTrigger *t, const char *msg, long now);

// 对方新消息事件
void pet_trigger_on_new_msg(PetTrigger *t);

// 主循环 tick：检查是否该主动开口
// 返回触发类型；TRIG_NONE=不开口
PetTriggerType pet_trigger_tick(PetTrigger *t, long now);

// 触发后桌宠开口（更新最近开口时间）
void pet_trigger_mark_spoke(PetTrigger *t, long now);

#ifdef __cplusplus
}
#endif

#endif
