// confidence.c - 置信度评估
#include "confidence.h"
#include <string.h>
#include <stdio.h>
#include <stdlib.h>

float confidence_l1_threshold(void) { return 0.6f; }
float confidence_l2_threshold(void) { return 0.5f; }

ConfidenceResult confidence_eval(const char *reply, const LoveAIState *st,
                                 int skill_hit) {
    ConfidenceResult r;
    memset(&r, 0, sizeof(r));
    r.skill_hit = skill_hit;
    if (!reply || !*reply) {
        r.score = 0.0f;
        snprintf(r.reason, sizeof(r.reason), "empty reply");
        return r;
    }

    int len = (int)strlen(reply);
    float score = 0.5f;  // 基线

    // 1. 模板命中 → +0.3
    if (skill_hit) score += 0.3f;

    // 2. 回复长度
    if (len < 5) {
        r.too_short = 1;
        score -= 0.3f;
        snprintf(r.reason, sizeof(r.reason), "too_short");
    } else if (len > 10) {
        score += 0.1f;
    }

    // 3. <unk> 占比（粗查）
    int unk = 0;
    const char *p = reply;
    while ((p = strstr(p, "<unk>")) != NULL) { unk++; p += 5; }
    if (unk > 0) {
        r.unk_ratio_high = 1;
        score -= 0.2f;
        snprintf(r.reason, sizeof(r.reason), "unk_ratio=%d", unk);
    }

    // 4. 重复率（同一 2-gram 出现 3 次以上）
    // 简化：统计相邻两字重复
    int repeat = 0;
    for (int i = 0; i + 6 < len; i += 3) {
        if (strncmp(reply + i, reply + i + 3, 3) == 0) repeat++;
    }
    r.repeat_ratio = len > 6 ? (float)repeat / (len / 3) : 0;
    if (r.repeat_ratio > 0.3f) {
        score -= 0.2f;
        snprintf(r.reason, sizeof(r.reason), "repeat_ratio=%.2f", r.repeat_ratio);
    }

    // 5. 情绪阶段：PEAK 阶段需要更强共情
    if (st && st->emotion_stage == 2 /*PEAK*/ && len < 20) {
        score -= 0.1f;
        snprintf(r.reason, sizeof(r.reason), "peak_too_short");
    }

    if (score < 0) score = 0;
    if (score > 1) score = 1;
    r.score = score;
    return r;
}
