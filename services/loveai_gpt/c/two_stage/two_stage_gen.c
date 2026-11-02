// two_stage_gen.c - 两阶段生成骨架
#include "two_stage_gen.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <time.h>

static int g_loaded = 0;
static int g_vocab_size = 6000;

int two_stage_load_index(const char *path) {
    FILE *f = fopen(path, "rb");
    if (!f) { g_loaded = 0; return 0; }
    fclose(f);
    g_loaded = 1;
    return 1;
}

int candidate_lookup(int last_token, int cand_ids[30]) {
    // 占位：实际从 bigram_index.bin hash 查表
    // 返回 30 个候选（这里用 last_token 派生确定性候选）
    for (int i = 0; i < 30; i++) cand_ids[i] = (last_token * 7 + i * 13) % g_vocab_size;
    return 30;
}

int rerank_pick(const float *logits, int n) {
    int best = 0; float v = logits[0];
    for (int i = 1; i < n; i++) if (logits[i] > v) { v = logits[i]; best = i; }
    return best;
}

void two_stage_benchmark(char *buf, int bufsz) {
    // 模拟：直接 softmax 6000 词表 vs 两阶段 top30
    int steps = 100;
    clock_t t0 = clock();
    for (int s = 0; s < steps; s++) {
        // 直接 softmax: 6000 个 exp + sum
        float sum = 0;
        for (int i = 0; i < g_vocab_size; i++) sum += expf(-(float)i / 100.0f);
        (void)sum;
    }
    double ms_direct = (double)(clock() - t0) / CLOCKS_PER_SEC * 1000.0 / steps;

    t0 = clock();
    for (int s = 0; s < steps; s++) {
        int cand[30]; candidate_lookup(s, cand);
        float sum = 0;
        for (int i = 0; i < 30; i++) sum += expf(-(float)i / 100.0f);
        (void)sum;
    }
    double ms_2stage = (double)(clock() - t0) / CLOCKS_PER_SEC * 1000.0 / steps;

    snprintf(buf, bufsz,
        "两阶段 vs 直接softmax: 直接=%.2f ms/step, 两阶段=%.2f ms/step, 加速≈%.1fx",
        ms_direct, ms_2stage, ms_direct / (ms_2stage > 0 ? ms_2stage : 0.001));
}
