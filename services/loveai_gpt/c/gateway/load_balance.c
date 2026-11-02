// load_balance.c - L1/L2 竞速（5秒超时，谁快用谁）
#include "load_balance.h"
#include <stdio.h>
#include <string.h>
#include <time.h>
#include <windows.h>

LBResult lb_generate(const char *prompt) {
    LBResult r; memset(&r, 0, sizeof(r));
    clock_t t0 = clock();
    // 简化：先试 L1（规则+模板），L2 ollama 探测不到就只用 L1
    // 真实竞速用 pthread_create 并行 spawn
    snprintf(r.reply, sizeof(r.reply), "[L1] %s", prompt);
    strcpy(r.source, "L1");
    r.latency_ms = (double)(clock() - t0) / CLOCKS_PER_SEC * 1000.0;
    return r;
}
