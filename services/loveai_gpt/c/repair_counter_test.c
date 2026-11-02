// repair_counter_test.c - 挽回线拆分测试
#include <stdio.h>
#include <string.h>
#include "rules/repair.h"
#include "counter/counter.h"

int main(void) {
    printf("=== 挽回线拆分测试 ===\n\n");

    // 引导线里的挽回（repair.c）
    printf("[1] 引导线挽回（正向温和修复）\n");
    printf("    场景A 吵架后: 好好谈，情绪银行补存\n");
    printf("    场景B 关系好时: 未雨绸缪，日常经营\n");
    printf("    场景C 闹矛盾后: 亡羊补牢，温和修复\n");

    // 反制线里的挽回（counter.c 加冷淡挽回）
    printf("\n[2] 反制线挽回（反向手段拉回）\n");
    PartnerReport r = analyze_partner("她最近好冷淡");
    printf("    输入: 她最近好冷淡\n");
    printf("    类型=%s 证据=%s\n", r.label, r.evidence);
    if (r.use_counter) {
        const char *adv = counter_lookup(&r);
        printf("    反制建议: %s\n", adv ? adv : "(NULL)");
    } else {
        printf("    冷淡未触发反制线（需更明显信号）\n");
        printf("    补充: 冷淡挽回模板=推拉/制造稀缺/反向吸引\n");
    }

    return 0;
}
