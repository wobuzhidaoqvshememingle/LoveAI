// pet_trigger.c - 情境感知触发器
#include "pet_trigger.h"
#include <string.h>

static int contains(const char *h, const char *n) { return h && n && strstr(h, n); }

void pet_trigger_init(PetTrigger *t) {
    t->last_user_msg_ts = 0;
    t->last_pet_speak_ts = 0;
    t->in_love_topic = 0;
    t->love_topic_start_ts = 0;
    t->muted = 0;
}

void pet_trigger_on_user_msg(PetTrigger *t, const char *msg, long now) {
    t->last_user_msg_ts = now;
    t->muted = 0;  // 用户主动说话 → 解锁
    if (contains(msg, "别吵") || contains(msg, "别烦") || contains(msg, "闭嘴")) {
        t->muted = 1;
    }
    // 检测感情话题
    if (contains(msg, "感情") || contains(msg, "喜欢") || contains(msg, "分手") ||
        contains(msg, "复合") || contains(msg, "她") || contains(msg, "他")) {
        if (!t->in_love_topic) t->love_topic_start_ts = now;
        t->in_love_topic = 1;
    }
}

void pet_trigger_on_new_msg(PetTrigger *t) {
    // 外部事件：对方新消息
    // tick 会识别
}

PetTriggerType pet_trigger_tick(PetTrigger *t, long now) {
    if (t->muted) return TRIG_NONE;  // 锁死
    // 最小开口间隔 5 分钟（300 秒）
    if (t->last_pet_speak_ts && now - t->last_pet_speak_ts < 300) return TRIG_NONE;
    if (!t->last_user_msg_ts) return TRIG_NONE;

    long idle = now - t->last_user_msg_ts;
    long love_dur = t->in_love_topic ? (now - t->love_topic_start_ts) : 0;

    // 连续聊感情超30分钟 → 刹车
    if (love_dur > 1800) return TRIG_BREAK_LONG;
    // 连续2小时无输入 → 休息提醒
    if (idle > 7200) return TRIG_REST_REMIND;
    // 刚聊完感情+5分钟无输入 → 追问
    if (t->in_love_topic && idle >= 300 && idle < 7200) return TRIG_FOLLOWUP;
    return TRIG_NONE;
}

void pet_trigger_mark_spoke(PetTrigger *t, long now) {
    t->last_pet_speak_ts = now;
}
