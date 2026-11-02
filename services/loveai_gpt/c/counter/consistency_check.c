// consistency_check.c
#include "consistency_check.h"
#include <string.h>
#include <stdio.h>
static int contains(const char *h, const char *n) { return h && n && strstr(h, n); }
ConsistencyResult consistency_check(const char *reply, const char *history) {
    ConsistencyResult r; r.ok=1; r.conflict[0]=0;
    if (!reply || !history) return r;
    // 简化：之前说加班 vs 现在说在外面
    if (contains(history, "加班") && contains(reply, "在外面")) {
        r.ok = 0;
        strcpy(r.conflict, "之前说加班，现在说在外面——可能露馅");
    }
    return r;
}
