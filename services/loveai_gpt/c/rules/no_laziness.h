// no_laziness.h - 反偷懒规则
#ifndef LOVEAI_NO_LAZINESS_H
#define LOVEAI_NO_LAZINESS_H
#ifdef __cplusplus
extern "C" {
#endif
typedef struct { int included; int called; int tested; } LazinessCheck;
LazinessCheck no_laziness_check(const char *module_name);
#ifdef __cplusplus
}
#endif
#endif
