/* bayesian/relationship_bayes.c — 贝叶斯关系状态更新
 * 维护几个维度的后验概率（兴趣度/亲密度/危险度）
 * 每条新证据进来更新一次，不硬编码阈值
 */
#include <math.h>
#include <stdio.h>

typedef struct {
    float p;      /* 当前后验 0-1 */
    float prior;  /* 先验 */
    int n;        /* 观测次数 */
} BayesNode;

static BayesNode interest = {0.5, 0.5, 0};
static BayesNode danger = {0.1, 0.1, 0};

/* 似然比 odds = P(E|H) / P(E|¬H)
 * 输入：观察到一条证据 E，H 为真时概率 p_eh，H 假时 p_eh_not */
static void update(BayesNode *node, float p_eh, float p_eh_not) {
    float odds = node->p / (1 - node->p);
    float lr = p_eh / (p_eh_not + 1e-9f);
    odds *= lr;
    node->p = odds / (1 + odds);
    if (node->p < 0.01f) node->p = 0.01f;
    if (node->p > 0.99f) node->p = 0.99f;
    node->n++;
}

/* 她主动找我 → 兴趣度↑ */
void bayes_positive_signal(void) { update(&interest, 0.8f, 0.2f); }
/* 她已读不回 → 兴趣度↓ */
void bayes_silent_signal(void) { update(&interest, 0.15f, 0.6f); }
/* 她提到别人 → 危险度↑ */
void bayes_competitor_signal(void) { update(&danger, 0.7f, 0.1f); }
/* 她发脾气 → 危险度↑ */
void bayes_angry_signal(void) { update(&danger, 0.6f, 0.1f); }

float bayes_interest(void) { return interest.p; }
float bayes_danger(void) { return danger.p; }
int bayes_evidence_count(void) { return interest.n + danger.n; }

#ifdef BAYES_TEST
int main(void) {
    printf("初始: 兴趣=%.2f 危险=%.2f\n", bayes_interest(), bayes_danger());
    for (int i = 0; i < 3; i++) bayes_positive_signal();
    printf("3次主动后: 兴趣=%.2f\n", bayes_interest());
    for (int i = 0; i < 2; i++) bayes_silent_signal();
    printf("2次已读不回: 兴趣=%.2f\n", bayes_interest());
    bayes_competitor_signal();
    printf("提到别人: 危险=%.2f\n", bayes_danger());
    return 0;
}
#endif
