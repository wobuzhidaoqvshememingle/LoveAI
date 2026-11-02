// implicit_route.c - 隐式路线预判
#include "implicit_route.h"
#include <string.h>
#include <stdio.h>

static int contains(const char *h, const char *n) { return h && n && strstr(h, n); }

RouteDecision implicit_route_decide(const char *msg) {
    RouteDecision r;
    memset(&r, 0, sizeof(r));
    snprintf(r.line, sizeof(r.line), "guide");
    r.confidence = 0.5;
    snprintf(r.reason, sizeof(r.reason), "默认引导线");
    if (!msg) return r;

    // ex 线：分手/复合/断联语境
    if (contains(msg, "分手") || contains(msg, "复合") || contains(msg, "断联") ||
        contains(msg, "前任") || contains(msg, "我们分手吧")) {
        snprintf(r.line, sizeof(r.line), "ex");
        r.confidence = 0.9;
        snprintf(r.reason, sizeof(r.reason), "检测到分手/复合语境");
        return r;
    }
    // 反制线：套路/养鱼/忽冷忽热/辱骂
    if (contains(msg, "忽冷忽热") || contains(msg, "养鱼") || contains(msg, "你可真行") ||
        contains(msg, "你可真厉害") || contains(msg, "pua") || contains(msg, "PUA") ||
        contains(msg, "废物") || contains(msg, "滚")) {
        snprintf(r.line, sizeof(r.line), "counter");
        r.confidence = 0.85;
        snprintf(r.reason, sizeof(r.reason), "检测到反制线特征");
        return r;
    }
    return r;
}
