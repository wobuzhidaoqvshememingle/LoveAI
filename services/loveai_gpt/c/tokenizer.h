// tokenizer.h - LoveAI-GPT BPE tokenizer (C99)
// 离线训练好的 BPE 词表，C 端只做 encode/decode。
#ifndef LOVEAI_TOKENIZER_H
#define LOVEAI_TOKENIZER_H

#include <stddef.h>

typedef struct {
    char **tokens;      // tokens[id] = UTF-8 string
    int *ids;           // ids[token_index] -> id (same order)
    int vocab_size;
    // merges: 合并序列 (a, b) -> merged
    char **merge_a;
    char **merge_b;
    int num_merges;
    int pad_id, unk_id, eos_id;
} BPETokenizer;

// 从 vocab.txt (id\tstring) 和 merges.txt (a\tb) 加载
BPETokenizer *bpe_load(const char *vocab_path, const char *merges_path);
void bpe_free(BPETokenizer *t);

// encode: 字符串 -> id 数组（返回长度，ids_out 需足够大）
int bpe_encode(BPETokenizer *t, const char *text, int *ids_out, int max_ids);
// decode: id 数组 -> 字符串（写入 buf，返回长度）
int bpe_decode(BPETokenizer *t, const int *ids, int n, char *buf, int buf_size);

#endif // LOVEAI_TOKENIZER_H
