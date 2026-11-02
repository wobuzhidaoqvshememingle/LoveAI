// anchoring.h - 锚定效应
#ifndef LOVEAI_ANCHORING_H
#define LOVEAI_ANCHORING_H
#ifdef __cplusplus
extern "C" {
#endif
typedef struct {
    int score;
    char advice[128];
} Anchoring;
Anchoring anchoring_score(const char *reply);
#ifdef __cplusplus
}
#endif
#endif
