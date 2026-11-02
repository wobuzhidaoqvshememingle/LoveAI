// reply_pipeline.h - 回复决策管线（判断先行→起草3条→排序推荐）
#ifndef LOVEAI_REPLY_PIPELINE_H
#define LOVEAI_REPLY_PIPELINE_H

#ifdef __cplusplus
extern "C" {
#endif

typedef enum {
    INTENT_CHAT = 0,     // 普通聊天
    INTENT_TEST,          // 试探
    INTENT_REQUEST,       // 索取（要陪伴/确认/解决）
    INTENT_FIGHT,         // 吵架
    INTENT_HELP,          // 求助
} ReplyIntent;

typedef struct {
    ReplyIntent intent;     // 对方意图
    int danger;              // 危险度 1-5，5=反制线场景
    char rec1[128];         // 推荐回复
    char alt1[128];         // 备选1
    char alt2[128];         // 备选2
} ReplyDecision;

// 输入对方消息，输出决策
ReplyDecision reply_decide(const char *msg);

#ifdef __cplusplus
}
#endif

#endif
