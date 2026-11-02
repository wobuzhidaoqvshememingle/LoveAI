// oxytocin.c - 绑定进度 + 模板池门控
#include "oxytocin.h"
#include <string.h>

static int contains(const char *hay, const char *needle) {
    return strstr(hay, needle) != NULL;
}

void oxytocin_update(LoveAIState *s, const char *user_text, const char *ai_reply) {
    int delta = 0;
    // 用户积极信号
    if (user_text) {
        if (contains(user_text, "想你") || contains(user_text, "爱你") ||
            contains(user_text, "开心") || contains(user_text, "哈哈")) delta += 3;
        if (contains(user_text, "我今天") || contains(user_text, "我小时候") ||
            contains(user_text, "其实我")) delta += 2;  // 自我暴露
        if (contains(user_text, "？？") || contains(user_text, "随便") ||
            contains(user_text, "你根本不懂")) delta -= 4;
        if (strlen(user_text) <= 3) delta -= 1;  // 冷淡
    }
    // LoveAI 回复质量
    if (ai_reply) {
        if (contains(ai_reply, "我记得") || contains(ai_reply, "上次你说")) delta += 2;
    }
    s->oxytocin_level = (int16_t)(s->oxytocin_level + delta);
    if (s->oxytocin_level < 0) s->oxytocin_level = 0;
    if (s->oxytocin_level > 100) s->oxytocin_level = 100;
}

int oxytocin_allow_flirt(const LoveAIState *s) {
    return s->oxytocin_level >= 20 ? 1 : 0;
}

int oxytocin_allow_nickname(const LoveAIState *s) {
    return s->oxytocin_level >= 60 ? 1 : 0;
}
