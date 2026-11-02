// reply_pipeline_test.c - 回复决策管线 3 场景测试
#include <stdio.h>
#include <string.h>
#include "reply_pipeline.h"

int main(void) {
    const char *cases[] = {
        "在吗",
        "你是不是烦我了",
        "我去你妈的",
    };
    const char *names[] = {"试探", "索取确认", "辱骂"};
    for (int i = 0; i < 3; i++) {
        ReplyDecision d = reply_decide(cases[i]);
        printf("[%d] %s: %s\n", i+1, names[i], cases[i]);
        printf("    意图=%d 危险度=%d\n", d.intent, d.danger);
        printf("    推荐: %s\n", d.rec1);
        printf("    备选1: %s\n", d.alt1);
        printf("    备选2: %s\n", d.alt2);
    }
    return 0;
}
