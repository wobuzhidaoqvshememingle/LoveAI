// imprint.c
#include "imprint.h"
#include <string.h>
#include <stdio.h>
static int contains(const char *h, const char *n) { return h && n && strstr(h, n); }
Imprint imprint_analyze(const char *h) {
    Imprint r; memset(&r, 0, sizeof(r));
    if (!h) { strcpy(r.label,"未知"); return r; }
    int zaiguma = 0, cold = 0;
    // 简单统计：在吗/吃了吗/早点睡 = 舔狗
    if (contains(h, "在吗")) zaiguma++;
    if (contains(h, "吃了吗")) zaiguma++;
    if (contains(h, "早点睡")) zaiguma++;
    if (zaiguma >= 2) {
        strcpy(r.label, "舔狗印象");
        r.severity = 7;
        strcpy(r.advice, "早期太主动会被定型，后面改起来代价大。从现在起控节奏。");
    } else {
        strcpy(r.label, "朋友感");
        r.severity = 2;
        strcpy(r.advice, "正常互动");
    }
    return r;
}
