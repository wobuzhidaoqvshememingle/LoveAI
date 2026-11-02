// fsm.c - FSM 骨架 + 8 意图分类 + 槽位抽取
#include "fsm.h"
#include <string.h>
#include <ctype.h>

// 简单 UTF-8 子串匹配（不区分大小写对 ASCII）
static int contains(const char *hay, const char *needle) {
    return strstr(hay, needle) != NULL;
}

uint8_t fsm_classify_intent(LoveAIState *s, const char *text) {
    (void)s;
    if (!text || !*text) return INTENT_UNKNOWN;

    // 结束类优先
    if (contains(text, "睡了") || contains(text, "晚安") || contains(text, "拜拜") ||
        contains(text, "先这样") || contains(text, "走了")) {
        return INTENT_CLOSING;
    }
    // 求确认 / 测试类
    if (contains(text, "你是不是") || contains(text, "你不爱") || contains(text, "烦我") ||
        contains(text, "谁会喜欢") || contains(text, "你讨厌") || contains(text, "还喜欢")) {
        return INTENT_REASSURE;
    }
    // 求安慰
    if (contains(text, "累死") || contains(text, "好累") || contains(text, "难过") ||
        contains(text, "伤心") || contains(text, "委屈") || contains(text, "哭") ||
        contains(text, "压力大") || contains(text, "不开心")) {
        return INTENT_COMFORT;
    }
    // 求建议
    if (contains(text, "怎么办") || contains(text, "要不要") || contains(text, "我妈") ||
        contains(text, "我爸") || contains(text, "老板") || contains(text, "考公") ||
        contains(text, "辞职") || contains(text, "该不该")) {
        return INTENT_ADVICE;
    }
    // 计划类
    if (contains(text, "去哪") || contains(text, "吃饭") || contains(text, "看电影") ||
        contains(text, "周末") || contains(text, "明天") || contains(text, "下周") ||
        contains(text, "几点") || contains(text, "约")) {
        return INTENT_PLAN;
    }
    // 调情
    if (contains(text, "想你") || contains(text, "抱抱") || contains(text, "亲亲") ||
        contains(text, "爱你") || contains(text, "老婆") || contains(text, "老公")) {
        return INTENT_FLIRT;
    }
    return INTENT_CHAT;
}

void fsm_extract_slots(LoveAIState *s, const char *text) {
    memset(s->slot_time, 0, sizeof(s->slot_time));
    memset(s->slot_person, 0, sizeof(s->slot_person));
    memset(s->slot_number, 0, sizeof(s->slot_number));
    if (!text) return;

    // 时间槽：找"明天/今天/后天/晚上/早上/点"
    if (contains(text, "明天")) strcpy(s->slot_time, "明天");
    else if (contains(text, "后天")) strcpy(s->slot_time, "后天");
    else if (contains(text, "今晚")) strcpy(s->slot_time, "今晚");
    else if (contains(text, "今天")) strcpy(s->slot_time, "今天");
    if (contains(text, "晚上")) strcat(s->slot_time, "晚上");
    if (contains(text, "早上")) strcat(s->slot_time, "早上");

    // 数字槽：找 ASCII 数字
    for (const char *p = text; *p; p++) {
        if (isdigit((unsigned char)*p)) {
            int i = 0;
            while (isdigit((unsigned char)p[i]) && i < (int)sizeof(s->slot_number)-1) {
                s->slot_number[i] = p[i]; i++;
            }
            s->slot_number[i] = 0;
            break;
        }
    }

    // 人名槽：简化——找"和XXX"模式（3 个汉字以内）
    const char *he = strstr(text, "和");
    if (he) {
        const char *q = he + 1;
        int n = 0;
        while (*q && n < 6) {  // 最多 2 个汉字（6 字节 UTF-8）
            unsigned char c = (unsigned char)*q;
            if (c < 0x80) break;  // ASCII 停止
            int clen = (c >= 0xE0) ? 3 : (c >= 0xC0 ? 2 : 1);
            for (int i = 0; i < clen && n < (int)sizeof(s->slot_person)-1; i++) {
                s->slot_person[n++] = *q++;
            }
            s->slot_person[n] = 0;
            if (n >= 6) break;
        }
    }
}

void fsm_update(LoveAIState *s, const char *text) {
    s->current_intent = fsm_classify_intent(s, text);
    fsm_extract_slots(s, text);
}
