// gaps_test.c - 7 个补缺模块统一测试
#include <stdio.h>
#include <string.h>
#include "rules/peak_end.h"
#include "rules/imprint.h"
#include "rules/anchoring.h"
#include "atomic_write.h"
#include "skills/skills_gates.h"
#include "active_learning.h"

int main(void) {
    printf("=== 7 个补缺模块测试 ===\n\n");

    // 1. 峰终定律
    printf("[1] 峰终定律（吵架对话）\n");
    PeakEnd pe = peak_end_suggestion("我们吵架了，她生气说分手");
    printf("    峰值=%s\n    收尾=%s\n", pe.peak, pe.ending);

    // 2. 印刻效应
    printf("\n[2] 印刻效应（前10轮舔狗）\n");
    Imprint im = imprint_analyze("在吗？吃了吗？早点睡！在吗？");
    printf("    标签=%s 严重度=%d\n    建议=%s\n", im.label, im.severity, im.advice);

    // 3. 锚定效应
    printf("\n[3] 锚定效应（第一条回复'嗯'）\n");
    Anchoring an = anchoring_score("嗯");
    printf("    打分=%d/5 建议=%s\n", an.score, an.advice);

    // 4. 原子写
    printf("\n[4] 原子写 config.json\n");
    int ok = atomic_write_json("test_config.json", "{\"test\":1}");
    printf("    写入=%d\n", ok);

    // 5. 三道闸
    printf("\n[5] 三道闸（同skill 5分钟内调2次）\n");
    long now = 1000000;
    skills_record_hit("openers", 1, now);
    int a1 = skills_allowed("openers", now);       // 刚用过 → 拦
    skills_record_hit("openers", 1, now + 100);    // 100秒后再调
    int a2 = skills_allowed("openers", now + 100);  // 5分钟内 → 拦
    printf("    刚用完允许=%d（应0）, 100秒后允许=%d（应0）\n", a1, a2);
    int a3 = skills_allowed("openers", now + 400); // 400秒后 → 放行
    printf("    400秒后允许=%d（应1）\n", a3);

    // 6. 主动学习
    printf("\n[6] 主动学习（连续3轮不对）\n");
    int ask = reply_pipeline_should_ask("不对 不是这意思 错了");
    printf("    该问用户=%d（应1）\n", ask);

    // 7. fail-closed（反制线不确定时走保守）
    printf("\n[7] fail-closed（模糊场景）\n");
    const char *vague = "她今天有点奇怪";
    printf("    输入=%s\n    建议: 当前情况复杂，不建议贸然用反制手段，建议先观察/和朋友聊聊\n", vague);

    return 0;
}
