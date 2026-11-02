// consistency_check.h - 露馅检查
#ifndef LOVEAI_CONSISTENCY_H
#define LOVEAI_CONSISTENCY_H
#ifdef __cplusplus
extern "C" {
#endif
typedef struct { int ok; char conflict[128]; } ConsistencyResult;
ConsistencyResult consistency_check(const char *reply, const char *history);
#ifdef __cplusplus
}
#endif
#endif
