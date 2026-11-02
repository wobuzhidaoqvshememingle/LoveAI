// chain.h - 三层降级链主控：L1(本地小模型) → L2(本地GGUF) → L3(云端网页)
#ifndef LOVEAI_CHAIN_H
#define LOVEAI_CHAIN_H

#ifdef __cplusplus
extern "C" {
#endif

typedef enum {
    CHAIN_L1 = 1,
    CHAIN_L2 = 2,
    CHAIN_L3 = 3,
    CHAIN_FAIL = 0
} ChainLevel;

typedef struct {
    char reply[2048];
    ChainLevel level;       // 最终走了哪层
    float confidence;        // L1 评估的置信度
    char meta[256];          // 元数据：L2/L3 触发原因
} ChainResult;

// 降级链入口：L1 生成回调由调用者提供（function pointer）
// l1_generate_cb: 返回 malloc 的 L1 回复（或 NULL），并把元数据写入 out_meta
typedef char* (*L1GenerateFn)(const char *prompt, char *out_meta, int meta_sz);

ChainResult chain_generate(const char *prompt, L1GenerateFn l1_cb);

// 经验回流：L2 成功 → memory_record；L3 → data/training/cloud_rounds.jsonl
void chain_feedback_l2(const char *prompt, const char *reply);
void chain_feedback_l3(const char *prompt, const char *reply);

#ifdef __cplusplus
}
#endif

#endif
