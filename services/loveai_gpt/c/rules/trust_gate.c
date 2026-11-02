// trust_gate.c
#include "trust_gate.h"
#include <string.h>
#include <stdio.h>
GateResult trust_gate_check(const char *feature, int ox) {
    GateResult r; r.allowed=1; r.reason[0]=0;
    if (strcmp(feature, "counter") == 0 && ox < 30) {
        r.allowed = 0;
        strcpy(r.reason, "信任<30不能用反制线，先建立基础信任");
    } else if (strcmp(feature, "invite") == 0 && ox < 50) {
        r.allowed = 0;
        strcpy(r.reason, "信任<50不能邀约，先线上聊熟");
    }
    return r;
}
