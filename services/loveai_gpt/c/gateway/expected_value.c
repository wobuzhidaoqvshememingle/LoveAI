/* gateway/expected_value.c — 贪婪算法：每次选当前期望值最高的候选
 * reply_pipeline 3 候选打分，贪婪模式=只看当前 EV 最高
 */
#include <stdio.h>
#include <string.h>

typedef struct {
    char text[128];
    float p_win;      /* 她积极回应概率 */
    float reward;    /* 成了收益 */
    float p_lose;    /* 她反感概率 */
    float cost;      /* 失败成本 */
} Candidate;

static Candidate cands[8];
static int n = 0;

void greedy_reset(void) { n = 0; }
int greedy_add(const char *t, float pw, float r, float pl, float c) {
    if (n >= 8) return -1;
    strncpy(cands[n].text, t, 127);
    cands[n].p_win = pw; cands[n].reward = r;
    cands[n].p_lose = pl; cands[n].cost = c;
    return n++;
}

static float ev(const Candidate *c) {
    return c->p_win * c->reward - c->p_lose * c->cost;
}

/* 贪婪：返回 EV 最高的候选下标 */
int greedy_pick(void) {
    int best = 0;
    float best_ev = -1e9;
    for (int i = 0; i < n; i++) {
        float v = ev(&cands[i]);
        if (v > best_ev) { best_ev = v; best = i; }
    }
    return best;
}

/* 长期模式：当前 EV 稍低但长期收益高的也考虑（加分） */
int long_term_pick(float long_bonus) {
    int best = 0;
    float best_score = -1e9;
    for (int i = 0; i < n; i++) {
        float v = ev(&cands[i]) + long_bonus * (i == n - 1 ? 0.5f : 0.0f);
        if (v > best_score) { best_score = v; best = i; }
    }
    return best;
}

void greedy_show(void) {
    for (int i = 0; i < n; i++)
        printf("  候选%d EV=%.2f: %s\n", i, ev(&cands[i]), cands[i].text);
}

const char *greedy_get_text(int idx) {
    if (idx < 0 || idx >= n) return "";
    return cands[idx].text;
}

#ifdef GREEDY_TEST

#endif
