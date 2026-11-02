// escalate.c - 吵架断路器
#include "escalate.h"
#include <string.h>

static int contains(const char *hay, const char *needle) {
    return strstr(hay, needle) != NULL;
}

void escalate_update(LoveAIState *s, const char *text) {
    if (!text) return;
    int agg = 0;
    if (contains(text, "？？") || contains(text, "??")) agg++;
    if (contains(text, "随便") || contains(text, "行了吧")) agg++;
    if (contains(text, "你根本不懂") || contains(text, "你从来") ||
        contains(text, "你总是") || contains(text, "滚")) agg += 2;
    if (contains(text, "算了") && s->recent_negative_count > 0) agg++;

    s->agg_score = (uint8_t)(agg > 3 ? 3 : agg);

    if (s->agg_score >= 2) {
        s->escalate_cnt++;
        // 断路器：累计 3 次高分 → 冷却
        if (s->escalate_cnt >= 3) {
            s->cooling_down = 1;
        }
    }
    // 用户语气缓和时解除冷却
    if (s->agg_score == 0 && s->cooling_down) {
        s->cooling_down = 0;
        s->escalate_cnt = 0;
    }
}

int escalate_breaker_tripped(const LoveAIState *s) {
    return s->cooling_down;
}
