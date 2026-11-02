// counter.h - 反制线（模型自动判断+自动切换，切到反制线必弹警告）
// 流程: analyze_partner → 正常=引导线；异常=自动切反制线 → 弹三条警告 → 反制建议
#ifndef LOVEAI_COUNTER_H
#define LOVEAI_COUNTER_H

#ifdef __cplusplus
extern "C" {
#endif

typedef enum {
    PARTNER_NORMAL = 0,
    PARTNER_HOT_COLD,
    PARTNER_FISHING,
    PARTNER_GASLIGHT,
    PARTNER_PLAYING,
    PARTNER_VERBAL,
    PARTNER_MONEY,
    PARTNER_UNKNOWN
} PartnerType;

typedef struct {
    PartnerType type;
    char label[64];
    char evidence[256];
    int use_counter;     // 1=自动切反制线，0=走引导线
} PartnerReport;

// 自动分析聊天记录
PartnerReport analyze_partner(const char *chat_history);

// 反制线三条警告（切到反制线时弹，第一条含具体特征）
void risk_warning(const PartnerReport *rep, char *buf, int bufsz);

// 返回反制建议（自动带"⚠️ 用多了会反噬"标注）
const char *counter_lookup(const PartnerReport *rep);

// 记录使用（自动写）
void counter_record(const PartnerReport *rep, const char *advice);

#ifdef __cplusplus
}
#endif

#endif
