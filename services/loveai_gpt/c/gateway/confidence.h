// confidence.h - L1 输出置信度评估器
#ifndef LOVEAI_CONFIDENCE_H
#define LOVEAI_CONFIDENCE_H

#include "rules/state.h"

#ifdef __cplusplus
extern "C" {
#endif

typedef struct {
    float score;          // 0.0 ~ 1.0
    int   skill_hit;       // 1=模板命中
    int   too_short;       // 1=<5字
    int   unk_ratio_high;  // 1=<unk>占比高
    float repeat_ratio;    // 重复片段占比 0..1
    char  reason[128];     // 低置信原因
} ConfidenceResult;

// 评估回复置信度
ConfidenceResult confidence_eval(const char *reply, const LoveAIState *st,
                                 int skill_hit);

// 阈值：score < threshold 触发降级
float confidence_l1_threshold(void);   // 默认 0.6
float confidence_l2_threshold(void);   // 默认 0.5

#ifdef __cplusplus
}
#endif

#endif
