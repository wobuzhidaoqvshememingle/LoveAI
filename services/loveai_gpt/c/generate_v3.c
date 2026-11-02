// generate_v3.c - LoveAI-GPT v3: 三层降级链入口
// L1 = 本地小模型（rules+skills+memory 流水线）
// L2 = 本地 GGUF (ollama)
// L3 = 云端 DeepSeek 网页版
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <time.h>

#include "tokenizer.h"
#include "model.h"
#include "rules/state.h"
#include "rules/fsm.h"
#include "rules/emotion.h"
#include "rules/attachment.h"
#include "rules/tom.h"
#include "rules/oxytocin.h"
#include "rules/escalate.h"
#include "rules/cwnd.h"
#include "rules/gottman.h"
#include "rules/repair.h"
#include "rules/closing.h"
#include "rules/misc.h"
#include "skills/skills.h"
#include "memory/memory.h"
#include "gateway/chain.h"

// 全局 memory 实例（chain.c 会用）
LongTermMemory g_mem;
char g_mem_path[512];

// ---------- 复制自 generate_v2.c 的工具函数 ----------
static int read_config_int(const char *path, const char *key) {
    FILE *f = fopen(path, "r"); if (!f) return 0;
    char line[1024]; int val = 0; char pattern[256];
    snprintf(pattern, sizeof(pattern), "\"%s\":", key);
    while (fgets(line, sizeof(line), f)) {
        if (strstr(line, pattern)) { sscanf(strchr(line, ':') + 1, "%d", &val); break; }
    }
    fclose(f); return val;
}

static int sample_token(const float *logits, int V, float temp, int top_k, float top_p) {
    float *probs = malloc(V * sizeof(float));
    float max_l = logits[0];
    for (int i = 1; i < V; i++) if (logits[i] > max_l) max_l = logits[i];
    float sum = 0;
    for (int i = 0; i < V; i++) { probs[i] = expf((logits[i] - max_l) / temp); sum += probs[i]; }
    for (int i = 0; i < V; i++) probs[i] /= sum;
    if (top_k > 0 && top_k < V) {
        float *sorted = malloc(V * sizeof(float)); memcpy(sorted, probs, V * sizeof(float));
        for (int k = 0; k < top_k; k++) { int best = k; for (int i = k+1; i < V; i++) if (sorted[i] > sorted[best]) best = i; float t = sorted[k]; sorted[k] = sorted[best]; sorted[best] = t; }
        float th = sorted[top_k - 1]; free(sorted);
        for (int i = 0; i < V; i++) if (probs[i] < th) probs[i] = 0;
    }
    if (top_p < 1.0f) {
        float *sorted = malloc(V * sizeof(float)); int *ia = malloc(V * sizeof(int));
        for (int i = 0; i < V; i++) { sorted[i] = probs[i]; ia[i] = i; }
        for (int i = 0; i < V-1; i++) for (int j = i+1; j < V; j++) if (sorted[j] > sorted[i]) { float tf = sorted[i]; sorted[i] = sorted[j]; sorted[j] = tf; int ti = ia[i]; ia[i] = ia[j]; ia[j] = ti; }
        float cum = 0;
        for (int i = 0; i < V; i++) { cum += sorted[i]; if (cum > top_p) { for (int k = i+1; k < V; k++) probs[ia[k]] = 0; break; } }
        free(sorted); free(ia);
        float s2 = 0; for (int i = 0; i < V; i++) s2 += probs[i];
        if (s2 > 0) for (int i = 0; i < V; i++) probs[i] /= s2;
    }
    float r = (float)rand() / (float)RAND_MAX; float acc = 0; int result = 0;
    for (int i = 0; i < V; i++) { acc += probs[i]; if (r <= acc) { result = i; break; } result = i; }
    free(probs); return result;
}

