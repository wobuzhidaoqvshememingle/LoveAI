// emotion.c - 情绪标签 + 强度 + Gross 五阶段
#include "emotion.h"
#include <string.h>
#include <stdio.h>

static int contains(const char *hay, const char *needle) {
    return strstr(hay, needle) != NULL;
}

void emotion_update(LoveAIState *s, const char *text) {
    if (!text) return;

    // 1. 标签
    uint8_t lbl = EMO_NEUTRAL;
    if (contains(text, "气") || contains(text, "火") || contains(text, "怒") ||
        contains(text, "凭什么") || contains(text, "过分")) lbl = EMO_ANGER;
    else if (contains(text, "难过") || contains(text, "伤心") || contains(text, "哭") ||
             contains(text, "委屈") || contains(text, "失落")) lbl = EMO_SAD;
    else if (contains(text, "怕") || contains(text, "担心") || contains(text, "焦虑") ||
             contains(text, "紧张") || contains(text, "慌")) lbl = EMO_ANXIOUS;
    else if (contains(text, "开心") || contains(text, "高兴") || contains(text, "哈哈") ||
             contains(text, "太好了") || contains(text, "棒")) lbl = EMO_HAPPY;
    else if (contains(text, "受伤") || contains(text, "你竟然") || contains(text, "心寒"))
        lbl = EMO_HURT;
    else if (contains(text, "恶心") || contains(text, "烦") || contains(text, "鄙视"))
        lbl = EMO_DISGUST;
    else if (contains(text, "居然") || contains(text, "竟然") || contains(text, "真的假"))
        lbl = EMO_SURPRISE;
    s->emotion_label = lbl;

    // 2. 强度：感叹号数（含全角！）+ 句长
    int excl = 0;
    for (const char *p = text; *p; p++) if (*p == '!') excl++;
    // 全角！是 UTF-8 EF BC 81
    const char *q = text;
    while ((q = strstr(q, "！")) != NULL) { excl++; q += 3; }
    int len = (int)strlen(text);
    int inten = 1;
    if (excl >= 3) inten = 9;
    else if (excl == 2) inten = 7;
    else if (excl == 1) inten = 5;
    if (len > 40) inten += 1;
    if (inten > 10) inten = 10;
    s->emotion_intensity = (uint8_t)inten;

    // 3. Gross 阶段推进
    s->emotion_stage_turns++;
    if (inten >= 7) {
        // 高唤醒：如果之前是 CALM/AROUSING，升到 PEAK
        if (s->emotion_stage == ESTAGE_CALM || s->emotion_stage == ESTAGE_AROUSING) {
            s->emotion_stage = ESTAGE_PEAK;
            s->emotion_stage_turns = 0;
        }
    } else if (inten <= 2) {
        // 低唤醒：从 PEAK 降到 RECOVERING，再到 RESOLVED
        if (s->emotion_stage == ESTAGE_PEAK) {
            s->emotion_stage = ESTAGE_RECOVERING;
            s->emotion_stage_turns = 0;
        } else if (s->emotion_stage == ESTAGE_RECOVERING && s->emotion_stage_turns >= 2) {
            s->emotion_stage = ESTAGE_RESOLVED;
        }
    } else {
        // 中等唤醒：从 CALM 升到 AROUSING
        if (s->emotion_stage == ESTAGE_CALM) s->emotion_stage = ESTAGE_AROUSING;
    }
}

void emotion_name_template(const LoveAIState *s, char *buf, int bufsz) {
    const char *word = "平静";
    switch (s->emotion_label) {
        case EMO_ANGER:   word = "生气"; break;
        case EMO_SAD:     word = "难过"; break;
        case EMO_ANXIOUS: word = "焦虑"; break;
        case EMO_HAPPY:   word = "开心"; break;
        case EMO_HURT:    word = "受伤"; break;
        case EMO_DISGUST: word = "烦躁"; break;
        case EMO_SURPRISE:word = "意外"; break;
        default: break;
    }
    snprintf(buf, bufsz, "听上去你现在挺%s的", word);
}

int emotion_reply_length_cap(const LoveAIState *s) {
    // 用户强度高时，LoveAI 回复不能太短（不能冷淡）
    // 用户强度低时，LoveAI 不能自嗨长句
    if (s->emotion_intensity >= 7) return 80;   // 高强度：可以长一点接住
    if (s->emotion_intensity >= 4) return 40;
    return 20;  // 平静：短句
}

int emotion_advice_allowed(const LoveAIState *s) {
    // 规则 8：爆发前 2 轮（PEAK/AROUSING）禁止给建议
    if (s->emotion_stage == ESTAGE_PEAK) return 0;
    if (s->emotion_stage == ESTAGE_AROUSING && s->emotion_stage_turns < 2) return 0;
    return 1;
}
