// pet_wechat_bridge.c
#include "pet_wechat_bridge.h"
#include <stdio.h>
#include <string.h>

void pet_on_wechat_msg(PetPersona *p, const char *sender, const char *preview,
                      char *bubble_buf, int bufsz) {
    // activity 拉满=1, affinity+2
    p->activity = 1.0f;
    p->affinity += 2;
    if (p->affinity > 100) p->affinity = 100;
    // 气泡文案
    const char *snip = preview ? preview : "";
    // 截前15字
    char s15[16] = {0};
    int j = 0;
    for (const char *q = snip; *q && j < 15; q++) {
        // UTF-8 中文3字节一字，简化按字节截
        s15[j++] = *q;
    }
    s15[j] = 0;
    snprintf(bubble_buf, bufsz, "来了！%s：%s", sender ? sender : "未知", s15);
}
