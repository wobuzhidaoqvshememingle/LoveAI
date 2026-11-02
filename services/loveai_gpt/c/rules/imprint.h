// imprint.h - 印刻效应
#ifndef LOVEAI_IMPRINT_H
#define LOVEAI_IMPRINT_H
#ifdef __cplusplus
extern "C" {
#endif
typedef struct {
    char label[32];
    int severity;
    char advice[128];
} Imprint;
Imprint imprint_analyze(const char *history_10);
#ifdef __cplusplus
}
#endif
#endif
