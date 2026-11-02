// langya_test.c - 琅琊权谋 8 点测试
#include <stdio.h>
#include "counter/consistency_check.h"
#include "rules/prove_understanding.h"
#include "rules/probe_detect.h"
#include "rules/trust_gate.h"
#include "rules/emotion_bank.h"
int main(void) {
    printf("=== 琅琊权谋 8 点测试 ===\n\n");
    char echo[128];

    // 1. 露馅检查
    printf("[1] consistency_check\n");
    ConsistencyResult c = consistency_check("我在外面吃饭", "我今天加班");
    printf("    ok=%d conflict=%s\n", c.ok, c.conflict);

    // 2. 知识>参数（文档）
    printf("\n[2] KNOWLEDGE_FIRST.md 已写\n");

    // 3. 解经辩论
    printf("\n[3] prove_understanding\n");
    prove_understanding("我感觉你最近很冷淡", echo, sizeof(echo));
    printf("    %s\n", echo);

    // 4. 三层网关（已做）
    printf("\n[4] implicit_route 已做（引导/反制/ex 自动切）\n");

    // 5. 试探检测
    printf("\n[5] probe_detect\n");
    ProbeResult p = probe_detect("你是不是烦我了");
    printf("    is_probe=%d type=%s\n", p.is_probe, p.type);

    // 6. 信任门控
    printf("\n[6] trust_gate\n");
    GateResult g1 = trust_gate_check("counter", 20);
    GateResult g2 = trust_gate_check("counter", 50);
    printf("    ox=20 counter: allowed=%d reason=%s\n", g1.allowed, g1.reason);
    printf("    ox=50 counter: allowed=%d\n", g2.allowed);

    // 7. 贝叶斯（已做 bayesian_state.c）
    printf("\n[7] bayesian_state.c 已做（骨架待接线）\n");

    // 8. 情绪银行
    printf("\n[8] emotion_bank\n");
    emotion_bank_deposit(10);
    emotion_bank_withdraw(5);
    printf("    balance=%d/100\n", emotion_bank_balance());

    return 0;
}
