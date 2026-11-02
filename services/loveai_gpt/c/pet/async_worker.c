// async_worker.c - 简化：同步队列模拟异步
#include "async_worker.h"
#include <string.h>
#include <stdio.h>
static char g_result[256];
static int g_has = 0;
void async_submit(const char *task_type, const char *msg) {
    // 模拟后台跑 chat_analysis/counter/ex
    snprintf(g_result, sizeof(g_result), "对了，刚分析了下她的消息（%s）：%s", task_type, msg);
    g_has = 1;
}
const char *async_poll_result(void) {
    if (g_has) { g_has = 0; return g_result; }
    return NULL;
}
