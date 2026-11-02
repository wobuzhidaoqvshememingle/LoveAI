// implied_meaning.c - 弦外之音三层分析
#include "implied_meaning.h"
#include <string.h>
#include <stdio.h>

static int contains(const char *h, const char *n) { return h && n && strstr(h, n); }

ImpliedReport implied_meaning_analyze(const char *msg) {
    ImpliedReport r;
    memset(&r, 0, sizeof(r));
    if (!msg) return r;

    // 字面意思（简化：直接复制原文前 128 字）
    snprintf(r.literal, sizeof(r.literal), "%s", msg);

    // 默认中性
    r.sentiment = 0;
    snprintf(r.violation, sizeof(r.violation), "无");
    snprintf(r.implied, sizeof(r.implied), "正常表达");

    // 情绪关键词
    if (contains(msg, "烦") || contains(msg, "累") || contains(msg, "算了") || contains(msg, "唉")) {
        r.sentiment = -30;
    }
    if (contains(msg, "开心") || contains(msg, "喜欢") || contains(msg, "想你")) {
        r.sentiment = 30;
    }

    // 1. 反语讽刺（褒词贬用）
    if (contains(msg, "你可真厉害") || contains(msg, "你可真行") ||
        contains(msg, "挺好的") || contains(msg, "呵呵") || contains(msg, "厉害了")) {
        snprintf(r.violation, sizeof(r.violation), "质准则（反语）");
        snprintf(r.implied, sizeof(r.implied), "反话：实际在嘲讽/不满");
        r.sentiment = -1;
        return r;
    }
    // 2. 双关/留白（随便/都行/你看着办）
    if (contains(msg, "随便") || contains(msg, "都行") || contains(msg, "你看着办")) {
        snprintf(r.violation, sizeof(r.violation), "量准则（留白）");
        snprintf(r.implied, sizeof(r.implied), "不是真随便，是懒得选/有期待");
        r.sentiment = 0;
        return r;
    }
    // 3. 情绪底色："没事"=有事
    if (contains(msg, "我没事") || contains(msg, "没事")) {
        snprintf(r.violation, sizeof(r.violation), "质准则（口是心非）");
        snprintf(r.implied, sizeof(r.implied), "说没事=有事，需要被追问");
        r.sentiment = -1;
        return r;
    }
    // 4. 量准则违反：单字/两字 = 回避
    size_t len = strlen(msg);
    // UTF-8 中文3字节一字，len<=6 算单字/两字
    if (len <= 6) {
        snprintf(r.violation, sizeof(r.violation), "量准则（太少）");
        snprintf(r.implied, sizeof(r.implied), "回复过短=回避/敷衍");
        r.sentiment = -1;
        return r;
    }
    return r;
}
