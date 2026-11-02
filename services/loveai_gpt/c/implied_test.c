// implied_test.c - 弦外之音 5 场景测试
#include <stdio.h>
#include <string.h>
#include "rules/implied_meaning.h"

int main(void) {
    const char *cases[] = {
        "你可真厉害，我配不上你",
        "随便，都行",
        "我没事",
        "今天好累",
        "嗯",
    };
    for (int i = 0; i < 5; i++) {
        ImpliedReport r = implied_meaning_analyze(cases[i]);
        printf("[%d] 输入: %s\n", i+1, cases[i]);
        printf("    字面: %s\n", r.literal);
        printf("    违反: %s\n", r.violation);
        printf("    言外: %s\n", r.implied);
        printf("    情绪: %d\n", r.sentiment);
    }
    return 0;
}
