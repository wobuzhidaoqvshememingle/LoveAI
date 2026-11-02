// skills_gates.c - 三道闸（5分钟/1小时/命中率）
#include "skills_gates.h"
#include <string.h>
#include <time.h>

#define MAX_SKILLS 16
static struct { char name[32]; long last_use; long last_hour_bucket; int hour_count; int hits; int tries; } g[16];
static int g_n = 0;

int skills_allowed(const char *name, long now) {
    for (int i = 0; i < g_n; i++) {
        if (strcmp(g[i].name, name) == 0) {
            // 闸1: 5分钟内最多1次
            if (now - g[i].last_use < 300) return 0;
            // 闸2: 1小时最多10次
            long bucket = now / 3600;
            if (bucket != g[i].last_hour_bucket) { g[i].hour_count = 0; g[i].last_hour_bucket = bucket; }
            if (g[i].hour_count >= 10) return 0;
            // 闸3: 命中率<30% 停用24小时
            if (g[i].tries >= 5 && g[i].hits * 100 / g[i].tries < 30 &&
                now - g[i].last_use < 86400) return 0;
            return 1;
        }
    }
    return 1;
}

void skills_record_hit(const char *name, int hit, long now) {
    for (int i = 0; i < g_n; i++) {
        if (strcmp(g[i].name, name) == 0) {
            g[i].last_use = now;
            g[i].hour_count++;
            g[i].tries++;
            if (hit) g[i].hits++;
            return;
        }
    }
    if (g_n < MAX_SKILLS) {
        strncpy(g[g_n].name, name, 31);
        g[g_n].last_use = now; g[g_n].hour_count = 1;
        g[g_n].tries = 1; g[g_n].hits = hit ? 1 : 0;
        g[g_n].last_hour_bucket = now / 3600;
        g_n++;
    }
}
