/* rules/rules_dispatch.c — P0 规则统一调度（飞夺泸定桥突破口）
 * 一条消息进来，过一遍 P0 12 个规则，把命中的全部输出
 * 落库批次一/项目4：注册 rosenthal 正面强化引擎（回复生成后话术改写阶段）
 */
#include <stdio.h>
#include <string.h>
#include "rosenthal.h"

/* 前置声明各规则模块的接口（桩函数，实际编译时链真实实现） */
int fsm_feed(const char *m) { printf("    fsm: %s\n", m); return 0; }
int cwnd_tick(void) { printf("    cwnd tick\n"); return 0; }
int risk_check(const char *m) { printf("    risk: %s\n", m); return 0; }
int bayes_feed(const char *m) { printf("    bayes: %s\n", m); return 0; }
int global_opt_feed(const char *m) { printf("    globopt: %s\n", m); return 0; }
int reopen_check(const char *m) { printf("    reopen: %s\n", m); return 0; }
int meetup_check(void) { printf("    meetup\n"); return 0; }
int consistency_promised(void) { printf("    consistency\n"); return 0; }
int ev_rank_top(void) { printf("    ev_rank\n"); return 0; }
int pitfalls_run(void) { printf("    pitfalls\n"); return 0; }

/* 落库批次一/项目4：正面强化引擎（罗森塔尔效应）挂接点。
 * 回复生成后话术改写阶段：把 AI 草稿回复过一次正面改写。
 * 命中返回改写文本，未命中保持原样（本调度层打印改写结果示意）。 */
int rosenthal_dispatch(const char *m) {
    char out[1024];
    if (rosenthal_rewrite(m, out, sizeof(out))) {
        printf("    rosenthal: '%s' → '%s'\n", m, out);
    } else {
        printf("    rosenthal: 无命中（保持原样）\n");
    }
    return 0;
}

typedef struct {
    const char *name;
    int (*fn)(const char *);
} Rule;

/* 不带参的规则 */
typedef struct {
    const char *name;
    int (*fn)(void);
} RuleNoArg;

static Rule rules_with_msg[] = {
    {"fsm",             fsm_feed},
    {"risk_check",      risk_check},
    {"bayes",           bayes_feed},
    {"global_opt",      global_opt_feed},
    {"reopen",          reopen_check},
    {"rosenthal",       rosenthal_dispatch},
    {NULL, NULL}
};

static RuleNoArg rules_no_msg[] = {
    {"cwnd",            cwnd_tick},
    {"meetup",          meetup_check},
    {"consistency",     consistency_promised},
    {"ev_rank",         ev_rank_top},
    {"pitfalls",        pitfalls_run},
    {NULL, NULL}
};

/* 主入口：对方消息进来，过所有规则 */
void rules_dispatch(const char *msg) {
    printf("=== rules_dispatch: 处理 '%s' ===\n", msg);
    for (int i = 0; rules_with_msg[i].name; i++) {
        printf("  [%s] 跑...\n", rules_with_msg[i].name);
        rules_with_msg[i].fn(msg);
    }
    for (int i = 0; rules_no_msg[i].name; i++) {
        printf("  [%s] 跑...\n", rules_no_msg[i].name);
        rules_no_msg[i].fn();
    }
    printf("=== dispatch 完成 ===\n");
}

#ifdef DISPATCH_TEST
int main(void) {
    rules_dispatch("今天好热啊");
    return 0;
}
#endif
