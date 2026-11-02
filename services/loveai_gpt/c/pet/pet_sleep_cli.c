/* pet_sleep_cli.c - 睡眠状态机 CLI（深化A 联测真实 C 调用点）
 * 编译：gcc -O2 -std=gnu11 -Wall -I pet -o pet_sleep_cli.exe pet_sleep_cli.c pet_sleep.c
 * 用法：pet_sleep_cli.exe <now_minutes>   → 输出 tick 后的阶段/能量/疲劳/做梦
 *       now_minutes 为一天内分钟 0..1439（如 700=11:40, 1410=23:30, 30=00:30）
 */
#include "pet_sleep.h"
#include <stdio.h>
#include <stdlib.h>

static const char *phase_name(int p) {
    switch (p) {
    case PHASE_AWAKE:       return "清醒";
    case PHASE_MIDDAY_TIRED:return "午间低谷";
    case PHASE_NIGHT_TIRED: return "夜间困倦";
    case PHASE_SLEEP:       return "已入睡";
    default:                return "?";
    }
}

int main(int argc, char **argv) {
    if (argc < 2) {
        fprintf(stderr, "usage: pet_sleep_cli.exe <now_minutes 0..1439>\n");
        return 2;
    }
    int64_t mins = atoll(argv[1]);
    PetSleepState s;
    pet_sleep_init(&s);
    int woke = pet_sleep_tick(&s, mins);
    printf("minutes: %lld (%02d:%02d)\n", (long long)mins, (int)(mins / 60), (int)(mins % 60));
    printf("phase:   %s\n", phase_name(s.phase));
    printf("energy:  %.0f\n", s.energy);
    printf("fatigue: %.0f\n", s.fatigue);
    printf("dreaming:%d\n", s.dreaming);
    printf("just_woke:%d\n", woke);
    return 0;
}
