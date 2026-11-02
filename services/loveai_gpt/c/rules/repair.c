// repair.c - 台阶检测
#include "repair.h"
#include <string.h>

static int contains(const char *hay, const char *needle) {
    return strstr(hay, needle) != NULL;
}

int repair_detect(LoveAIState *s, const char *text) {
    if (!text) return 0;
    // 只有在吵架状态才检测台阶
    if (s->escalate_cnt < 1 && !s->cooling_down) return 0;

    // 台阶信号：日常化、不带攻击性、长度短
    int is_daily = contains(text, "吃了吗") || contains(text, "吃饭") ||
                   contains(text, "在干嘛") || contains(text, "回来了") ||
                   contains(text, "今天天气");
    int is_aggressive = contains(text, "？？") || contains(text, "你总是") ||
                        contains(text, "你根本");
    if (is_daily && !is_aggressive) {
        s->repair_detected = 1;
        s->emotional_bank += 5;  // 台阶接住，存款 +5
        s->escalate_cnt = 0;
        s->cooling_down = 0;
        return 1;
    }
    return 0;
}
