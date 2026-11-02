// implicit_route_test.c
#include <stdio.h>
#include "rules/implicit_route.h"

int main(void) {
    const char *cases[] = {
        "今天吃了吗",
        "你可真行啊",
        "我们分手吧",
    };
    for (int i = 0; i < 3; i++) {
        RouteDecision r = implicit_route_decide(cases[i]);
        printf("[%d] %s\n", i+1, cases[i]);
        printf("    路线=%s 置信度=%.2f 原因=%s\n", r.line, r.confidence, r.reason);
    }
    return 0;
}
