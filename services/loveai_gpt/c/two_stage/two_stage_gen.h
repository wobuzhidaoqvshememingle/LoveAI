// two_stage_gen.h - 两阶段生成（bigram粗筛 + transformer精排）
#ifndef LOVEAI_TWO_STAGE_H
#define LOVEAI_TWO_STAGE_H

#ifdef __cplusplus
extern "C" {
#endif

// 加载 bigram_index.bin（python 脚本从训练语料统计生成）
int two_stage_load_index(const char *path);

// 第一阶段：根据最后一个 token 粗筛 top30 候选词
// 返回候选数量，cand_ids[] 填充
int candidate_lookup(int last_token, int cand_ids[30]);

// 第二阶段：在 top30 候选里选最优（实际是调模型 forward 后取 argmax over cand）
// 返回选中的 token id
int rerank_pick(const float *logits_over_cand, int n_cand);

// 速度对比测试：直接 softmax(6000) vs 两阶段(top30)
void two_stage_benchmark(char *buf, int bufsz);

#ifdef __cplusplus
}
#endif

#endif
