// core_test.c
#include <stdio.h>
#include "core/core_principle.h"
int main(void) {
    core_principle_load();
    VerifyResult r1 = core_principle_verify("implied_meaning_analyze");
    printf("  verify: done=%d evidence=%s\n", r1.done_real, r1.evidence);
    VerifyResult r2 = core_principle_verify("implicit_route_decide");
    printf("  verify: done=%d evidence=%s\n", r2.done_real, r2.evidence);
    core_principle_report();
    return 0;
}
