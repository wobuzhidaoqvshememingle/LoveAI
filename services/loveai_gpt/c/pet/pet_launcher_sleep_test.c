// pet_launcher_sleep_test.c - pet_launcher_poll_sleep 挂接自测（第二批落库/任务7）
// 验证：① poll_sleep 周期入口可调用不崩溃；② 睡眠状态机按固定时刻序列推进
// （午间疲劳/夜间入睡/睡满做梦/醒来缓神）；③ 启动器原函数仍可用。
// 编译：gcc -O2 -std=gnu11 -Wall -o pet_launcher_sleep_test.exe pet_launcher_sleep_test.c pet_launcher.c pet_sleep.c -lshell32
#include <stdio.h>
#include <stdint.h>
#include "pet_sleep.h"

/* pet_launcher.c 无独立头文件（现有工程范式），此处 extern 声明接口 */
extern int pet_launcher_run(const char *cmd);
extern int pet_launcher_poll_sleep(void);

static int g_pass = 0, g_fail = 0;
#define CHK(cond, name) do { \
    if (cond) { g_pass++; printf("  PASS: %s\n", name); } \
    else { g_fail++; printf("  FAIL: %s\n", name); } \
} while (0)

/* 用固定时刻序列驱动状态机（复制 pet_sleep_test 核心断言，验证挂接后逻辑不回退） */
static void drive_sequence(void) {
    PetSleepState s;
    pet_sleep_init(&s);
    CHK(s.phase == PHASE_AWAKE && s.energy > 99.0f, "初始化：清醒且满能量");

    /* 午间 15:00 → 午间疲劳 */
    int woke = pet_sleep_tick(&s, 15 * 60);
    CHK(s.phase == PHASE_MIDDAY_TIRED, "午间15:00进入午间疲劳期");
    CHK(woke == 0, "午间疲劳不是'刚醒'");

    /* 夜里 23:40 → 夜间疲劳→入睡 */
    s.energy = 100.0f; s.fatigue = 0.0f; s.phase = PHASE_AWAKE;
    woke = pet_sleep_tick(&s, 23 * 60 + 40);
    CHK(s.phase == PHASE_NIGHT_TIRED || s.phase == PHASE_SLEEP, "23:40进入夜间困倦");
    CHK(s.fatigue > 0.0f, "夜间疲劳累积");

    /* 入睡（fatigue>=60 由 tick 内部置 SLEEP 与 sleep_start）后满 60 分钟 → dreaming */
    s.fatigue = 60.0f; s.phase = PHASE_SLEEP; s.sleep_start = 23 * 60 + 50;
    woke = pet_sleep_tick(&s, 0 * 60 + 50);   /* 00:50 = 入睡后60分钟 */
    CHK(s.dreaming == 1, "睡满1小时进入做梦");
    char buf[256];
    int d = pet_sleep_dream(&s, buf, sizeof(buf));
    CHK(d == 1 && buf[0] != 0, "梦境生成非空");

    /* 07:30 离开夜间时段 → 醒 + 缓神 */
    woke = pet_sleep_tick(&s, 7 * 60 + 30);
    CHK(woke == 1, "离开夜间时段返回'刚醒'");
    CHK(s.phase == PHASE_AWAKE && s.energy > 99.0f, "醒后能量回满");
    const char *tone = pet_wake_tone(&s);
    CHK(tone != NULL, "刚醒缓神语气存在");
}

int main(void) {
    printf("=== pet_launcher_sleep_test ===\n");
    /* 真实时钟调用 poll_sleep 一次：验证周期入口可调用、不崩溃（返回值 0/1/2/3 均合法） */
    int f = pet_launcher_poll_sleep();
    CHK(f >= 0 && f <= 3, "pet_launcher_poll_sleep 周期入口可调用");
    /* 启动器原函数仍可用（指向不存在程序应失败，验证函数未被破坏） */
    CHK(pet_launcher_run("C:\\definitely_not_exist_xyz.exe") == 0, "pet_launcher_run 仍正常返回失败码");
    /* 状态机序列 */
    drive_sequence();
    printf("=== 结果: %d PASS, %d FAIL ===\n", g_pass, g_fail);
    return g_fail ? 1 : 0;
}
