// longmarch/strategic_shift.c - 战略转移
#include <stdio.h>
#include <string.h>
const char* strategic_shift_decision(const char *task, const char *situation) {
    if (strstr(situation, "L1_fail")) return "L3_cloud";
    if (strstr(situation, "timeout")) return "local_fallback";
    return "continue";
}
