// closing.c - 结尾器 + 首次会话 3 轮保护
#include "closing.h"
#include <string.h>
#include <stdio.h>

static int contains(const char *hay, const char *needle) {
    return strstr(hay, needle) != NULL;
}

int closing_detect(LoveAIState *s, const char *text, char *buf, int bufsz) {
    if (!text) return 0;
    if (contains(text, "睡了") || contains(text, "晚安") ||
        contains(text, "要走了") || contains(text, "先下了")) {
        snprintf(buf, bufsz, "好，我等你回来");
        s->closing_sent = 1;
        return 1;
    }
    return 0;
}

int closing_allow_flirt_early(const LoveAIState *s) {
    // 首次会话前 3 轮禁止
    if (s->session_count <= 1 && s->turn_count <= 3) return 0;
    return 1;
}
