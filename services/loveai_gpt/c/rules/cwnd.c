// cwnd.c - TCP 慢启动窗口
#include "cwnd.h"
#include <string.h>

void cwnd_update(LoveAIState *s, const char *user_text, uint32_t now_ts) {
    // 消失 2h 后 cwnd 减半
    if (s->last_user_ts > 0 && now_ts > s->last_user_ts) {
        uint32_t gap = now_ts - s->last_user_ts;
        if (gap >= 7200) {  // 2 小时
            s->cwnd = (uint8_t)(s->cwnd / 2);
            if (s->cwnd < 1) s->cwnd = 1;
        }
    }
    // 用户回长 → cwnd 加（拥塞避免）
    if (user_text && strlen(user_text) > 20) {
        if (s->cwnd < 10) s->cwnd++;
    }
    // 用户回短（<3 字）→ cwnd 不变（不乘性减，避免过激）
}

int cwnd_reply_cap(const LoveAIState *s) {
    // cwnd=1 → 10 字；cwnd=10 → 100 字
    return s->cwnd * 10;
}
