/* pet_sleep.c - pet 睡眠状态机实现（落库批次一 / 项目10）
 * 轻量状态机：一天内分钟刻度，与 pet_launcher.c 主循环挂接。
 */
#include "pet_sleep.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

/* 夜间时段：23:30(1410) - 07:00(420) 跨天 */
#define NIGHT_START 1410
#define NIGHT_END   420
#define MIDDAY_START 840   /* 14:00 */
#define MIDDAY_END   960   /* 16:00 */
#define DREAM_MINUTES 60   /* 睡满 1 小时做梦 */

void pet_sleep_init(PetSleepState *s) {
    if (!s) return;
    memset(s, 0, sizeof(*s));
    s->energy = 100.0f;
    s->phase = PHASE_AWAKE;
}

static int is_night(int64_t m) {
    return (m >= NIGHT_START && m < 1440) || (m >= 0 && m < NIGHT_END);
}

static int is_midday(int64_t m) {
    return m >= MIDDAY_START && m <= MIDDAY_END;
}

int pet_sleep_tick(PetSleepState *s, int64_t now_minutes) {
    if (!s) return 0;
    if (now_minutes < 0) now_minutes = 0;
    if (now_minutes >= 1440) now_minutes %= 1440;

    if (is_night(now_minutes)) {
        /* 夜间：持续积攒疲劳 */
        s->fatigue += 8.0f;
        if (s->fatigue > 100.0f) s->fatigue = 100.0f;
        s->energy -= 4.0f;
        if (s->energy < 0.0f) s->energy = 0.0f;
        if (s->fatigue >= 60.0f) {
            if (s->phase != PHASE_SLEEP) {
                s->phase = PHASE_SLEEP;
                s->sleep_start = now_minutes;
            }
            /* 睡满 1 小时做梦（跨天时长修正） */
            int64_t asleep = now_minutes - s->sleep_start;
            if (asleep < 0) asleep += 1440;
            if (asleep >= DREAM_MINUTES) s->dreaming = 1;
        } else {
            s->phase = PHASE_NIGHT_TIRED;
        }
        return 0;
    }

    /* 不在夜间时段：若之前睡着 → 醒来 */
    if (s->phase == PHASE_SLEEP) {
        s->phase = PHASE_AWAKE;
        s->dreaming = 0;
        s->energy = 100.0f;
        s->fatigue = 0.0f;
        s->sleep_start = 0;
        s->wake_minutes = 0;
        return 1; /* 刚醒 */
    }

    if (is_midday(now_minutes)) {
        /* 午间低谷 */
        s->phase = PHASE_MIDDAY_TIRED;
        s->fatigue += 3.0f;
        if (s->fatigue > 100.0f) s->fatigue = 100.0f;
        s->energy -= 1.0f;
        if (s->energy < 0.0f) s->energy = 0.0f;
        return 0;
    }

    /* 清醒期：缓慢恢复 */
    s->phase = PHASE_AWAKE;
    s->wake_minutes++;
    if (s->fatigue > 0.0f) {
        s->fatigue -= 2.0f;
        if (s->fatigue < 0.0f) s->fatigue = 0.0f;
    }
    if (s->energy < 100.0f) {
        s->energy += 1.0f;
        if (s->energy > 100.0f) s->energy = 100.0f;
    }
    return 0;
}

const char* pet_wake_tone(PetSleepState *s) {
    if (!s) return NULL;
    if (s->phase == PHASE_AWAKE && s->wake_minutes < 5) {
        return "[刚醒] 早呀，我还迷迷糊糊的……";
    }
    return NULL;
}

int pet_sleep_dream(PetSleepState *s, char *out, int outlen) {
    if (!s || !out || outlen <= 0) return 0;
    out[0] = 0;
    if (!s->dreaming) return 0;

    static const char *scenes[] = {
        "梦到和你在海边散步，风很大但很舒服",
        "梦到一只橘猫趴在我键盘上不肯走",
        "梦到我们在数星星，数到一半你笑了",
        "梦到冰箱里全是奶茶，你挑了一瓶草莓味",
        "梦到你把我的小窝晒得暖烘烘的",
        "梦到我们约好明天去吃火锅"
    };
    int n_scenes = (int)(sizeof(scenes) / sizeof(scenes[0]));
    int i = rand() % n_scenes;
    int j = rand() % n_scenes;

    char first[160];
    snprintf(first, sizeof(first), "%s", scenes[i]);
    if (j != i) {
        /* 拼接第二句（用 strcat 避免格式截断警告；缓冲已留足） */
        snprintf(out, outlen, "%s", first);
        int room = outlen - (int)strlen(out) - 1;
        if (room > 4) {
            strcat(out, "。");
            strcat(out, scenes[j]);
        }
    } else {
        snprintf(out, outlen, "%s", first);
    }

    /* 追加写 dreams.jsonl（运行目录，c\pet\ 下） */
    FILE *f = fopen("dreams.jsonl", "ab");
    if (f) {
        /* 简单转义双引号 */
        char esc[320];
        int k = 0;
        for (const char *p = out; *p && k < (int)sizeof(esc) - 3; p++) {
            if (*p == '"' || *p == '\\') { esc[k++] = '\\'; esc[k++] = *p; }
            else if (*p == '\n') { esc[k++] = '\\'; esc[k++] = 'n'; }
            else esc[k++] = *p;
        }
        esc[k] = 0;
        fprintf(f, "{\"time\":%lld,\"dream\":\"%s\"}\n", (long long)time(NULL), esc);
        fclose(f);
    }
    return 1;
}
