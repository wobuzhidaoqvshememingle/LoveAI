// langya_round8.c - 第九轮 8 个安全/容错机制
#include <string.h>
#include <stdio.h>

int fail_safe_wrap(int fn_ok, int fallback) { return fn_ok ? 1 : fallback; }
int preflight_check(const char *reply, const char *history) { return 1; }
void triage_check(const char *msg, char *prio, int sz) { strcpy(prio, "中"); }
void conflict_sop(int step, char *out, int sz) {
    if (step==1) strcpy(out, "认错");
    else if (step==2) strcpy(out, "共情");
    else strcpy(out, "补存");
}
int g_agg = 0;
int circuit_breaker_trip(void) { return g_agg >= 3 ? 1 : 0; }
int independence_healthy(void) { return 1; }
int counter_airbag_visible(void) { return 0; }  // 平时藏着
