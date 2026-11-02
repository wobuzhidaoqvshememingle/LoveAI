// cloud_web.h - L3 云端兜底（DeepSeek 网页版，spawn python 脚本）
#ifndef LOVEAI_CLOUD_WEB_H
#define LOVEAI_CLOUD_WEB_H

#ifdef __cplusplus
extern "C" {
#endif

// 频率限制状态
typedef struct {
    int calls_last_minute;
    int calls_today;
    long last_call_ts;
    int cooldown_until;  // 429 冷却到这个时间戳
} CloudRateLimit;

extern CloudRateLimit g_cloud_limit;

// 是否允许调用（检查频率限制）
int cloud_allowed(void);

// spawn python/cloud_gateway.py --prompt "..."，返回回复（malloc，调用者 free）
// 失败返回 NULL
char *cloud_generate(const char *prompt);

#ifdef __cplusplus
}
#endif

#endif
