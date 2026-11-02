// generate_v2.c - LoveAI-GPT v2: 集成 P0 rules + skills + memory + 排雷
// 流水线: 用户输入 → emotion/attachment/fsm/tom/escalate → skills/memory 召回
//       → dialogue 模型生成 → 排雷(attachment/gottman/face_threat) → 输出
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <time.h>

#include "tokenizer.h"
#include "model.h"

// rules/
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
// skills/
#include "skills/skills.h"
// memory/
#include "memory/memory.h"

// ---------- 复制自 generate.c 的工具函数 ----------
static int read_config_int(const char *path, const char *key) {
    FILE *f = fopen(path, "r");
    if (!f) return 0;
    char line[1024];
    int val = 0;
    char pattern[256];
    snprintf(pattern, sizeof(pattern), "\"%s\":", key);
    while (fgets(line, sizeof(line), f)) {
        if (strstr(line, pattern)) {
            sscanf(strchr(line, ':') + 1, "%d", &val);
            break;
        }
    }
    fclose(f);
    return val;
}

static int sample_token(const float *logits, int V, float temp, int top_k, float top_p) {
    float *probs = malloc(V * sizeof(float));
    float max_l = logits[0];
    for (int i = 1; i < V; i++) if (logits[i] > max_l) max_l = logits[i];
    float sum = 0;
    for (int i = 0; i < V; i++) {
        probs[i] = expf((logits[i] - max_l) / temp);
        sum += probs[i];
    }
    for (int i = 0; i < V; i++) probs[i] /= sum;
    if (top_k > 0 && top_k < V) {
        float *sorted = malloc(V * sizeof(float));
        memcpy(sorted, probs, V * sizeof(float));
        for (int k = 0; k < top_k; k++) {
            int best = k;
            for (int i = k+1; i < V; i++) if (sorted[i] > sorted[best]) best = i;
            float tmp = sorted[k]; sorted[k] = sorted[best]; sorted[best] = tmp;
        }
        float threshold = sorted[top_k - 1];
        free(sorted);
        for (int i = 0; i < V; i++) if (probs[i] < threshold) probs[i] = 0;
    }
    if (top_p < 1.0f) {
        float *sorted = malloc(V * sizeof(float));
        int *idx_arr = malloc(V * sizeof(int));
        for (int i = 0; i < V; i++) { sorted[i] = probs[i]; idx_arr[i] = i; }
        for (int i = 0; i < V-1; i++)
            for (int j = i+1; j < V; j++)
                if (sorted[j] > sorted[i]) {
                    float tf = sorted[i]; sorted[i] = sorted[j]; sorted[j] = tf;
                    int ti = idx_arr[i]; idx_arr[i] = idx_arr[j]; idx_arr[j] = ti;
                }
        float cum = 0;
        for (int i = 0; i < V; i++) {
            cum += sorted[i];
            if (cum > top_p) { for (int k = i+1; k < V; k++) probs[idx_arr[k]] = 0; break; }
        }
        free(sorted); free(idx_arr);
        float s2 = 0;
        for (int i = 0; i < V; i++) s2 += probs[i];
        if (s2 > 0) for (int i = 0; i < V; i++) probs[i] /= s2;
    }
    float r = (float)rand() / (float)RAND_MAX;
    float acc = 0;
    int result = 0;
    for (int i = 0; i < V; i++) {
        acc += probs[i];
        if (r <= acc) { result = i; break; }
        result = i;
    }
    free(probs);
    return result;
}

// ---------- 排雷：对当前用户人格合不合适 ----------
static const char *mine_check_reply(LoveAIState *st, const char *reply) {
    if (!gottman_check_reply(st, reply)) return "[mine:gottman]";
    if (!attachment_check_reply(st, reply)) return "[mine:attachment]";
    if (!face_threat_check(st, reply)) return "[mine:face]";
    return NULL;  // 通过
}

