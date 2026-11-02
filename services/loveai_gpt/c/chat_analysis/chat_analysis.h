// chat_analysis.h - 聊天记录诊断模块
#ifndef LOVEAI_CHAT_ANALYSIS_H
#define LOVEAI_CHAT_ANALYSIS_H

#ifdef __cplusplus
extern "C" {
#endif

#define MAX_TURNS 200
#define MAX_TEXT 256

typedef struct {
    int speaker;       // 0=用户(男方), 1=蛋卷(女方)
    char text[MAX_TEXT];
    int len;           // 字符长度
} Turn;

typedef struct {
    double imbalance;        // 消息失衡比 0~1 (0.5=平衡, >0.6=一方主导)
    char avoider[32];        // "user"/"partner"/"none"
    char over_reacher[32];   // "user"/"partner"/"none"
    int topic_drought_at;    // 话题枯竭轮次 (-1=无)
    int test_count;          // 测试行为次数
    int escalate_hits;       // 吵架升级命中数
    int user_msgs;
    int partner_msgs;
    int user_total_len;
    int partner_total_len;
    int cold_reply_streak;   // 连续冷淡回复
    int burst_count;         // 连发次数
    char core_verdict[128];
    char next_action[128];
    char script_line[256];   // 可复制话术
} ChatDiagnosis;

// 分析聊天记录，填充诊断结果
void chat_analyze(const char *chat_text, ChatDiagnosis *out);

#ifdef __cplusplus
}
#endif

#endif
