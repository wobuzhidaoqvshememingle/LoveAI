// peak_end.c - 峰终定律
#include "peak_end.h"
#include <string.h>
#include <stdio.h>
static int contains(const char *h, const char *n) { return h && n && strstr(h, n); }
PeakEnd peak_end_suggestion(const char *history) {
    PeakEnd r; memset(&r, 0, sizeof(r));
    if (!history) return r;
    // 找峰值：吵架/感动
    if (contains(history, "吵") || contains(history, "生气") || contains(history, "分手")) {
        snprintf(r.peak, sizeof(r.peak), "吵架/情绪最高点");
        snprintf(r.ending, sizeof(r.ending), "修复收尾：'刚才是我急了，别往心里去。明天请你吃饭赔罪'");
    } else if (contains(history, "约会") || contains(history, "见面")) {
        snprintf(r.peak, sizeof(r.peak), "约会进行中");
        snprintf(r.ending, sizeof(r.ending), "正向收尾：'今天很开心，下周带你去那家店'");
    } else {
        snprintf(r.peak, sizeof(r.peak), "日常对话");
        snprintf(r.ending, sizeof(r.ending), "正向收尾：'早点休息，明天见'");
    }
    return r;
}
