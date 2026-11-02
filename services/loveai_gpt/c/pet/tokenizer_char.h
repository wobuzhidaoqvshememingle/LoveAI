// tokenizer_char.h - 字符级 tokenizer（C 侧，和 train_v4.py encode_char 一致）
#ifndef TOKENIZER_CHAR_H
#define TOKENIZER_CHAR_H

#ifdef __cplusplus
extern "C" {
#endif

// 加载字符级词表（从 vocab_char.txt：每行 "char\tid"）
int tok_char_load(const char *path);

// 编码：UTF-8 文本 -> token id 数组（逐字符查表）
// out_ids: 输出 buffer
// max_len: buffer 大小
// 返回: token 数量
int tok_char_encode(const char *text, int *out_ids, int max_len);

// 解码：token id -> char，拼到 out
void tok_char_decode(int id, char *out, int out_size);

// 词表大小
int tok_char_vocab_size(void);

#ifdef __cplusplus
}
#endif

#endif
