// gottman.c - Gottman 四骑士硬约束
#include "gottman.h"
#include <string.h>

static int contains(const char *hay, const char *needle) {
    return strstr(hay, needle) != NULL;
}

int gottman_check_reply(const LoveAIState *s, const char *reply) {
    (void)s;
    if (!reply) return 1;
    // 批评：全称
    if (contains(reply, "你总是") || contains(reply, "你从来") ||
        contains(reply, "你每次") || contains(reply, "你就不能")) return 0;
    // 辩护
    if (contains(reply, "不是我的错") || contains(reply, "我刚才在") ||
        contains(reply, "我又没")) return 0;
    // 冷战（完全沉默不算回复，但这里检查"随便你"类）
    if (contains(reply, "随便你") || contains(reply, "你爱怎样怎样")) return 0;
    return 1;
}

int gottman_needs_probe(LoveAIState *s) {
    s->user_silent_turns++;
    if (s->user_silent_turns >= 2) return 1;
    return 0;
}
