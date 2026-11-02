// trace.c - 轨迹记录
#include "trace.h"
#include <stdio.h>
#include <time.h>

void trace_log(const char *event, const char *data) {
    time_t t = time(NULL);
    struct tm *tm = localtime(&t);
    char fname[128];
    strftime(fname, sizeof(fname), "memory/trace_%Y%m%d.log", tm);
    FILE *f = fopen(fname, "a");
    if (f) {
        char ts[32];
        strftime(ts, sizeof(ts), "%H:%M:%S", tm);
        fprintf(f, "[%s] %s: %s\n", ts, event, data ? data : "");
        fclose(f);
    }
}
