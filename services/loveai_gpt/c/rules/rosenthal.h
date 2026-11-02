/* rosenthal.h - 正面强化引擎（罗森塔尔效应 / 项目4 落库批次一）
 * 6 条规则：①自我否定→具体肯定+成长期待 ②指责→期待句 ③禁用固化标签→情境化+可变向
 * ④伴侣负面预判→可证伪善意归因 ⑤频率规则（每轮至少 1 次具体肯定）⑥Golem 防线（禁用固定型预判）
 * 学术依据：Rosenthal & Jacobson 1968 + Raudenbush 1984 元分析（效应真实但小且有条件）
 * 编译：gcc -O2 -std=gnu11 -Wall -I rules -o rosenthal_test.exe rosenthal_test.c rosenthal.c state.c
 */
#ifndef LOVEAI_RULES_ROSENTHAL_H
#define LOVEAI_RULES_ROSENTHAL_H

#include "state.h"
#include <stddef.h>

#ifdef __cplusplus
extern "C" {
#endif

/* 规则条目：pattern=触发子串（strstr 匹配），kind=规则类别（1/2/3/4/6），priority 越高越先匹配 */
typedef struct {
    const char *pattern;
    const char *rewrite_tpl;
    int kind;
    int priority;
} RosenthalRule;

/* 对输入（AI 草拟回复 或 用户自我否定句）逐条规则匹配改写：
 * 命中 Golem（⑥）→ 拦截改写；命中 ①②③④ → 改写为正面强化话术；
 * 全部未命中 → 原样拷贝。返回 1=已改写，0=未改写（原样）。 */
int rosenthal_rewrite(const char *input, char *out, size_t out_len);

/* 频率计数：本轮已给出具体肯定（每次命中自我否定类规则即计一次） */
void rosenthal_track(const char *user_msg);

/* 是否需要补一句正面肯定：emotion 负值 / 强度≥7 / 本轮尚无具体肯定 → 1 */
int rosenthal_need_positive(const LoveAIState *s);

#ifdef __cplusplus
}
#endif

#endif /* LOVEAI_RULES_ROSENTHAL_H */
