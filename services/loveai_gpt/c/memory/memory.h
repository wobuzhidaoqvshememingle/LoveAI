// memory.h - LoveAI 长期记忆（追加式 jsonl，持续学习）
#ifndef LOVEAI_MEMORY_H
#define LOVEAI_MEMORY_H

#ifdef __cplusplus
extern "C" {
#endif

#define MEM_REPLY_LEN 256
#define MEM_REACTION_LEN 128
#define MEM_MAX_RECALL 8

typedef struct {
    char log_path[512];
} LongTermMemory;

// 初始化：指定 log.jsonl 路径
void memory_init(LongTermMemory *m, const char *log_path);

// 记录一条经验：worked=1 表示效果好，0 表示踩雷
// user_reaction: 她什么反应
// reply: 当时发了什么
void memory_record(LongTermMemory *m, int worked,
                   const char *user_reaction, const char *reply);

// 召回：根据关键词（用户当前输入）召回过去效果好的回复
// 命中数写入 out_n，返回指向内部静态 buffer 的多条回复（分号分隔）
int memory_recall(LongTermMemory *m, const char *keyword,
                  char *out, int out_sz);

#ifdef __cplusplus
}
#endif

#endif
