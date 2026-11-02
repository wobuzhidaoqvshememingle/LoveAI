// cloud_web.c - L3 云端兜底（spawn python/cloud_gateway.py）
#include "cloud_web.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <windows.h>

CloudRateLimit g_cloud_limit = {0, 0, 0, 0};

int cloud_allowed(void) {
    long now = (long)time(NULL);
    // 429 冷却
    if (g_cloud_limit.cooldown_until > now) return 0;
    // 每分钟 ≤1 次
    if (g_cloud_limit.last_call_ts > 0 && now - g_cloud_limit.last_call_ts < 60) return 0;
    // 每天 ≤30 次
    if (g_cloud_limit.calls_today >= 30) return 0;
    return 1;
}

char *cloud_generate(const char *prompt) {
    if (!cloud_allowed()) {
        fprintf(stderr, "[L3] rate limited\n");
        return NULL;
    }

    // 找 python 脚本路径：环境变量 LOVEAI_PY_DIR 或相对路径
    const char *py_dir = getenv("LOVEAI_PY_DIR");
    char script[1024];
    if (py_dir) snprintf(script, sizeof(script), "%s/cloud_gateway.py", py_dir);
    else snprintf(script, sizeof(script), "python/cloud_gateway.py");

    // 检查脚本是否存在
    FILE *f = fopen(script, "rb");
    if (!f) {
        fprintf(stderr, "[L3] script not found: %s\n", script);
        return NULL;
    }
    fclose(f);

    // 转义 prompt 里的双引号
    char safe_prompt[1024];
    int j = 0;
    for (const char *p = prompt; *p && j < (int)sizeof(safe_prompt) - 4; p++) {
        if (*p == '"') safe_prompt[j++] = '\\';
        safe_prompt[j++] = *p;
    }
    safe_prompt[j] = 0;

    char cmd[2048];
    snprintf(cmd, sizeof(cmd),
        "python \"%s\" --prompt \"%s\" 2>nul", script, safe_prompt);

    FILE *pipe = _popen(cmd, "rb");
    if (!pipe) return NULL;
    char *buf = malloc(32768);
    size_t n = fread(buf, 1, 32767, pipe);
    buf[n] = 0;
    _pclose(pipe);

    g_cloud_limit.last_call_ts = (long)time(NULL);
    g_cloud_limit.calls_today++;
    g_cloud_limit.calls_last_minute++;

    if (n == 0) { free(buf); return NULL; }
    return buf;
}
