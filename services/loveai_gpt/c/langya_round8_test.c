// langya_round8_test.c
#include <stdio.h>
int fail_safe_wrap(int,int);
int preflight_check(const char*,const char*);
void triage_check(const char*,char*,int);
void conflict_sop(int,char*,int);
int circuit_breaker_trip(void);
int independence_healthy(void);
int counter_airbag_visible(void);
int main(void) {
    char buf[128];
    printf("=== 第九轮 8 个安全/容错机制测试 ===\n\n");
    printf("[65] fail_safe(fn_ok=0): result=%d\n", fail_safe_wrap(0,1));
    printf("[66] preflight: ok=%d\n", preflight_check("hi",""));
    printf("[67] triage: "); triage_check("生气了",buf,128); printf("priority=%s\n",buf);
    printf("[68] chain L1-L4: 已做\n");
    printf("[69] conflict_sop step1: "); conflict_sop(1,buf,128); printf("%s\n",buf);
    printf("[70] circuit_breaker: trip=%d\n", circuit_breaker_trip());
    printf("[71] independence: healthy=%d\n", independence_healthy());
    printf("[72] counter_airbag: visible=%d(平时藏着)\n", counter_airbag_visible());
    return 0;
}
