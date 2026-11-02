// interrupt_detect.c
#include "interrupt_detect.h"
#include <string.h>
#include <stdio.h>
static int contains(const char *h, const char *n) { return h && n && strstr(h, n); }
InterruptResult interrupt_detect(const char *text) {
    InterruptResult r; memset(&r, 0, sizeof(r));
    if (!text) { r.is_break = 0; strcpy(r.action, "continue"); return r; }
    // 打断
    if (contains(text, "等等") || contains(text, "停一下") || contains(text, "我插一句") ||
        contains(text, "不是") || contains(text, "我觉得") || contains(text, "我想说") ||
        contains(text, "打断一下")) {
        r.is_break = 1;
        strcpy(r.action, "stop_and_listen");
        return r;
    }
    // 附和（默认）
    r.is_break = 0;
    strcpy(r.action, "continue");
    return r;
}
