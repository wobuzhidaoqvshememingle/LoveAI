// cwnd.h - TCP 慢启动窗口（规则 12）
#ifndef LOVEAI_RULES_CWND_H
#define LOVEAI_RULES_CWND_H

#include "state.h"

#ifdef __cplusplus
extern "C" {
#endif

// 每轮根据用户响应速度/长度调整 cwnd
// 用户回快回长 → cwnd 加；用户消失 2h → cwnd 减半
void cwnd_update(LoveAIState *s, const char *user_text, uint32_t now_ts);

// 返回建议回复字数上限（基于 cwnd）
int cwnd_reply_cap(const LoveAIState *s);

#ifdef __cplusplus
}
#endif

#endif
