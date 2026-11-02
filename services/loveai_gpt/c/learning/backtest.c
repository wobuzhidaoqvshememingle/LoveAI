/* learning/backtest.c — 在线学习回测统计
 * 记录每条策略的：发出次数/积极回应数/消极回应数/平均好感变化
 * 定期回算胜率，低于阈值的策略降权
 */
#include <stdio.h>
#include <string.h>
#include <stddef.h>

#define MAX_STRATS 64

typedef struct {
    char name[64];
    int sent;
    int positive;
    int negative;
    float delta_affection_sum;
} StratStat;

static StratStat stats[MAX_STRATS];
static int n_strats = 0;

static int find_or_add(const char *name) {
    for (int i = 0; i < n_strats; i++)
        if (strcmp(stats[i].name, name) == 0) return i;
    if (n_strats >= MAX_STRATS) return -1;
    strncpy(stats[n_strats].name, name, 63);
    memset(&stats[n_strats].sent, 0,
           sizeof(StratStat) - offsetof(StratStat, sent));
    return n_strats++;
}

void backtest_record(const char *strategy, int outcome, float delta_aff) {
    int i = find_or_add(strategy);
    if (i < 0) return;
    stats[i].sent++;
    if (outcome > 0) stats[i].positive++;
    else if (outcome < 0) stats[i].negative++;
    stats[i].delta_affection_sum += delta_aff;
}

float backtest_winrate(const char *strategy) {
    for (int i = 0; i < n_strats; i++)
        if (strcmp(stats[i].name, strategy) == 0 && stats[i].sent > 0)
            return (float)stats[i].positive / stats[i].sent;
    return 0.5f;
}

/* 胜率<0.3 且样本>=10 就建议弃用 */
int backtest_should_deprecate(const char *strategy) {
    for (int i = 0; i < n_strats; i++)
        if (strcmp(stats[i].name, strategy) == 0)
            return stats[i].sent >= 10 &&
                   (float)stats[i].positive / stats[i].sent < 0.3f;
    return 0;
}

void backtest_report(void) {
    printf("=== 策略回测报告 ===\n");
    for (int i = 0; i < n_strats; i++) {
        float wr = stats[i].sent ? (float)stats[i].positive / stats[i].sent : 0;
        printf("  %-20s sent=%-3d 胜率=%.2f 好感Δ=%.2f%s\n",
               stats[i].name, stats[i].sent, wr,
               stats[i].delta_affection_sum,
               backtest_should_deprecate(stats[i].name) ? " [建议弃用]" : "");
    }
}

#ifdef BACKTEST_TEST
int main(void) {
    backtest_record("高价值冷回复", 1, 0.1f);
    backtest_record("高价值冷回复", -1, -0.2f);
    for (int i = 0; i < 12; i++) backtest_record("舔狗早安", -1, -0.05f);
    for (int i = 0; i < 8; i++) backtest_record("推拉开场", 1, 0.15f);
    backtest_report();
    return 0;
}
#endif
