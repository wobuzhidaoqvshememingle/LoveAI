// peak_end.h - 峰终定律
#ifndef LOVEAI_PEAK_END_H
#define LOVEAI_PEAK_END_H
#ifdef __cplusplus
extern "C" {
#endif
typedef struct {
    char peak[128];
    char ending[128];
} PeakEnd;
PeakEnd peak_end_suggestion(const char *history);
#ifdef __cplusplus
}
#endif
#endif
