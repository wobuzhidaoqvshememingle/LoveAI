/* bayesian/markov.c — 马尔可夫关系状态转移
 * 状态：陌生/暧昧/亲密/冷淡/吵架/分手
 * 按概率转移矩阵，记录历史转移频率，预测下一步
 */
#include <stdio.h>
#include <string.h>

typedef enum {
    ST_UNKNOWN = 0,
    ST_STRANGER,
    ST_FLIRT,
    ST_CLOSE,
    ST_COLD,
    ST_FIGHT,
    ST_BROKEN,
    ST_N
} State;

/* 转移次数矩阵 trans[from][to] */
static int trans[ST_N][ST_N];
static State cur = ST_UNKNOWN;
static int history[64];
static int hist_n = 0;

static const char *names[] = {"?", "陌生", "暧昧", "亲密", "冷淡", "吵架", "分手"};

const char *markov_state_name(State s) { return names[s]; }

void markov_set(State s) {
    if (cur != ST_UNKNOWN && cur != s) {
        trans[cur][s]++;
        if (hist_n < 64) history[hist_n++] = s;
    }
    cur = s;
}

/* 预测下一个状态：按历史频率最大的方向 */
State markov_predict_next(void) {
    if (cur == ST_UNKNOWN) return ST_UNKNOWN;
    int best = 0, best_i = 0;
    for (int i = 0; i < ST_N; i++) {
        if (trans[cur][i] > best) { best = trans[cur][i]; best_i = i; }
    }
    return best ? (State)best_i : ST_UNKNOWN;
}

/* 从当前状态到分手的"距离"（最少步数） */
int markov_distance_to_breakup(void) {
    /* 简化：陌生→暧昧→亲密 是健康路径；冷淡/吵架→分手 是危险路径 */
    switch (cur) {
        case ST_CLOSE: return 5;
        case ST_FLIRT: return 4;
        case ST_STRANGER: return 3;
        case ST_COLD: return 2;
        case ST_FIGHT: return 1;
        case ST_BROKEN: return 0;
        default: return -1;
    }
}

void markov_report(void) {
    printf("当前: %s, 预测下一步: %s, 距分手步数: %d\n",
           names[cur], names[markov_predict_next()],
           markov_distance_to_breakup());
}

#ifdef MARKOV_TEST

#endif
