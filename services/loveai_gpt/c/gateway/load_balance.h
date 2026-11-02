// load_balance.h - 多模型竞速负载均衡
#ifndef LOVEAI_LB_H
#define LOVEAI_LB_H
#ifdef __cplusplus
extern "C" {
#endif
typedef struct {
    char reply[256];
    char source[16];   // "L1" / "L2"
    double latency_ms;
} LBResult;
LBResult lb_generate(const char *prompt);
#ifdef __cplusplus
}
#endif
#endif
