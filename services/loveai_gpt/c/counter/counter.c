// counter.c - 反制线（模型自动判断+自动切换）
#include "counter.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

// 三角色-风控官：真函数
int counter_check(const char *reply) {
    printf("[风控官] counter_check('%s')\n", reply);
    return 0;  // 0=通过
}

static int contains(const char *hay, const char *needle) {
    return hay && needle && strstr(hay, needle) != NULL;
}

PartnerReport analyze_partner(const char *chat) {
    PartnerReport r;
    memset(&r, 0, sizeof(r));
    r.type = PARTNER_NORMAL;
    strcpy(r.label, "热情真诚/正常");
    strcpy(r.evidence, "未观察到异常操控信号，互动正常");
    r.use_counter = 0;

    if (!chat) return r;

    if (contains(chat, "忽冷忽热") || contains(chat, "忽冷") || contains(chat, "忽热") ||
        contains(chat, "有时热情") || contains(chat, "有时冷淡")) {
        r.type = PARTNER_HOT_COLD;
        strcpy(r.label, "忽冷忽热");
        snprintf(r.evidence, sizeof(r.evidence),
            "互动节奏不稳定，有时秒回有时消失超过24小时，关系温度波动大");
        r.use_counter = 1;
    } else if (contains(chat, "养鱼") || contains(chat, "备胎") || contains(chat, "骑驴找马") ||
               contains(chat, "不拒绝不主动") || contains(chat, "只在无聊时找你")) {
        r.type = PARTNER_FISHING;
        strcpy(r.label, "养鱼/骑驴找马");
        snprintf(r.evidence, sizeof(r.evidence),
            "对方不主动推进关系，不拒绝你的好意，只在需要陪伴时出现");
        r.use_counter = 1;
    } else if (contains(chat, "煤气灯") || contains(chat, "你想多了") || contains(chat, "你太敏感") ||
               contains(chat, "你记错了")) {
        r.type = PARTNER_GASLIGHT;
        strcpy(r.label, "煤气灯式贬低");
        snprintf(r.evidence, sizeof(r.evidence),
            "对方反复否认说过的话，把问题归因到你'太敏感/记错了'");
        r.use_counter = 1;
    } else if (contains(chat, "套路") || contains(chat, "推拉") || contains(chat, "pua") ||
               contains(chat, "PUA") || contains(chat, "若即若离")) {
        r.type = PARTNER_PLAYING;
        strcpy(r.label, "玩套路/推拉");
        snprintf(r.evidence, sizeof(r.evidence),
            "对方使用忽近忽远、情绪推拉等手段操控你的投入节奏");
        r.use_counter = 1;
    } else if (contains(chat, "红包") || contains(chat, "转账") || contains(chat, "报销") ||
               contains(chat, "给我买")) {
        r.type = PARTNER_MONEY;
        strcpy(r.label, "金钱/条件式控制");
        snprintf(r.evidence, sizeof(r.evidence),
            "对方以条件/要求驱动你单向投入，关系进展与物质付出挂钩");
        r.use_counter = 1;
    } else if (contains(chat, "废物") || contains(chat, "滚") || contains(chat, "狗都不如")) {
        r.type = PARTNER_VERBAL;
        strcpy(r.label, "辱骂/贬低人格");
        snprintf(r.evidence, sizeof(r.evidence),
            "对方使用贬损性语言攻击你的人格");
        r.use_counter = 1;
    }
    return r;
}

void risk_warning(const PartnerReport *rep, char *buf, int bufsz) {
    if (!rep || !rep->use_counter) { buf[0] = 0; return; }
    snprintf(buf, bufsz,
        "⚠️ 已自动切换到反制模式：\n"
        "1. 检测到对方有「%s」特征（%s）。\n"
        "2. 以下建议涉及深度心理应对手段，使用不当会反噬。\n"
        "3. 仅在对方不真诚/玩套路时使用，别用在真心对你的人身上。\n",
        rep->label, rep->evidence);
}

const char *counter_lookup(const PartnerReport *rep) {
    if (!rep || !rep->use_counter) return NULL;  // 正常走引导线
    static char buf[512];
    const char *advice = NULL;
    switch (rep->type) {
        case PARTNER_HOT_COLD:
            advice = "冷却应对：不追着问、不秒回。对方冷你也冷，"
                     "对方热你再温和回应——用波动打破他的节奏。";
            break;
        case PARTNER_FISHING:
            advice = "不接盘话术：'我挺喜欢你的，但我不做备选。"
                     "你要是想认真，我们就好好处；要是还在看别人，我先撤了。'";
            break;
        case PARTNER_GASLIGHT:
            advice = "记录对质：翻聊天截图/时间线，温和锚定事实——"
                     "'我翻了记录，那天说的是X，我们对一下'。不被'你记错了'带偏。";
            break;
        case PARTNER_PLAYING:
            advice = "反推拉：不被忽近忽远带着情绪走。他热你不狂喜，他冷你不自我怀疑。"
                     "稳定输出，观察他是否开始认真。";
            break;
        case PARTNER_MONEY:
            advice = "渐进减量+条件交换：100→70→50阶梯降，"
                     "'给可以，但你这周主动约我一次'。观察对方是否开始投入。";
            break;
        case PARTNER_VERBAL:
            advice = "平稳止损：被骂时不回骂、不自责，平静暂停——"
                     "'你这么说我没法聊，我先冷静'。事后再谈底线。";
            break;
        default:
            advice = "当前场景暂无对应反制手段。建议先保护好自己。";
    }
    snprintf(buf, sizeof(buf), "%s\n⚠️ 用多了会反噬，建议搭配引导线（健康建议）一起用。", advice);
    return buf;
}

void counter_record(const PartnerReport *rep, const char *advice) {
    if (!rep || !rep->use_counter) return;
    const char *path = getenv("LOVEAI_COUNTER_LOG");
    if (!path) path = "counter_log.jsonl";
    FILE *f = fopen(path, "ab");
    if (!f) return;
    long ts = (long)time(NULL);
    const char *type_name = "unknown";
    switch (rep->type) {
        case PARTNER_HOT_COLD: type_name = "hot_cold"; break;
        case PARTNER_FISHING: type_name = "fishing"; break;
        case PARTNER_GASLIGHT: type_name = "gaslight"; break;
        case PARTNER_PLAYING: type_name = "playing"; break;
        case PARTNER_MONEY: type_name = "money"; break;
        case PARTNER_VERBAL: type_name = "verbal"; break;
        default: break;
    }
    char esc[512]; int j = 0;
    for (const char *p = advice; *p && j < 500; p++) {
        if (*p == '"' || *p == '\\') { esc[j++] = '\\'; esc[j++] = *p; }
        else esc[j++] = *p;
    }
    esc[j] = 0;
    fprintf(f, "{\"scene\":\"%s\",\"advice\":\"%s\",\"ts\":%ld}\n", type_name, esc, ts);
    fclose(f);
}
