/* pet_sleep.h - pet 睡眠状态机（落库批次一 / 项目10）
 * 午间疲劳期 14:00-16:00、夜间 23:30-07:00、睡满 1 小时做梦（写 dreams.jsonl）、刚醒缓神语气
 * 设计依据：docs/换内存前10项目深度调研_20261027.md 项目10 施工清单
 * 编译：gcc -O2 -std=gnu11 -Wall -o pet_sleep_test.exe pet_sleep_test.c pet_sleep.c
 */
#ifndef LOVEAI_PET_SLEEP_H
#define LOVEAI_PET_SLEEP_H

#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

/* 睡眠阶段 */
enum {
    PHASE_AWAKE = 0,       /* 清醒 */
    PHASE_MIDDAY_TIRED,    /* 午间低谷 14:00-16:00 */
    PHASE_NIGHT_TIRED,     /* 夜间困倦 23:30-07:00 */
    PHASE_SLEEP            /* 已入睡 */
};

typedef struct {
    float    energy;       /* 0..100 */
    float    fatigue;      /* 0..100 */
    int      phase;        /* PHASE_* */
    int64_t  sleep_start;  /* 入睡时刻（一天内分钟 0..1439） */
    int      dreaming;     /* 1=睡满1小时在做梦 */
    int64_t  wake_minutes; /* 醒后经过的分钟数（刚醒缓神判断） */
} PetSleepState;

/* 初始化（energy=100, fatigue=0, AWAKE） */
void pet_sleep_init(PetSleepState *s);

/* 状态推进：now_minutes 为一天内分钟 0..1439。
 * 夜间时段(23:30-07:00)持续积攒疲劳→入睡；睡满 60 分钟 dreaming=1；
 * 离开夜间时段即醒（energy 回满、fatigue 清零、dreaming 置 0）。
 * 返回 1=刚醒（本 tick 从睡眠切换到清醒），0=其他 */
int pet_sleep_tick(PetSleepState *s, int64_t now_minutes);

/* 刚醒缓神语气：醒后 <5 分钟返回放松语气串，否则返回 NULL */
const char* pet_wake_tone(PetSleepState *s);

/* 梦境生成：dreaming=1 时生成一条梦境文本写入 out 并追加写 c\pet\dreams.jsonl；
 * 返回 1=生成，0=未做梦。片段池随机拼 1-2 句（简单 rand）。 */
int pet_sleep_dream(PetSleepState *s, char *out, int outlen);

#ifdef __cplusplus
}
#endif

#endif /* LOVEAI_PET_SLEEP_H */