// ---------- 主流程 ----------
int main(int argc, char **argv) {
    srand((unsigned int)time(NULL));

    const char *prompt = NULL;
    int max_new = 40;
    float temp = 0.8f;
    int top_k = 40;
    float top_p = 0.9f;
    for (int i = 1; i < argc; i++) {
        if (strcmp(argv[i], "--prompt") == 0 && i+1 < argc) prompt = argv[++i];
        else if (strcmp(argv[i], "--max_new") == 0 && i+1 < argc) max_new = atoi(argv[++i]);
        else if (strcmp(argv[i], "--temp") == 0 && i+1 < argc) temp = atof(argv[++i]);
        else if (strcmp(argv[i], "--top_k") == 0 && i+1 < argc) top_k = atoi(argv[++i]);
        else if (strcmp(argv[i], "--top_p") == 0 && i+1 < argc) top_p = atof(argv[++i]);
    }
    if (!prompt) {
        fprintf(stderr, "Usage: %s --prompt \"你在干嘛\" [--max_new 40]\n", argv[0]);
        return 1;
    }

    const char *model_dir = getenv("LOVEAI_GPT_DIR");
    if (!model_dir) model_dir = "models/loveai_gpt";

    // --- 初始化 rules / skills / memory ---
    LoveAIState st;
    state_init(&st);
    SkillsRegistry skills;
    skills_init(&skills);
    skills_preset(&skills);
    LongTermMemory mem;
    char mem_path[1024];
    snprintf(mem_path, sizeof(mem_path), "%s/memory/log.jsonl",
             getenv("LOVEAI_MEM_DIR") ? getenv("LOVEAI_MEM_DIR") : ".");
    memory_init(&mem, mem_path);

    // --- 加载模型 ---
    char path[1024];
    snprintf(path, sizeof(path), "%s/config.json", model_dir);
    ModelConfig cfg;
    cfg.vocab_size = read_config_int(path, "vocab_size");
    cfg.block_size = read_config_int(path, "block_size");
    cfg.d_model = read_config_int(path, "d_model");
    cfg.n_layer = read_config_int(path, "n_layer");
    cfg.n_head = read_config_int(path, "n_head");

    snprintf(path, sizeof(path), "%s/vocab.txt", model_dir);
    char merges_path[1024];
    snprintf(merges_path, sizeof(merges_path), "%s/merges.txt", model_dir);
    BPETokenizer *tok = bpe_load(path, merges_path);
    if (!tok) { fprintf(stderr, "[v2] tokenizer load failed\n"); return 1; }
    char weights_dir[1024];
    snprintf(weights_dir, sizeof(weights_dir), "%s/weights", model_dir);
    GPTModel *model = model_load(weights_dir, cfg);

    // --- 流水线 Step1: 状态更新（用户输入进 rules） ---
    uint32_t now = (uint32_t)time(NULL);
    state_on_user_message(&st, prompt, now);
    emotion_update(&st, prompt);
    attachment_update(&st, prompt);
    fsm_update(&st, prompt);
    tom_update(&st, prompt);
    tom_rewrite_when_fine(&st, prompt);  // "没事"改写
    escalate_update(&st, prompt);
    cwnd_update(&st, prompt, now);
    need_starving_update(&st, prompt);
    novelty_update(&st, prompt);
    reciprocity_update(&st, prompt);
    test_detector_update(&st, prompt);

    fprintf(stderr, "[v2] emotion=%d inten=%d stage=%d attach=%d intent=%d cwnd=%d oxytocin=%d bank=%d\n",
            st.emotion_label, st.emotion_intensity, st.emotion_stage,
            st.attachment_style, st.current_intent, st.cwnd,
            st.oxytocin_level, st.emotional_bank);

    // --- 流水线 Step2: 快速短路（断路器/结尾/台阶） ---
    char final_reply[1024] = {0};
    char source[64] = "model";

    // 2a. 吵架断路器
    if (escalate_breaker_tripped(&st)) {
        snprintf(final_reply, sizeof(final_reply), "你先缓缓，我在听");
        strcpy(source, "breaker");
    }
    // 2b. 结尾器
    if (!final_reply[0]) {
        char closing_buf[128];
        if (closing_detect(&st, prompt, closing_buf, sizeof(closing_buf))) {
            snprintf(final_reply, sizeof(final_reply), "%s", closing_buf);
            strcpy(source, "closing");
        }
    }
    // 2c. 台阶检测
    if (!final_reply[0] && repair_detect(&st, prompt)) {
        const char *rep = skills_lookup(&skills, SKILL_REPAIR, prompt);
        if (rep) { snprintf(final_reply, sizeof(final_reply), "%s", rep); strcpy(source, "skill:repair"); }
    }

    // --- 流水线 Step3: skills 召回（按 intent 选 category） ---
    if (!final_reply[0]) {
        SkillCategory cat = SKILL_OPENERS;
        switch (st.current_intent) {
            case INTENT_REASSURE: cat = SKILL_REPAIR; break;
            case INTENT_FLIRT:    cat = SKILL_ESCALATION; break;
            case INTENT_COMFORT:  cat = SKILL_REPAIR; break;
            case INTENT_CLOSING:  cat = SKILL_OPENERS; break;
            default: break;
        }
        const char *hit = skills_lookup(&skills, cat, prompt);
        if (hit) {
            snprintf(final_reply, sizeof(final_reply), "%s", hit);
            snprintf(source, sizeof(source), "skill:%s", skill_category_name(cat));
            fprintf(stderr, "[v2] skills hit: cat=%s\n", skill_category_name(cat));
        }
    }

    // --- 流水线 Step4: memory 召回 ---
    if (!final_reply[0]) {
        char recall[512] = {0};
        int n = memory_recall(&mem, prompt, recall, sizeof(recall));
        if (n > 0) {
            snprintf(final_reply, sizeof(final_reply), "%s", recall);
            strcpy(source, "memory");
            fprintf(stderr, "[v2] memory recall %d hit(s)\n", n);
        }
    }

    // --- 流水线 Step5: 兜底走 dialogue 模型生成 ---
    if (!final_reply[0]) {
        int ids[1024];
        int n = bpe_encode(tok, prompt, ids, 1024);
        int newline_id = -1;
        for (int i = 0; i < tok->vocab_size; i++)
            if (tok->tokens[i] && strcmp(tok->tokens[i], "\n") == 0) { newline_id = i; break; }

        int cur_cap = n + max_new + 10;
        int *cur_ids = malloc(cur_cap * sizeof(int));
        memcpy(cur_ids, ids, n * sizeof(int));
        int cur_len = n;
        int generated[256];
        int gen_n = 0;

        for (int step = 0; step < max_new; step++) {
            int T = cur_len > cfg.block_size ? cfg.block_size : cur_len;
            const int *in = cur_ids + (cur_len - T);
            float *logits = model_forward(model, in, T, NULL);
            int next = sample_token(logits, cfg.vocab_size, temp, top_k, top_p);
            free(logits);
            generated[gen_n++] = next;
            cur_ids[cur_len++] = next;
            if (next == tok->eos_id) break;
            if (newline_id >= 0 && next == newline_id) break;
        }
        bpe_decode(tok, generated, gen_n, final_reply, sizeof(final_reply));
        free(cur_ids);
        strcpy(source, "model");
    }

    // --- 流水线 Step6: 排雷检查（对当前人格合不合适） ---
    const char *mine = mine_check_reply(&st, final_reply);
    if (mine) {
        fprintf(stderr, "[v2] mine hit: %s, fallback to safe template\n", mine);
        // 排雷命中 → 用一个安全的兜底
        if (st.attachment_style == ATTACH_ANXIOUS) {
            snprintf(final_reply, sizeof(final_reply), "我在的，你慢慢说");
        } else if (st.attachment_style == ATTACH_AVOIDANT) {
            snprintf(final_reply, sizeof(final_reply), "嗯，你说");
        } else {
            snprintf(final_reply, sizeof(final_reply), "我听到了");
        }
        strcpy(source, "mine_fallback");
    }

    // --- 输出 ---
    fprintf(stderr, "[v2] source=%s\n", source);
    printf("%s\n", final_reply);

    // --- 记录 memory（这一轮我们说了什么） ---
    oxytocin_update(&st, prompt, final_reply);
    emotional_bank_update(&st, final_reply);
    memory_record(&mem, 1, prompt, final_reply);

    model_free(model);
    bpe_free(tok);
    return 0;
}
