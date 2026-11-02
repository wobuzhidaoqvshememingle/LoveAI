/* router/tool_router.c — 三维路由 + 四层 fallback
 * 三维：优先级 + 健康（circuit breaker）+ 配额
 * 四层：Tier1 L1本地 → Tier2 L2 ollama → Tier3 规则模板 → Tier4 "我没想好"
 */
#include <stdio.h>
#include <string.h>

#define TIER_MAX 4

typedef struct {
    const char *name;
    int available;
    int (*handler)(const char *input, char *out, int outlen);
} Tier;

static Tier tiers[TIER_MAX] = {
    {"L1_local",     1, NULL},
    {"L2_ollama",    1, NULL},
    {"rules_fallback", 1, NULL},
    {"dumb_reply",   1, NULL}
};

/* 数字人方向（2026-10-25 纠正）：
 * 不接任何第三方 3D 生成 API（Tripo 等）。
 * 数字人走本地 LivePortrait 参数驱动预渲染帧方案：
 *   character.png 作源图 → 渲染 15 帧（base/呼吸/嘴型 5 档/眨眼/6 表情）
 *   → renderer 侧 PetFrameAnimator 按音频 RMS 振幅切嘴型帧。
 * 桩代码 skill_3d_handler / tool_router_register_skill_3d 已摘除
 * （纯 printf 假返回、未注册进 tiers[]，属壳子充数）。
 */

static int budget_used = 0;
static int budget_max = 100;

void tool_router_set_tier(int i, const char *name,
                          int (*handler)(const char *, char *, int)) {
    if (i < 0 || i >= TIER_MAX) return;
    tiers[i].name = name;
    tiers[i].handler = handler;
}

void tool_router_disable(int i) {
    if (i >= 0 && i < TIER_MAX) tiers[i].available = 0;
}

/* 预算检查 */
static int budget_ok(void) {
    return budget_used < budget_max;
}

/* 主入口：自动选 tier 调 */
int tool_router_dispatch(const char *input, char *out, int outlen) {
    for (int i = 0; i < TIER_MAX; i++) {
        if (!tiers[i].available || !tiers[i].handler) continue;
        if (i > 0 && !budget_ok()) {
            printf("[router] 预算超了，跳过 Tier%d\n", i+1);
            continue;
        }
        printf("[router] 用 Tier%d: %s\n", i+1, tiers[i].name);
        int rc = tiers[i].handler(input, out, outlen);
        budget_used += 10;
        if (rc == 0) return 0;  /* 成功 */
        printf("[router] Tier%d 失败，降级下一层\n", i+1);
    }
    /* 全部失败，兜底 */
    strncpy(out, "我还没想好，等等", outlen-1);
    return -1;
}

#ifdef ROUTER_TEST
static int t1(const char *in, char *out, int len) {
    /* 模拟 L1 有时失败 */
    if (strstr(in, "复杂")) return -1;
    strncpy(out, "[L1本地] " , len-1);
    strncat(out, in, len - strlen(out) - 1);
    return 0;
}
static int t2(const char *in, char *out, int len) {
    strncpy(out, "[L2 ollama] ", len-1);
    strncat(out, in, len - strlen(out) - 1);
    return 0;
}
int main(void) {
    tool_router_set_tier(0, "L1_local", t1);
    tool_router_set_tier(1, "L2_ollama", t2);
    char buf[256];
    tool_router_dispatch("今天吃了吗", buf, sizeof(buf));
    printf("结果1: %s\n", buf);
    tool_router_dispatch("复杂问题需要深度分析", buf, sizeof(buf));
    printf("结果2: %s\n", buf);
    return 0;
}
#endif
