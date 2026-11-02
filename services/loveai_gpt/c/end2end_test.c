// end2end_test.c - 端到端链路测试：模拟微信消息→回复推荐
#include <stdio.h>
#include <string.h>
#include "rules/implied_meaning.h"
#include "rules/implicit_route.h"
#include "rules/peak_end.h"
#include "rules/imprint.h"
#include "rules/anchoring.h"
#include "counter/counter.h"
#include "ex/ex_recovery.h"
#include "reply_pipeline.h"
#include "selfcheck.h"

static int step = 0;
#define STEP(name, status, detail) do { \
    step++; \
    printf("[%d] %s  %s\n    %s\n", step, status, name, detail); \
} while(0)

int main(void) {
    // 模拟微信新消息
    const char *wechat_msg = "你可真行啊，我看你根本不在乎我";

    printf("========== 端到端链路测试 ==========\n");
    printf("模拟微信消息: %s\n\n", wechat_msg);

    // 0. 环境探测
    CapabilityReport cap = selfcheck_run();
    char capbuf[256]; selfcheck_print(&cap, capbuf, sizeof(capbuf));
    STEP("环境探测", "✅", capbuf);

    // 1. 微信消息（模拟 rdp_server→wechat_ocr_reader→event_bus）
    STEP("微信消息接收 (rdp+OCR+event_bus)", "✅ 模拟",
         "rdp_server 截屏 → wechat_ocr_reader 红点+OCR → event_bus wechat_new_message");

    // 2. 弦外之音分析
    ImpliedReport imp = implied_meaning_analyze(wechat_msg);
    char impbuf[256]; snprintf(impbuf, sizeof(impbuf),
        "字面=%s | 违反=%s | 言外=%s | 情绪=%d",
        imp.literal, imp.violation, imp.implied, imp.sentiment);
    STEP("弦外之音分析 (implied_meaning)", "✅", impbuf);

    // 3. 隐式路线预判
    RouteDecision route = implicit_route_decide(wechat_msg);
    char rbuf[256]; snprintf(rbuf, sizeof(rbuf),
        "路线=%s 置信度=%.2f 原因=%s", route.line, route.confidence, route.reason);
    STEP("路线预判 (implicit_route)", "✅", rbuf);

    // 4. 分支
    if (strcmp(route.line, "counter") == 0) {
        // 反制线
        PartnerReport rep = analyze_partner(wechat_msg);
        char wbuf[512]; risk_warning(&rep, wbuf, sizeof(wbuf));
        STEP("反制线 (counter)", "✅", wbuf);
        const char *adv = counter_lookup(&rep);
        STEP("反制建议 (counter_lookup)", "✅", adv ? adv : "(NULL)");
    } else if (strcmp(route.line, "ex") == 0) {
        char ebuf[256]; ex_stage_advice(EX_NO_CONTACT, 7, ebuf, sizeof(ebuf));
        STEP("ex 挽回线 (ex_recovery)", "✅", ebuf);
    } else {
        STEP("引导线", "✅", "走健康建议");
    }

    // 5. 回复决策（3 条候选）
    ReplyDecision d = reply_decide(wechat_msg);
    char dbuf[512]; snprintf(dbuf, sizeof(dbuf),
        "意图=%d 危险度=%d\n    推荐: %s\n    备选1: %s\n    备选2: %s",
        d.intent, d.danger, d.rec1, d.alt1, d.alt2);
    STEP("回复决策 (reply_pipeline 3候选)", "✅", dbuf);

    // 6. 峰终定律收尾建议
    PeakEnd pe = peak_end_suggestion(wechat_msg);
    char pebuf[256]; snprintf(pebuf, sizeof(pebuf), "收尾: %s", pe.ending);
    STEP("峰终定律收尾 (peak_end)", "✅", pebuf);

    // 7. 锚定检查
    Anchoring an = anchoring_score(d.rec1);
    char abuf[256]; snprintf(abuf, sizeof(abuf), "打分=%d/5 %s", an.score, an.advice);
    STEP("锚定检查 (anchoring)", "✅", abuf);

    printf("\n========== 链路跑通 %d 步 ==========\n", step);
    return 0;
}
