/* reply/ev_rank.c — 期望值排序：3个候选回复按 EV 排序
 * EV = P(好结果) * 收益 - P(坏结果) * 成本
 */
#include <stdio.h>
#include <string.h>

typedef struct {
    char text[128];
    float p_success;  /* 她积极回应概率 */
    float reward;     /* 成了收益 */
    float p_fail;     /* 她反感概率 */
    float cost;       /* 失败成本（关系扣分） */
} Candidate;

static Candidate pool[8];
static int n = 0;

void ev_reset(void) { n = 0; }
int ev_add(const char *text, float ps, float r, float pf, float c) {
    if (n >= 8) return -1;
    strncpy(pool[n].text, text, 127);
    pool[n].p_success = ps;
    pool[n].reward = r;
    pool[n].p_fail = pf;
    pool[n].cost = c;
    n++;
    return n - 1;
}

static float ev(int i) {
    return pool[i].p_success * pool[i].reward - pool[i].p_fail * pool[i].cost;
}

/* 返回 EV 最高的下标 */
int ev_best(void) {
    int best = 0;
    float best_ev = -1e9;
    for (int i = 0; i < n; i++) {
        float v = ev(i);
        if (v > best_ev) { best_ev = v; best = i; }
    }
    return best;
}

void ev_print_ranking(void) {
    printf("EV 排序:\n");
    for (int i = 0; i < n; i++)
        printf("  %.2f  %s\n", ev(i), pool[i].text);
}

#ifdef EV_TEST

#endif
