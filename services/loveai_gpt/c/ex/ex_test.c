// ex_test.c - ex_module 5 场景自测
#include <stdio.h>
#include <string.h>
#include "ex_recovery.h"

static int pass = 0, fail = 0;
#define CHECK(c, n) do { if(c){pass++;printf("  PASS: %s\n",n);}else{fail++;printf("  FAIL: %s\n",n);} } while(0)

int main(void) {
    char buf[512];

    printf("=== ex_module 5 场景自测 ===\n\n");

    // a. 刚分手 → EX_ACUTE
    printf("[a] 刚分手\n");
    ExStage s1 = EX_ACUTE;
    ex_stage_advice(s1, 0, buf, sizeof(buf));
    CHECK(strstr(buf, "稳住自己") != NULL, "急性期建议'稳住自己'");
    printf("  %s\n", buf);

    // b. 断联7天 → NO_CONTACT
    printf("\n[b] 断联7天\n");
    ExStage s2 = ex_advance(EX_ACUTE, 7, 0);
    CHECK(s2 == EX_NO_CONTACT, "断联7天→NO_CONTACT");
    no_contact_timer(7, buf, sizeof(buf));
    CHECK(strstr(buf, "已断联 7 天") != NULL, "断联计时输出");
    printf("  %s\n", buf);

    // c. 前任发"在吗" → signal_score
    printf("\n[c] 前任发'在吗'\n");
    int sc = signal_score("在吗？最近怎么样？", buf, sizeof(buf));
    CHECK(sc > 0, "正向消息打分>0");
    printf("  %s\n", buf);

    // d. 前任说"我有新对象了" → 红旗/负向
    printf("\n[d] 前任说有新对象\n");
    sc = signal_score("我有新对象了，别再联系我", buf, sizeof(buf));
    CHECK(sc <= -5, "新对象+划界打分<=-5");
    printf("  %s\n", buf);
    int rf = red_flag_check("你敢找别人我打死你", buf, sizeof(buf));
    CHECK(rf == 1, "暴力威胁→红旗触发");
    printf("  %s\n", buf);

    // e. readiness_quiz
    printf("\n[e] 复合准备度量表\n");
    int answers_done[15] = {1,1,1,1,1,1,1,1,1,1,1,1,1,1,1};  // 全做到
    int answers_low[15]  = {0,0,0,0,0,0,0,0,0,0,0,0,0,0,0};  // 全没做到
    int hi = readiness_quiz(answers_done, buf, sizeof(buf));
    int lo = readiness_quiz(answers_low, buf, sizeof(buf));
    CHECK(hi >= 23, "全做到→准备度>=23");
    CHECK(lo < 16, "全没做到→准备度<16");
    printf("  高分: %d | 低分: %d\n", hi, lo);

    printf("\n=== 结果: %d PASS, %d FAIL ===\n", pass, fail);
    return fail > 0 ? 1 : 0;
}
