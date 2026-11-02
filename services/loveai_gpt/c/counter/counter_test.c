// counter_test.c - 反制线自动判断+自动切换 4 场景自测
#include <stdio.h>
#include <string.h>
#include "counter.h"

static int pass = 0, fail = 0;
#define CHECK(cond, name) do { \
    if (cond) { pass++; printf("  PASS: %s\n", name); } \
    else { fail++; printf("  FAIL: %s\n", name); } \
} while (0)

int main(void) {
    char wbuf[512];

    printf("=== 反制线（自动判断+自动切换）4 场景自测 ===\n\n");

    // 场景 a：正常聊天 → 走引导线，无警告无反制
    printf("[a] 正常聊天\n");
    PartnerReport r1 = analyze_partner("你今天吃了吗？周末一起去看电影吧");
    CHECK(r1.use_counter == 0, "正常聊天 → 不切反制线");
    risk_warning(&r1, wbuf, sizeof(wbuf));
    CHECK(wbuf[0] == 0, "正常时不弹警告");
    CHECK(counter_lookup(&r1) == NULL, "正常时无反制建议（走引导线）");

    // 场景 b：忽冷忽热 → 自动切反制线，弹三条警告+建议
    printf("\n[b] 忽冷忽热\n");
    PartnerReport r2 = analyze_partner("他忽冷忽热，有时秒回有时消失两天");
    CHECK(r2.use_counter == 1, "忽冷忽热 → 自动切反制线");
    risk_warning(&r2, wbuf, sizeof(wbuf));
    CHECK(strstr(wbuf, "忽冷忽热") != NULL, "警告1含具体特征'忽冷忽热'");
    CHECK(strstr(wbuf, "深度心理应对") != NULL, "警告2含'深度心理应对'");
    CHECK(strstr(wbuf, "真心对你") != NULL, "警告3含'真心对你'");
    printf("  警告:\n%s", wbuf);
    const char *adv2 = counter_lookup(&r2);
    CHECK(adv2 && strstr(adv2, "冷却应对") != NULL, "返回冷却应对建议");
    CHECK(adv2 && strstr(adv2, "反噬") != NULL, "建议带反噬标注");
    counter_record(&r2, adv2);
    printf("  建议: %s\n", adv2);

    // 场景 c：养鱼/玩套路 → 同样自动切+警告+建议
    printf("\n[c] 养鱼/玩套路\n");
    PartnerReport r3 = analyze_partner("他不拒绝也不主动，只在无聊时找我，像在养鱼");
    CHECK(r3.use_counter == 1, "养鱼 → 自动切反制线");
    risk_warning(&r3, wbuf, sizeof(wbuf));
    CHECK(strstr(wbuf, "养鱼") != NULL, "警告含具体特征'养鱼'");
    const char *adv3 = counter_lookup(&r3);
    CHECK(adv3 && strstr(adv3, "不做备选") != NULL, "返回不接盘话术");
    counter_record(&r3, adv3);
    printf("  建议: %s\n", adv3);

    // 场景 d：记录写入 counter_log.jsonl
    printf("\n[d] 记录写入\n");
    FILE *f = fopen("counter_log.jsonl", "rb");
    if (f) {
        int n = 0; char line[512];
        while (fgets(line, sizeof(line), f)) n++;
        fclose(f);
        CHECK(n >= 2, "counter_log.jsonl 至少 2 条记录");
        printf("  日志行数: %d\n", n);
    } else {
        CHECK(0, "counter_log.jsonl 可写");
    }

    printf("\n=== 结果: %d PASS, %d FAIL ===\n", pass, fail);
    return fail > 0 ? 1 : 0;
}
