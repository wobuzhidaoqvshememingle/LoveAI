// generate_v4.c - v4: 懒启动 + 两阶段 + ex 路由 + v3 三层降级链 + langya 真接线
#define main v3_main
#include "generate_v3.c"
#undef main

#include "lazy/lazy_loader.h"
#include "two_stage/two_stage_gen.h"
#include "ex/ex_recovery.h"

// === langya 真接线（real_logic.c）===
int real_probe_detect(const char*, char*, int);
void real_grice(const char*, char*, char*, int);
void real_pragmatic(const char*, const char*, char*, int);
int real_consistency(const char*, const char*);
int real_preflight(const char*, const char*, char*, int);
void real_bank_deposit(int);
int real_bank_get(void);
// implied_meaning / implicit_route / trust_gate
typedef struct { int sentiment; char violation[64]; char implied[128]; } ImpliedReport;
ImpliedReport implied_meaning_analyze(const char *msg);
typedef struct { char line[16]; double confidence; char reason[128]; } RouteDecision;
RouteDecision implicit_route_decide(const char *msg);
typedef struct { int allowed; char reason[128]; } GateResult;
GateResult trust_gate_check(const char *feat, int ox);

static void run_ex_demo(void) {
    char buf[512];
    printf("=== ex_module demo (3 场景) ===\n");
    // 场景1: 刚分手
    ExStage s = EX_ACUTE;
    ex_stage_advice(s, 0, buf, sizeof(buf));
    printf("[1] 急性期: %s\n", buf);
    // 场景2: 断联7天，前任发"在吗"
    s = ex_advance(EX_ACUTE, 7, 0);
    ex_stage_advice(s, 7, buf, sizeof(buf));
    printf("[2] %s: %s\n", ex_stage_name(s), buf);
    signal_score("在吗？最近怎么样？", buf, sizeof(buf));
    printf("    信号打分: %s\n", buf);
    // 场景3: 前任说有新对象
    red_flag_check("你敢找别人我打死你", buf, sizeof(buf));
    printf("[3] 红旗: %s\n", buf);
}

int main(int argc, char **argv) {
    clock_t t0 = clock();

    // 懒启动初始化
    lazy_init();
    char lz[256]; lazy_status(lz, sizeof(lz));
    fprintf(stderr, "[lazy] %s\n", lz);

    // 两阶段 benchmark
    char ts[256]; two_stage_benchmark(ts, sizeof(ts));
    fprintf(stderr, "[two_stage] %s\n", ts);

    // ex 路由
    int is_ex = 0; const char *prompt = NULL;
    for (int i = 1; i < argc; i++) {
        if (strcmp(argv[i], "--scene") == 0 && i+1 < argc && strcmp(argv[i+1], "ex") == 0) { is_ex = 1; i++; }
        else if (strcmp(argv[i], "--prompt") == 0 && i+1 < argc) prompt = argv[++i];
    }

    double cold_ms = (double)(clock() - t0) / CLOCKS_PER_SEC * 1000.0;
    fprintf(stderr, "[v4] cold start = %.1f ms\n", cold_ms);

    if (is_ex) { run_ex_demo(); return 0; }

    if (!prompt) { fprintf(stderr, "Usage: %s [--scene ex] | --prompt \"...\"\n", argv[0]); return 1; }

    // === langya 真接线：输入后立即分析 ===
    char lbuf1[128], lbuf2[128];
    int is_probe = real_probe_detect(prompt, lbuf1, sizeof(lbuf1));
    fprintf(stderr, "[langya] probe_detect: is_probe=%d type=%s\n", is_probe, lbuf1);
    real_grice(prompt, lbuf1, lbuf2, sizeof(lbuf1));
    fprintf(stderr, "[langya] grice: maxim=%s implied=%s\n", lbuf1, lbuf2);
    real_pragmatic(prompt, "普通对话", lbuf1, sizeof(lbuf1));
    fprintf(stderr, "[langya] pragmatic: %s\n", lbuf1);
    // implied_meaning
    ImpliedReport imp = implied_meaning_analyze(prompt);
    fprintf(stderr, "[langya] implied_meaning: sentiment=%d violation=%s implied=%s\n",
        imp.sentiment, imp.violation, imp.implied);
    // implicit_route
    RouteDecision rt = implicit_route_decide(prompt);
    fprintf(stderr, "[langya] implicit_route: line=%s conf=%.2f\n", rt.line, rt.confidence);
    // trust_gate
    GateResult g = trust_gate_check(rt.line, 50);
    fprintf(stderr, "[langya] trust_gate: allowed=%d reason=%s\n", g.allowed, g.reason);

    ChainResult r = chain_generate(prompt, l1_generate_cb);
    fprintf(stderr, "[v4] level=L%d confidence=%.2f meta=%s\n", r.level, r.confidence, r.meta);

    // === langya 真接线：输出前露馅检查 ===
    char issues[256];
    int ok = real_preflight(r.reply, "", issues, sizeof(issues));
    fprintf(stderr, "[langya] preflight: ok=%d issues=%s\n", ok, issues);
    real_bank_deposit(1);
    fprintf(stderr, "[langya] emotion_bank: balance=%d/100\n", real_bank_get());

    printf("%s\n", r.reply);
    return 0;
}
