/* rosenthal.c - 正面强化引擎实现（罗森塔尔效应 / 项目4 落库批次一）
 * 词库+模板实现（contains 风格，与 attachment.c 一致）；不改原文输入，只做话术层改写。
 */
#include "rosenthal.h"
#include <stdio.h>
#include <string.h>

/* ---------- 内部词库与模板 ---------- */

typedef struct {
    const char *pattern;
    const char *rewrite_tpl;
    int kind;      /* 1=自我否定 2=指责 3=固化标签 4=负面预判 6=Golem 防线 */
    int priority;  /* 越大越先匹配 */
} RosRule;

static const RosRule RULES[] = {
    /* --- ⑥ Golem 防线（最高优先级：先拦截固定型预判） --- */
    {"我就知道你会", "我知道你现在很挫败，但你一直在进步——这次试试换个做法？", 6, 90},
    {"你永远改不了", "别急着下结论——每一点小改变都算数。", 6, 90},
    {"你从来都这样", "过去的模式不代表未来——这次我们换个方式。", 6, 90},
    /* --- ④ 伴侣负面预判 → 可证伪善意归因 --- */
    {"肯定不爱", "TA 可能在忙，晚点会说。", 4, 70},
    {"肯定讨厌", "TA 可能在忙，晚点会说。", 4, 70},
    {"他不回", "TA 可能在忙，晚点会说。", 4, 70},
    {"她不理", "TA 可能在忙，晚点会说。", 4, 70},
    {"他肯定不想", "TA 可能在忙，晚点会说。", 4, 70},
    /* --- ③ 固化标签 → 情境化+可变向 --- */
    {"你就是", "在那种情况下你有点紧张很正常，多练两次会稳的。", 3, 50},
    {"你永远", "别给自己贴标签——你一直在变化。", 3, 50},
    {"你天生", "这只是暂时的状态，练习会带来改变。", 3, 50},
    /* --- ② 指责 → 期待句 --- */
    {"你不该", "下次遇到类似的情况，我们一起试试别的办法。", 2, 30},
    {"你又说错", "没关系，我们换个思路再试一次。", 2, 30},
    {"你怎么又", "下次遇到这种情况，我们一起试试新办法。", 2, 30},
    /* --- ① 自我否定 → 具体肯定+成长期待 --- */
    {"我就是不会", "别这么说——你上次已经做得不错了，再练一次会更顺。", 1, 10},
    {"我总是搞砸", "别这么说——你上次已经做得不错了，再练一次会更顺。", 1, 10},
    {"我配不上", "你已经在变好了，值得被好好对待。", 1, 10},
    {"我不行", "你上次已经做到了，再试一次会更稳。", 1, 10},
    {"我没用", "别这么否定自己——你一直在进步。", 1, 10},
};

#define N_RULES ((int)(sizeof(RULES) / sizeof(RULES[0])))

/* 频率计数：本轮已给出具体肯定的次数（规则⑤） */
static int positive_this_round = 0;

/* ---------- API ---------- */

int rosenthal_rewrite(const char *input, char *out, size_t out_len) {
    if (!input || !out || out_len <= 0) return 0;
    out[0] = 0;
    /* 先按优先级找第一条命中（优先级高的 Golem 优先） */
    int best = -1, best_pri = -1;
    for (int i = 0; i < N_RULES; i++) {
        if (strstr(input, RULES[i].pattern) && RULES[i].priority > best_pri) {
            best = i;
            best_pri = RULES[i].priority;
        }
    }
    if (best < 0) {
        /* 未命中：原样拷贝 */
        strncpy(out, input, out_len - 1);
        out[out_len - 1] = 0;
        return 0;
    }
    /* 命中：改写为正面强化话术 */
    snprintf(out, out_len, "%s", RULES[best].rewrite_tpl);
    /* 规则⑤：给出具体肯定（自我否定类）后计数+1 */
    if (RULES[best].kind == 1) positive_this_round++;
    return 1;
}

void rosenthal_track(const char *user_msg) {
    if (!user_msg) return;
    /* 频率计数：输入为自我否定句（规则①词库命中）即视为需要给肯定，标记本轮已响应 */
    static const char *neg_patterns[] = {
        "我就是不会", "我总是搞砸", "我配不上", "我不行", "我没用", "我做不到"
    };
    for (size_t i = 0; i < sizeof(neg_patterns) / sizeof(neg_patterns[0]); i++) {
        if (strstr(user_msg, neg_patterns[i])) {
            positive_this_round++;
            return;
        }
    }
}

int rosenthal_need_positive(const LoveAIState *s) {
    if (!s) return 0;
    /* 情绪负值（愤怒/悲伤/焦虑/受伤）或强度≥7，或本轮尚无具体肯定 → 需补肯定 */
    if (s->emotion_label == EMO_ANGER || s->emotion_label == EMO_SAD ||
        s->emotion_label == EMO_ANXIOUS || s->emotion_label == EMO_HURT) {
        return 1;
    }
    if (s->emotion_intensity >= 7) return 1;
    if (positive_this_round == 0) return 1;
    return 0;
}
