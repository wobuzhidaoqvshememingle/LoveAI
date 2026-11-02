// chain.c - 三层降级链主控
#include "chain.h"
#include "confidence.h"
#include "local_gguf.h"
#include "cloud_web.h"
#include "../memory/memory.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

// 全局 memory（由 generate_v2.c 初始化）
extern LongTermMemory g_mem;
extern char g_mem_path[];

ChainResult chain_generate(const char *prompt, L1GenerateFn l1_cb) {
    ChainResult r;
    memset(&r, 0, sizeof(r));

    // --- L1: 本地小模型 ---
    char l1_meta[256] = {0};
    char *l1_reply = l1_cb(prompt, l1_meta, sizeof(l1_meta));
    if (l1_reply && *l1_reply) {
        // 评估置信度
        // 注意：这里没有 LoveAIState 指针，简化评估（只看回复本身）
        ConfidenceResult cr = confidence_eval(l1_reply, NULL, 0);
        r.confidence = cr.score;
        strncpy(r.reply, l1_reply, sizeof(r.reply) - 1);
        free(l1_reply);

        fprintf(stderr, "[chain] L1 score=%.2f reason=%s\n", cr.score, cr.reason);

        if (cr.score >= confidence_l1_threshold()) {
            r.level = CHAIN_L1;
            return r;
        }
        // L1 低置信，继续降级
        fprintf(stderr, "[chain] L1 low confidence, trying L2...\n");
    } else {
        fprintf(stderr, "[chain] L1 failed, trying L2...\n");
    }

    // --- L2: 本地 GGUF ---
    if (gguf_available()) {
        char *l2_reply = gguf_generate(prompt);
        if (l2_reply && *l2_reply) {
            // L2 结果简单评估
            ConfidenceResult cr = confidence_eval(l2_reply, NULL, 1);
            if (cr.score >= confidence_l2_threshold()) {
                snprintf(r.reply, sizeof(r.reply), "本地大模型辅助：%s", l2_reply);
                r.level = CHAIN_L2;
                free(l2_reply);
                // 经验回流 L2
                chain_feedback_l2(prompt, l2_reply);
                return r;
            }
            free(l2_reply);
        }
    } else {
        fprintf(stderr, "[chain] L2 unavailable (ollama not running), fallback L1\n");
    }

    // --- L3: 云端兜底 ---
    char *l3_reply = cloud_generate(prompt);
    if (l3_reply && *l3_reply) {
        snprintf(r.reply, sizeof(r.reply), "💡 云端辅助（DeepSeek 网页版）：%s", l3_reply);
        r.level = CHAIN_L3;
        free(l3_reply);
        // 经验回流 L3 → 训练样本 draft
        chain_feedback_l3(prompt, l3_reply);
        return r;
    }

    // --- 全部失败：用 L1 的结果兜底（哪怕置信低） ---
    if (r.reply[0]) {
        r.level = CHAIN_L1;  // 标记为 L1 兜底
        strncpy(r.meta, "L1_low_confidence_fallback", sizeof(r.meta) - 1);
    } else {
        snprintf(r.reply, sizeof(r.reply), "我现在有点乱，你能再说一遍吗？");
        r.level = CHAIN_FAIL;
    }
    return r;
}

void chain_feedback_l2(const char *prompt, const char *reply) {
    // L2 成功 → 写 memory（worked=1）
    extern LongTermMemory g_mem;
    memory_record(&g_mem, 1, prompt, reply);
    fprintf(stderr, "[chain] L2 feedback recorded to memory\n");
}

void chain_feedback_l3(const char *prompt, const char *reply) {
    // L3 → data/training/cloud_rounds.jsonl（用户审核后合入训练集）
    const char *path = getenv("LOVEAI_TRAIN_DIR");
    if (!path) path = "data/training";
    char fpath[1024];
    snprintf(fpath, sizeof(fpath), "%s/cloud_rounds.jsonl", path);
    FILE *f = fopen(fpath, "ab");
    if (!f) return;
    long ts = (long)time(NULL);
    // 简单 JSON 转义
    char p_esc[512], r_esc[1024];
    int j = 0;
    for (const char *p = prompt; *p && j < 500; p++) {
        if (*p == '"' || *p == '\\') { p_esc[j++] = '\\'; p_esc[j++] = *p; }
        else p_esc[j++] = *p;
    }
    p_esc[j] = 0;
    j = 0;
    for (const char *p = reply; *p && j < 1000; p++) {
        if (*p == '"' || *p == '\\') { r_esc[j++] = '\\'; r_esc[j++] = *p; }
        else r_esc[j++] = *p;
    }
    r_esc[j] = 0;
    fprintf(f, "{\"input\":\"%s\",\"output\":\"%s\",\"source\":\"cloud_l3\",\"ts\":%ld,\"reviewed\":false}\n",
            p_esc, r_esc, ts);
    fclose(f);
    fprintf(stderr, "[chain] L3 sample drafted to %s\n", fpath);
}
