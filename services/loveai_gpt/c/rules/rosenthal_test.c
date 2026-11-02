/* rosenthal_test.c - 正面强化引擎自测（落库批次一 / 项目4）
 * 编译：gcc -O2 -std=gnu11 -Wall -I rules -o rosenthal_test.exe rosenthal_test.c rosenthal.c state.c
 * 运行：rosenthal_test.exe（全部 PASS 退出码 0）
 */
#include "rosenthal.h"
#include <stdio.h>
#include <string.h>

static int pass = 0, fail = 0;
#define CHECK(cond, name) do { \
    if (cond) { pass++; printf("  PASS: %s\n", name); } \
    else { fail++; printf("  FAIL: %s\n", name); } \
} while (0)

static int hit_and_positive(const char *in, const char *expect_kw) {
    char out[512];
    int r = rosenthal_rewrite(in, out, sizeof(out));
    return r == 1 && expect_kw && strstr(out, expect_kw) != NULL;
}

int main(void) {
    printf("=== 正面强化引擎 rosenthal_test ===\n\n");
    char out[512];

    /* ---- ① 自我否定 → 具体肯定+成长期待 ---- */
    printf("[规则①] 自我否定\n");
    CHECK(hit_and_positive("我就是不会聊天", "做得不错"), "命中'我就是不会'并含肯定");
    CHECK(hit_and_positive("我总是搞砸", "做得不错"), "命中'我总是搞砸'");
    CHECK(hit_and_positive("我配不上她", "变好了"), "命中'我配不上'");
    CHECK(hit_and_positive("我不行，算了吧", "做到"), "命中'我不行'");
    CHECK(hit_and_positive("我没用", "进步"), "命中'我没用'");

    /* ---- ② 指责 → 期待句 ---- */
    printf("\n[规则②] 指责→期待句\n");
    CHECK(hit_and_positive("你不该这么对我", "下次"), "命中'你不该'含'下次'");
    CHECK(hit_and_positive("你又说错了", "换个思路"), "命中'你又说错'");
    CHECK(hit_and_positive("你怎么又这样", "下次"), "命中'你怎么又'");

    /* ---- ③ 固化标签 → 情境化+可变向 ---- */
    printf("\n[规则③] 固化标签\n");
    CHECK(hit_and_positive("你就是个不会说话的人", "正常"), "命中'你就是'");
    CHECK(hit_and_positive("你永远都这样", "贴标签"), "命中'你永远'");
    CHECK(hit_and_positive("你天生不会聊天", "暂时"), "命中'你天生'");

    /* ---- ④ 负面预判 → 可证伪善意归因 ---- */
    printf("\n[规则④] 伴侣负面预判\n");
    CHECK(hit_and_positive("TA肯定不爱我了", "可能在忙"), "命中'肯定不爱'→善意归因");
    CHECK(hit_and_positive("他肯定讨厌我", "可能在忙"), "命中'肯定讨厌'");
    CHECK(hit_and_positive("他不回我消息", "可能在忙"), "命中'他不回'");
    CHECK(hit_and_positive("她不理我了", "可能在忙"), "命中'她不理'");

    /* ---- ⑥ Golem 防线（最高优先级） ---- */
    printf("\n[规则⑥] Golem 防线\n");
    CHECK(hit_and_positive("我就知道你会这样", "挫败"), "拦截'我就知道你会'");
    CHECK(hit_and_positive("你永远改不了", "小改变"), "拦截'你永远改不了'");
    CHECK(hit_and_positive("你从来都这样", "换个方式"), "拦截'你从来都这样'");
    /* Golem 优先于规则③'你永远'（同词但 kind6 优先） */
    {
        int r = rosenthal_rewrite("你永远改不了", out, sizeof(out));
        CHECK(r == 1 && strstr(out, "小改变") != NULL, "Golem 优先级高于'你永远'标签规则");
    }

    /* ---- 未命中 → 原样拷贝 ---- */
    printf("\n[未命中] 原样拷贝\n");
    CHECK(rosenthal_rewrite("今天天气不错", out, sizeof(out)) == 0, "正常句未改写");
    CHECK(strcmp(out, "今天天气不错") == 0, "原样返回");

    /* ---- ⑤ 频率规则 ---- */
    printf("\n[规则⑤] 频率计数\n");
    rosenthal_track("我就是不会说话");
    rosenthal_track("我就是不会说话");
    LoveAIState s;
    state_init(&s);
    s.emotion_label = EMO_NEUTRAL;
    s.emotion_intensity = 3;
    /* 已有肯定 → 无需再补 */
    CHECK(rosenthal_need_positive(&s) == 0, "本轮已有肯定且情绪中性 → 不需补");
    /* 情绪负值 → 必须补 */
    s.emotion_label = EMO_SAD;
    CHECK(rosenthal_need_positive(&s) == 1, "情绪悲伤 → 需补肯定");
    /* 高强度 → 必须补 */
    s.emotion_label = EMO_NEUTRAL;
    s.emotion_intensity = 8;
    CHECK(rosenthal_need_positive(&s) == 1, "情绪强度≥7 → 需补肯定");
    /* 空状态 → 0 */
    CHECK(rosenthal_need_positive(NULL) == 0, "NULL 状态 → 0");

    printf("\n=== 结果: %d PASS, %d FAIL ===\n", pass, fail);
    return fail > 0 ? 1 : 0;
}