// ---------- L1 回调：完整 6 步流水线 ----------
static char *l1_generate_cb(const char *prompt, char *out_meta, int meta_sz) {
    // 这些是 L1 资源，用 static 保持跨调用（单线程够用）
    static ModelConfig cfg;
    static BPETokenizer *tok = NULL;
    static GPTModel *model = NULL;
    static LoveAIState st;
    static SkillsRegistry skills;
    static int inited = 0;

    if (!inited) {
        srand((unsigned int)time(NULL));
        const char *model_dir = getenv("LOVEAI_GPT_DIR");
        if (!model_dir) model_dir = "models/loveai_gpt";
        char path[1024];
        snprintf(path, sizeof(path), "%s/config.json", model_dir);
        cfg.vocab_size = read_config_int(path, "vocab_size");
        cfg.block_size = read_config_int(path, "block_size");
        cfg.d_model = read_config_int(path, "d_model");
        cfg.n_layer = read_config_int(path, "n_layer");
        cfg.n_head = read_config_int(path, "n_head");
        snprintf(path, sizeof(path), "%s/vocab.txt", model_dir);
        char mp[1024]; snprintf(mp, sizeof(mp), "%s/merges.txt", model_dir);
        tok = bpe_load(path, mp);
        char wd[1024]; snprintf(wd, sizeof(wd), "%s/weights", model_dir);
        model = model_load(wd, cfg);
        state_init(&st);
        skills_init(&skills); skills_preset(&skills);
        // memory
        const char *mem_dir = getenv("LOVEAI_MEM_DIR");
        if (mem_dir) snprintf(g_mem_path, sizeof(g_mem_path), "%s/memory/log.jsonl", mem_dir);
        else snprintf(g_mem_path, sizeof(g_mem_path), "memory/log.jsonl");
        memory_init(&g_mem, g_mem_path);
        inited = 1;
    }

    uint32_t now = (uint32_t)time(NULL);
    state_on_user_message(&st, prompt, now);
    emotion_update(&st, prompt);
    attachment_update(&st, prompt);
    fsm_update(&st, prompt);
    tom_update(&st, prompt);
    tom_rewrite_when_fine(&st, prompt);
    escalate_update(&st, prompt);
    cwnd_update(&st, prompt, now);
    need_starving_update(&st, prompt);
    novelty_update(&st, prompt);
    reciprocity_update(&st, prompt);
    test_detector_update(&st, prompt);

    snprintf(out_meta, meta_sz, "emotion=%d intent=%d cwnd=%d oxytocin=%d",
             st.emotion_label, st.current_intent, st.cwnd, st.oxytocin_level);

    char *reply = malloc(2048);
    reply[0] = 0;
    int skill_hit = 0;

    // 短路
    if (escalate_breaker_tripped(&st)) { snprintf(reply, 2048, "你先缓缓，我在听"); return reply; }
    char cb[128];
    if (closing_detect(&st, prompt, cb, sizeof(cb))) { snprintf(reply, 2048, "%s", cb); return reply; }
    if (repair_detect(&st, prompt)) {
        const char *rep = skills_lookup(&skills, SKILL_REPAIR, prompt);
        if (rep) { snprintf(reply, 2048, "%s", rep); skill_hit = 1; return reply; }
    }
    // skills
    SkillCategory cat = SKILL_OPENERS;
    if (st.current_intent == INTENT_REASSURE || st.current_intent == INTENT_COMFORT) cat = SKILL_REPAIR;
    else if (st.current_intent == INTENT_FLIRT) cat = SKILL_ESCALATION;
    const char *hit = skills_lookup(&skills, cat, prompt);
    if (hit) { snprintf(reply, 2048, "%s", hit); skill_hit = 1; return reply; }

    // 模型生成
    int ids[1024]; int n = bpe_encode(tok, prompt, ids, 1024);
    int nl_id = -1;
    for (int i = 0; i < tok->vocab_size; i++) if (tok->tokens[i] && strcmp(tok->tokens[i], "\n") == 0) { nl_id = i; break; }
    int cur_cap = n + 60; int *cur = malloc(cur_cap * sizeof(int));
    memcpy(cur, ids, n * sizeof(int)); int cur_len = n;
    int gen[256]; int gn = 0;
    for (int step = 0; step < 40; step++) {
        int T = cur_len > cfg.block_size ? cfg.block_size : cur_len;
        const int *in = cur + (cur_len - T);
        float *lg = model_forward(model, in, T, NULL);
        int nx = sample_token(lg, cfg.vocab_size, 0.8f, 40, 0.9f);
        free(lg); gen[gn++] = nx; cur[cur_len++] = nx;
        if (nx == tok->eos_id) break;
        if (nl_id >= 0 && nx == nl_id) break;
    }
    bpe_decode(tok, gen, gn, reply, 2048);
    free(cur);
    oxytocin_update(&st, prompt, reply);
    return reply;
}

int main(int argc, char **argv) {
    const char *prompt = NULL;
    for (int i = 1; i < argc; i++) {
        if (strcmp(argv[i], "--prompt") == 0 && i+1 < argc) prompt = argv[++i];
    }
    if (!prompt) { fprintf(stderr, "Usage: %s --prompt \"...\"\n", argv[0]); return 1; }

    ChainResult r = chain_generate(prompt, l1_generate_cb);
    fprintf(stderr, "[v3] level=L%d confidence=%.2f meta=%s\n",
            r.level, r.confidence, r.meta);
    printf("%s\n", r.reply);
    return 0;
}
