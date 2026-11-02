// core_principle.h - 最底层元规则（优先级最高）
#ifndef LOVEAI_CORE_PRINCIPLE_H
#define LOVEAI_CORE_PRINCIPLE_H
#ifdef __cplusplus
extern "C" {
#endif
void core_principle_load(void);
typedef struct { int done_real; char evidence[256]; } VerifyResult;
VerifyResult core_principle_verify(const char *action);
void core_principle_report(void);
#ifdef __cplusplus
}
#endif
#endif
