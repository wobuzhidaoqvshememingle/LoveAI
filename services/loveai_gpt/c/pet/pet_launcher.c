// pet_launcher.c - 快捷启动器 + 睡眠状态机周期入口（第二批落库/任务7）
#include <windows.h>
#include <shellapi.h>
#include <stdio.h>
#include <stdint.h>
#include <time.h>
#include "pet_sleep.h"

int pet_launcher_run(const char *cmd) {
    HINSTANCE h = ShellExecuteA(NULL, "open", cmd, NULL, NULL, SW_SHOWNORMAL);
    intptr_t v = (intptr_t)h;
    if (v <= 32) { fprintf(stderr, "[launcher] fail: %s (err=%lld)\n", cmd, (long long)v); return 0; }
    fprintf(stderr, "[launcher] run: %s\n", cmd);
    return 1;
}

/* pet_launcher_poll_sleep - 睡眠状态机周期入口（挂接 pet_sleep_tick）。
 *
 * 实测说明：LoveAI C 侧当前无常驻主循环（v4_main.c 为单轮批处理、async_worker.c
 * 为简化模拟），因此本函数设计为"任意周期调用方"可调用的 tick 入口：
 *   - C 侧接入示例：在未来的常驻循环/定时器里每 1 分钟调用一次；
 *   - Python 侧接入示例（按轮驱动时）：每轮对话前调用
 *       subprocess.run([four_layer_cli 同目录的 pet 入口 exe ...])（若以进程方式），
 *     或 ctypes 直接调本函数。
 * 内部持有静态 PetSleepState，按本地时间（一天内分钟）推进 pet_sleep_tick；
 * 返回位标记：bit0=刚醒（缓神语气已打印），bit1=本 tick 在做梦（梦境已写 dreams.jsonl）。
 * 任何时刻调用都安全；状态机按时刻自动进入/退出午间疲劳/夜间睡眠。 */
int pet_launcher_poll_sleep(void) {
    static PetSleepState s;
    static int inited = 0;
    if (!inited) { pet_sleep_init(&s); inited = 1; }
    time_t now = time(NULL);
    struct tm tmv;
    localtime_s(&tmv, &now);
    int64_t now_minutes = (int64_t)(tmv.tm_hour * 60 + tmv.tm_min);
    int flags = 0;
    int woke = pet_sleep_tick(&s, now_minutes);
    if (woke) {
        const char *tone = pet_wake_tone(&s);
        fprintf(stderr, "[pet-sleep] 刚醒(缓神): %s\n", tone ? tone : "(无)");
        flags |= 1;
    }
    if (s.dreaming) {
        char buf[512];
        if (pet_sleep_dream(&s, buf, sizeof(buf))) {
            fprintf(stderr, "[pet-sleep] 做梦: %s\n", buf);
            flags |= 2;
        }
    }
    return flags;
}

