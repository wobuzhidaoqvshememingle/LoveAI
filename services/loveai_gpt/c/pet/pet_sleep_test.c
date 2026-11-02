/* pet_sleep_test.c - pet 睡眠状态机自测（落库批次一 / 项目10）
 * 编译：gcc -O2 -std=gnu11 -Wall -o pet_sleep_test.exe pet_sleep_test.c pet_sleep.c
 * 运行：pet_sleep_test.exe（在 c\pet\ 目录下运行，dreams.jsonl 落此处；全部 PASS 退出码 0）
 */
#include "pet_sleep.h"
#include <stdio.h>
#include <string.h>

static int pass = 0, fail = 0;
#define CHECK(cond, name) do { \
    if (cond) { pass++; printf("  PASS: %s\n", name); } \
    else { fail++; printf("  FAIL: %s\n", name); } \
} while (0)

int main(void) {
    printf("=== pet 睡眠状态机 pet_sleep_test ===\n\n");
    PetSleepState s;

    /* ---- 1) 初始与白天清醒 ---- */
    printf("[1] 初始/清醒\n");
    pet_sleep_init(&s);
    CHECK(s.energy == 100.0f && s.phase == PHASE_AWAKE, "init: 满能量清醒");
    CHECK(pet_sleep_tick(&s, 13 * 60) == 0, "13:00 正常清醒");
    CHECK(s.phase == PHASE_AWAKE, "13:00 phase=AWAKE");

    /* ---- 2) 午间低谷 ---- */
    printf("\n[2] 午间低谷 14:00-16:00\n");
    pet_sleep_init(&s);
    CHECK(pet_sleep_tick(&s, 15 * 60) == 0, "15:00 tick 正常");
    CHECK(s.phase == PHASE_MIDDAY_TIRED, "15:00 phase=MIDDAY_TIRED");
    CHECK(s.fatigue > 0.0f, "午间疲劳累加");

    /* ---- 3) 夜间疲劳→入睡 ---- */
    printf("\n[3] 夜间 23:30-07:00\n");
    pet_sleep_init(&s);
    CHECK(pet_sleep_tick(&s, 23 * 60 + 45) == 0, "23:45 tick 正常");
    CHECK(s.phase == PHASE_NIGHT_TIRED, "23:45 phase=NIGHT_TIRED");
    /* 连续夜间 tick 8 次（fatigue +8/次 → 64）进入睡眠 */
    for (int i = 0; i < 8; i++) pet_sleep_tick(&s, 23 * 60 + 45 + i);
    CHECK(s.phase == PHASE_SLEEP, "夜间持续疲劳后入睡 PHASE_SLEEP");
    CHECK(s.sleep_start > 0, "记录入睡时刻");

    /* ---- 4) 睡满 1 小时做梦 ---- */
    printf("\n[4] 睡满 1 小时做梦\n");
    pet_sleep_init(&s);
    /* 快速入睡：先把 fatigue 顶到 100 */
    for (int i = 0; i < 13; i++) pet_sleep_tick(&s, 0);  /* 00:00 持续 13 tick → fatigue>100 */
    CHECK(s.phase == PHASE_SLEEP, "00:00 入睡");
    /* 00:00 入睡（sleep_start=0），睡到 01:10（70 分钟，跨天修正后 asleep=70） */
    for (int m = 1; m <= 70; m++) pet_sleep_tick(&s, (int64_t)m);
    CHECK(s.dreaming == 1, "睡满 70 分钟 dreaming=1");
    CHECK(pet_wake_tone(&s) == NULL, "睡眠中无刚醒语气");

    char dream[256];
    CHECK(pet_sleep_dream(&s, dream, sizeof(dream)) == 1, "做梦时生成梦境文本");
    CHECK(strlen(dream) > 0, "梦境文本非空");
    {
        FILE *f = fopen("dreams.jsonl", "rb");
        CHECK(f != NULL, "dreams.jsonl 已落盘");
        if (f) {
            char line[512];
            int has = 0;
            while (fgets(line, sizeof(line), f)) if (strstr(line, "\"dream\":")) has = 1;
            fclose(f);
            CHECK(has, "dreams.jsonl 含梦境条目");
        }
    }

    /* ---- 5) 刚醒缓神 ---- */
    printf("\n[5] 刚醒缓神\n");
    /* 睡到 07:30（450，已出夜间）→ 醒来 */
    CHECK(pet_sleep_tick(&s, 450) == 1, "出夜间时段即醒（返回 1）");
    CHECK(s.phase == PHASE_AWAKE && s.energy == 100.0f && s.fatigue == 0.0f,
          "醒后 energy 回满 fatigue 清零");
    CHECK(s.dreaming == 0, "醒后 dreaming 清零");
    const char *tone = pet_wake_tone(&s);
    CHECK(tone != NULL, "刚醒 <5 分钟有缓神语气");
    if (tone) CHECK(strstr(tone, "刚醒") != NULL, "语气串含'刚醒'");
    /* 再醒着 tick 5 次 → 缓神结束 */
    for (int i = 0; i < 5; i++) pet_sleep_tick(&s, 460 + i);
    CHECK(pet_wake_tone(&s) == NULL, "醒后 5 分钟语气恢复常规");

    /* ---- 6) 未做梦不生成 ---- */
    printf("\n[6] 未做梦检查\n");
    pet_sleep_init(&s);
    CHECK(pet_sleep_dream(&s, dream, sizeof(dream)) == 0, "清醒时无梦境生成");

    printf("\n=== 结果: %d PASS, %d FAIL ===\n", pass, fail);
    return fail > 0 ? 1 : 0;
}
