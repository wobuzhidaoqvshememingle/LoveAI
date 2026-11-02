// tom.c - ToM 三槽 + "没事"改写
#include "tom.h"
#include <string.h>

static int contains(const char *hay, const char *needle) {
    return strstr(hay, needle) != NULL;
}

void tom_update(LoveAIState *s, const char *text) {
    if (!text) return;

    // belief
    if (contains(text, "没事") || contains(text, "算了") || contains(text, "随便")) {
        s->tom_belief = TOM_BELIEF_UPSET;  // 嘴上说没事，其实 upset
        s->recent_negative_count++;
    } else if (contains(text, "气") || contains(text, "怒") || contains(text, "委屈")) {
        s->tom_belief = TOM_BELIEF_HURT;
        s->recent_negative_count++;
    } else if (contains(text, "开心") || contains(text, "哈哈")) {
        s->tom_belief = TOM_BELIEF_OK;
    }

    // intent
    if (contains(text, "怎么办") || contains(text, "我妈") || contains(text, "老板")) {
        s->tom_intent = TOM_INTENT_VENT;
    } else if (contains(text, "你是不是") || contains(text, "你不爱") ||
               contains(text, "烦我")) {
        s->tom_intent = TOM_INTENT_REASSURE;
    } else if (contains(text, "静静") || contains(text, "别管")) {
        s->tom_intent = TOM_INTENT_SPACE;
    } else if (contains(text, "在吗") || contains(text, "陪我")) {
        s->tom_intent = TOM_INTENT_CONNECT;
    }

    // inferred_need（从文本推断三需求）
    if (contains(text, "我自己") || contains(text, "非要我") || contains(text, "凭什么")) {
        s->tom_inferred_need = TOM_NEED_AUTONOMY;
    } else if (contains(text, "做不好") || contains(text, "不行") || contains(text, "失败")) {
        s->tom_inferred_need = TOM_NEED_COMPETENCE;
    } else if (contains(text, "一个人") || contains(text, "孤独") || contains(text, "没人")) {
        s->tom_inferred_need = TOM_NEED_RELATEDNESS;
    }

    // 滑动窗口：recent_negative_count 上限 3
    if (s->recent_negative_count > 3) s->recent_negative_count = 3;
}

int tom_rewrite_when_fine(LoveAIState *s, const char *text) {
    if (!text) return 0;
    // 嘴上说"没事/算了/随便"
    int says_fine = contains(text, "没事") || contains(text, "算了") ||
                    contains(text, "随便");
    if (!says_fine) return 0;
    // 且近 3 轮有负面
    if (s->recent_negative_count >= 2) {
        s->current_intent = INTENT_REASSURE;
        s->tom_intent = TOM_INTENT_REASSURE;
        s->tom_belief = TOM_BELIEF_UPSET;
        return 1;
    }
    return 0;
}
