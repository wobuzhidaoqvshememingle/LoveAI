// trust_gate.h - 信任门控
#ifndef LOVEAI_TRUST_GATE_H
#define LOVEAI_TRUST_GATE_H
#ifdef __cplusplus
extern "C" {
#endif
typedef struct { int allowed; char reason[128]; } GateResult;
GateResult trust_gate_check(const char *feature, int oxytocin_level);
#ifdef __cplusplus
}
#endif
#endif
