/* risk/risk_stop.c — 量化交易风控+止损线
 * 借鉴量化交易：连续亏损 N 笔就停手，回撤到线就强制平仓
 * LoveAI 版：连续被冷 N 次就停追，关系分掉到线就转冷处理
 */
#include <stdio.h>

#define MAX_LOSS_STREAK 3   /* 连续被冷3次就停 */
#define MIN_RELATION_SCORE 0.2f  /* 关系分掉到20%以下转冷 */

static int loss_streak = 0;
static float relation_score = 0.5f;  /* 0-1 */
static float peak_score = 0.5f;
static int halted = 0;

void risk_update_outcome(int was_positive) {
    if (was_positive) {
        loss_streak = 0;
        if (relation_score > peak_score) peak_score = relation_score;
    } else {
        loss_streak++;
    }
}

void risk_set_relation_score(float s) {
    relation_score = s;
    if (s > peak_score) peak_score = s;
}

/* 回撤：从峰值掉超过 30% 就触发 */
static int drawdown_triggered(void) {
    return (peak_score - relation_score) > 0.3f;
}

/* 返回：0=继续，1=停手，2=强制冷处理 */
int risk_check(void) {
    if (halted) return 2;
    if (loss_streak >= MAX_LOSS_STREAK) {
        halted = 1;
        return 1;
    }
    if (drawdown_triggered() || relation_score < MIN_RELATION_SCORE) {
        halted = 1;
        return 2;
    }
    return 0;
}

void risk_reset(void) {
    loss_streak = 0;
    halted = 0;
    peak_score = relation_score;
}

void risk_report(void) {
    printf("[risk] streak=%d score=%.2f peak=%.2f halted=%d\n",
           loss_streak, relation_score, peak_score, halted);
}

#ifdef RISK_TEST

#endif
