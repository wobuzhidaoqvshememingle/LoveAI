// probe_detect.c
#include "probe_detect.h"
#include <string.h>
#include <stdio.h>
static int contains(const char *h, const char *n) { return h && n && strstr(h, n); }
ProbeResult probe_detect(const char *msg) {
    ProbeResult r; r.is_probe=0; r.type[0]=0;
    if (!msg) return r;
    if (contains(msg, "你是不是烦我") || contains(msg, "你把我当什么")) {
        r.is_probe = 1; strcpy(r.type, "确认试探");
    } else if (contains(msg, "你以前") || contains(msg, "你前任")) {
        r.is_probe = 1; strcpy(r.type, "过往试探");
    }
    return r;
}
