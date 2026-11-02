/* attachment_affection_test.c - 好感度六段自测（落库批次一 / 项目10）
 * 编译：gcc -O2 -std=gnu11 -Wall -I rules -o attachment_affection_test.exe
 *       attachment_affection_test.c attachment.c state.c
 * 运行：attachment_affection_test.exe（全部 PASS 退出码 0）
 */
#include "attachment.h"
#include <stdio.h>
#include <string.h>

static int pass = 0, fail = 0;
#define CHECK(cond, name) do { \
    if (cond) { pass++; printf("  PASS: %s\n", name); } \
    else { fail++; printf("  FAIL: %s\n", name); } \
} while (0)

int main(void) {
    printf("=== 好感度六段 attachment_affection_test ===\n\n");

    /* ---- 1) 六段边界归段 ---- */
    printf("[1] 六段边界\n");
    CHECK(affection_stage(0) == AFF_STRANGER, "0 → 陌生");
    CHECK(affection_stage(27) == AFF_STRANGER, "27 → 陌生");
    CHECK(affection_stage(28) == AFF_FAMILIAR, "28 → 眼熟");
    CHECK(affection_stage(149) == AFF_FAMILIAR, "149 → 眼熟");
    CHECK(affection_stage(150) == AFF_ACQUAINT, "150 → 熟人");
    CHECK(affection_stage(399) == AFF_ACQUAINT, "399 → 熟人");
    CHECK(affection_stage(400) == AFF_CLOSE, "400 → 亲近");
    CHECK(affection_stage(699) == AFF_CLOSE, "699 → 亲近");
    CHECK(affection_stage(700) == AFF_SOULMATE, "700 → 挚友");
    CHECK(affection_stage(899) == AFF_SOULMATE, "899 → 挚友");
    CHECK(affection_stage(900) == AFF_INTIMATE, "900 → 密友");
    CHECK(affection_stage(1000) == AFF_INTIMATE, "1000 → 密友");
    CHECK(affection_stage(-5) == AFF_STRANGER, "负数 → 陌生");
    CHECK(affection_stage(5000) == AFF_INTIMATE, "越界 → 密友");

    /* ---- 2) 搭话概率单调递增 ---- */
    printf("\n[2] 搭话概率\n");
    CHECK(affection_talk_prob(0) < affection_talk_prob(28), "陌生 < 眼熟");
    CHECK(affection_talk_prob(150) < affection_talk_prob(400), "熟人 < 亲近");
    CHECK(affection_talk_prob(700) < affection_talk_prob(900), "挚友 < 密友");
    CHECK(affection_talk_prob(0) >= 0.0f && affection_talk_prob(1000) <= 1.0f,
          "概率域 [0,1]");
    CHECK(affection_talk_prob(1000) > affection_talk_prob(0), "端点 密友>陌生");

    /* ---- 3) 模板权重 ---- */
    printf("\n[3] 话术模板权重\n");
    CHECK(affection_template_weight(900) > affection_template_weight(0),
          "密友权重 > 陌生权重");
    CHECK(affection_template_weight(400) >= affection_template_weight(150),
          "亲近权重 ≥ 熟人权重");

    /* ---- 4) update 夹逼 ---- */
    printf("\n[4] affection_update 夹逼\n");
    LoveAIState s;
    state_init(&s);
    CHECK(s.affection_score == 0, "state_init 后好感度=0");
    CHECK(affection_update(&s, 50) == 50, "+50 → 50");
    CHECK(affection_update(&s, -20) == 30, "-20 → 30");
    CHECK(affection_update(&s, 10000) == 1000, "上溢夹到 1000");
    CHECK(affection_update(&s, -10000) == 0, "下溢夹到 0");

    /* ---- 5) decay 慢衰减 ---- */
    printf("\n[5] affection_decay 慢衰减\n");
    state_init(&s);
    s.affection_score = 100;
    CHECK(affection_decay(&s, 29) == 100, "29 天无互动不减");
    CHECK(affection_decay(&s, 60) == 98, "60 天 -2（每30天-1）");
    s.affection_score = 1;
    CHECK(affection_decay(&s, 100) == 0, "衰减不低于 0");

    /* ---- 6) 现有 attachment 行为回归 ---- */
    printf("\n[6] 现有 attachment 回归\n");
    state_init(&s);
    attachment_update(&s, "你是不是不爱我了");
    attachment_update(&s, "你是不是烦我了");
    attachment_infer(&s);
    CHECK(s.attachment_style == ATTACH_ANXIOUS, "仍能推断焦虑型");
    CHECK(attachment_check_reply(&s, "你想多了") == 0, "仍拦截'你想多了'");
    CHECK(attachment_check_reply(&s, "我在的，怎么了") == 1, "仍允许正常回复");
    state_init(&s);
    attachment_update(&s, "别管我");
    attachment_infer(&s);
    CHECK(s.attachment_style == ATTACH_AVOIDANT, "仍能推断回避型");
    CHECK(attachment_check_reply(&s, "这是一段非常非常非常非常非常非常非常非常非常非常非常非常长的回复超过四十个字了用来测试长度限制是否生效") == 0,
          "仍拦截回避型长回复");

    printf("\n=== 结果: %d PASS, %d FAIL ===\n", pass, fail);
    return fail > 0 ? 1 : 0;
}
