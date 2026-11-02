// active_learning.c
#include "active_learning.h"
#include <string.h>
static int contains(const char *h, const char *n) { return h && n && strstr(h, n); }
int reply_pipeline_should_ask(const char *fb) {
    if (!fb) return 0;
    int wrong = 0;
    if (contains(fb, "不对")) wrong++;
    if (contains(fb, "不是这意思")) wrong++;
    if (contains(fb, "错了")) wrong++;
    if (wrong >= 3) return 1;  // 连续3轮不对 → 澄清
    return 0;
}
