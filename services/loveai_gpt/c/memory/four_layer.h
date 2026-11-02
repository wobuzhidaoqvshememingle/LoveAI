/* four_layer.h - 四层记忆 + 神经元衰减（落库批次一 / 项目9）
 * 临时(上下文窗口)→短期(会话内)→长期(向量库/jsonl)→沉睡(冷库+最小唤醒单元)
 * 设计依据：docs/换内存前10项目深度调研_20261027.md 项目9 施工清单
 * 编译：gcc -O2 -std=gnu11 -Wall -o four_layer_test.exe four_layer_test.c four_layer.c -lm
 */
#ifndef LOVEAI_MEMORY_FOUR_LAYER_H
#define LOVEAI_MEMORY_FOUR_LAYER_H

#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

/* 记忆类型（8 类，lambda 分级衰减依据） */
typedef enum {
    MEM_L1_FACT = 0,   /* L1 事实（最慢衰减） */
    MEM_L3_FACT,       /* L3 事实（慢） */
    MEM_L4_REL,        /* L4 关系记忆 */
    MEM_EVENT,         /* 事件 */
    MEM_PROMISE,       /* 承诺（慢衰减） */
    MEM_EMOTION,       /* 情绪（最快衰减） */
    MEM_PREF,          /* 偏好 */
    MEM_SYSTEM         /* 系统沉淀 */
} MemType;

/* 记忆分层 */
typedef enum {
    LAYER_TEMP = 0,    /* 临时：当前上下文窗口 */
    LAYER_SHORT,       /* 短期：会话内 */
    LAYER_LONG,        /* 长期：持久化 jsonl / 向量库 */
    LAYER_SLEEP        /* 沉睡：冷库最小唤醒单元 */
} MemLayer;

/* 单条记忆 */
typedef struct {
    uint64_t id;
    MemType  type;
    MemLayer layer;
    float    importance;   /* 初始权重 0..1 */
    float    strength;     /* 当前强度（衰减后） */
    int64_t  created_at;   /* Unix 秒 */
    int64_t  last_recall;  /* Unix 秒 */
    uint32_t recall_count;
    char     ref_id[32];   /* 外部引用 id（如对话 id） */
    char     content_min[128]; /* 压缩后的最小单元（关键词） */
} MemEntry;

/* 四层存储句柄 */
#define MEM_MAX_SHORT 128

typedef struct {
    MemEntry short_term[MEM_MAX_SHORT]; /* 短期层：内存数组 */
    int      short_n;                   /* 短期条目数 */
    char     long_path[512];            /* 长期层 jsonl 路径 */
    char     sleep_path[512];           /* 沉睡层 jsonl 路径 */
    uint64_t next_id;                   /* 自增 id（从持久化文件恢复） */
} MemStore;

/* API */
/* 初始化：加载长期/沉睡持久化文件（不存在则创建目录与文件），恢复 next_id */
int mem_init(MemStore* s, const char* long_path, const char* sleep_path);

/* 写入：strength 初始=importance，入临时→短期逐层晋升 */
int mem_ingest(MemStore* s, const char* text, MemType type, float importance);

/* 召回：关键词/子串匹配，分数=strength+最近度，返回 top_k（调用方 free *out） */
int mem_recall(MemStore* s, const char* query, int top_k, MemEntry** out, int* n);

/* 神经元衰减：strength = importance * exp(-lambda*days) * (1 + recall_count*0.2)
 * lambda 按类型分级；strength<0.05 压缩为 content_min；<0.01 沉入 LAYER_SLEEP 冷库
 * now_days：自纪元的天数（Unix 时间戳/86400），由调用方计算，如 time(NULL)/86400
 * 注意：days 按条目 last_recall 起算，近期召回过的条目衰减周期会被重置 */
int mem_decay_tick(MemStore* s, int64_t now_days);

/* 唤醒：命中沉睡关键词 → 重建 strength、回提 LAYER_LONG、重置 last_recall；返回 1=唤醒 0=未命中 */
int mem_awaken(MemStore* s, const char* keyword);

/* 沉睡库瘦身：只留最小单元 keyword+last_recall+strength+ref_id */
int mem_prune_sleep(MemStore* s);

#ifdef __cplusplus
}
#endif

#endif /* LOVEAI_MEMORY_FOUR_LAYER_H */
