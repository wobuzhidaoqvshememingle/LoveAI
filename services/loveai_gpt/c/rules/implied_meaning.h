// implied_meaning.h - 弦外之音三层分析
#ifndef LOVEAI_IMPLIED_H
#define LOVEAI_IMPLIED_H

#ifdef __cplusplus
extern "C" {
#endif

typedef struct {
    char literal[128];    // 字面层：字面意思
    char violation[64];   // 结构层：违反什么语用准则
    char implied[128];    // 言外层：真实意图/情绪底色
    int sentiment;         // -1 负面, 0 中性, 1 正面
} ImpliedReport;

// 分析单条消息
ImpliedReport implied_meaning_analyze(const char *msg);

#ifdef __cplusplus
}
#endif

#endif
