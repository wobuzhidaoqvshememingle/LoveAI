/* rules/bayesian_state.c — 贝叶斯关系状态更新
 * 每次互动更新"她喜欢我"的后验概率
 * 先验 + 新证据 → 后验
 */
#include <math.h>
#include <stdio.h>

static float p_likes = 0.5f;  /* 先验 50% */

void bayes_reset(void) { p_likes = 0.5f; }

/* 贝叶斯更新：p = p*P(E|H) / (p*P(E|H) + (1-p)*P(E|¬H)) */
static float bayes_update(float prior, float p_eh, float p_enh) {
    float num = prior * p_eh;
    float den = num + (1 - prior) * p_enh;
    if (den < 1e-9f) return prior;
    float post = num / den;
    if (post < 0.01f) post = 0.01f;
    if (post > 0.99f) post = 0.99f;
    return post;
}

/* 证据：她回消息快 */
void bayes_msg_fast(void)   { p_likes = bayes_update(p_likes, 0.7f, 0.2f); }
/* 证据：她回消息慢 */
void bayes_msg_slow(void)   { p_likes = bayes_update(p_likes, 0.2f, 0.6f); }
/* 证据：她主动找你 */
void bayes_initiate(void)   { p_likes = bayes_update(p_likes, 0.8f, 0.1f); }
/* 证据：她问你问题（感兴趣） */
void bayes_ask_q(void)      { p_likes = bayes_update(p_likes, 0.7f, 0.2f); }
/* 证据：她发表情包/开玩笑 */
void bayes_playful(void)    { p_likes = bayes_update(p_likes, 0.6f, 0.25f); }
/* 证据：她拒绝邀约 */
void bayes_reject_date(void){ p_likes = bayes_update(p_likes, 0.1f, 0.5f); }

float bayes_p_likes(void) { return p_likes; }

const char *bayes_verdict(void) {
    if (p_likes > 0.8) return "她很喜欢你，可以推进";
    if (p_likes > 0.6) return "有点意思，继续观察";
    if (p_likes > 0.4) return "中性，别自嗨";
    if (p_likes > 0.2) return "偏冷淡，调整策略";
    return "她不感兴趣，止损";
}

#ifdef BAYES_STATE_TEST
int main(void) {
    printf("初始: %.2f %s\n", p_likes, bayes_verdict());
    bayes_initiate(); bayes_ask_q(); bayes_msg_fast(); bayes_playful();
    printf("4次正面: %.2f %s\n", p_likes, bayes_verdict());
    bayes_msg_slow(); bayes_msg_slow(); bayes_reject_date();
    printf("3次负面: %.2f %s\n", p_likes, bayes_verdict());
    return 0;
}
#endif
