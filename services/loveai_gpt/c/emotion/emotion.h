// emotion.h - 情感分析模块（预留接口，未实现）
#ifndef LOVEAI_EMOTION_H
#define LOVEAI_EMOTION_H

typedef struct {
    int emotion;   // 0=neutral,1=happy,2=sad,3=angry,4=anxious
    float confidence;
} EmotionResult;

// 预留：分析输入文本的情感倾向
EmotionResult emotion_analyze(const char *text);

#endif
