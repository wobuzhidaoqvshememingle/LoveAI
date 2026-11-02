// reply_pipeline.c - 回复决策管线
#include "reply_pipeline.h"
#include <string.h>
#include <stdio.h>

// 三角色-生成官：真函数
const char* reply_pipeline_generate(const char *msg, const void *analysis) {
    (void)analysis;
    printf("[生成官] reply_pipeline_generate('%s')\n", msg);
    return "嗯嗯，然后呢？";
}

static int contains(const char *h, const char *n) { return h && n && strstr(h, n); }

ReplyDecision reply_decide(const char *msg) {
    ReplyDecision d;
    memset(&d, 0, sizeof(d));
    if (!msg) return d;

    // 危险度判断
    if (contains(msg, "我去你妈") || contains(msg, "滚") || contains(msg, "废物") ||
        contains(msg, "打死你")) {
        d.intent = INTENT_FIGHT;
        d.danger = 5;
        snprintf(d.rec1, sizeof(d.rec1), "平稳止损：不回骂，平静暂停——'你这么说我没法聊'");
        snprintf(d.alt1, sizeof(d.alt1), "冷却应对：等情绪过去再谈");
        snprintf(d.alt2, sizeof(d.alt2), "引导线：用'我感到...'表达底线");
        return d;
    }
    // 索取确认："你是不是烦我了"
    if (contains(msg, "你是不是烦我") || contains(msg, "你不爱我") ||
        contains(msg, "是不是不喜欢")) {
        d.intent = INTENT_REQUEST;
        d.danger = 3;
        snprintf(d.rec1, sizeof(d.rec1), "给台阶：'没有啊，怎么这么想？我刚在忙'");
        snprintf(d.alt1, sizeof(d.alt1), "主动确认：'我喜欢你啊，别瞎想'");
        snprintf(d.alt2, sizeof(d.alt2), "转移+安抚：'今天累不累？先休息'");
        return d;
    }
    // 试探："在吗"
    if (contains(msg, "在吗") || contains(msg, "在么")) {
        d.intent = INTENT_TEST;
        d.danger = 1;
        snprintf(d.rec1, sizeof(d.rec1), "轻松回：'在呀，怎么了？'");
        snprintf(d.alt1, sizeof(d.alt1), "主动开场：'刚想找你，吃了吗？'");
        snprintf(d.alt2, sizeof(d.alt2), "慢半拍：'嗯，说'");
        return d;
    }
    // 默认普通聊天
    d.intent = INTENT_CHAT;
    d.danger = 1;
    snprintf(d.rec1, sizeof(d.rec1), "顺着聊：'嗯嗯，然后呢？'");
    snprintf(d.alt1, sizeof(d.alt1), "反问：'你呢？'");
    snprintf(d.alt2, sizeof(d.alt2), "分享：'我今天...'");
    return d;
}
