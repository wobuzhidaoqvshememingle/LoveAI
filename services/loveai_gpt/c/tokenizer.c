// tokenizer.c - LoveAI-GPT BPE tokenizer (C99)
#include "tokenizer.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <ctype.h>

// UTF-8: 读取下一个字符的字节长度
static int utf8_char_len(const char *s) {
    unsigned char c = (unsigned char)s[0];
    if ((c & 0x80) == 0) return 1;
    if ((c & 0xE0) == 0xC0) return 2;
    if ((c & 0xF0) == 0xE0) return 3;
    if ((c & 0xF8) == 0xF0) return 4;
    return 1;
}

// 判断是否 CJK 字符（按 UTF-8 三字节范围）
static int is_cjk_char(const char *s, int len) {
    if (len != 3) return 0;
    unsigned char b0 = (unsigned char)s[0], b1 = (unsigned char)s[1], b2 = (unsigned char)s[2];
    // U+4E00-U+9FFF
    if (b0 == 0xE4 && b1 >= 0xB8) return 1;
    if (b0 >= 0xE5 && b0 <= 0xE8) return 1;
    if (b0 == 0xE9 && b1 <= 0xBF) return 1;
    // CJK 标点 U+3000-U+303F
    if (b0 == 0xE3 && b1 == 0x80) return 1;
    // 全角符号 U+FF00-U+FFEF
    if (b0 == 0xEF && b1 >= 0xBC) return 1;
    return 0;
}

// 从词表查找 token 对应的 id（线性查找，词表 ~6000 可接受）
static int vocab_find_id(BPETokenizer *t, const char *tok) {
    for (int i = 0; i < t->vocab_size; i++) {
        if (strcmp(t->tokens[i], tok) == 0) return i;
    }
    return t->unk_id;
}

BPETokenizer *bpe_load(const char *vocab_path, const char *merges_path) {
    BPETokenizer *t = calloc(1, sizeof(BPETokenizer));
    // 读 vocab.txt（二进制模式，避免 Windows 文本模式把 0x1A 当 EOF）
    FILE *vf = fopen(vocab_path, "rb");
    if (!vf) { fprintf(stderr, "[Tokenizer] cannot open %s\n", vocab_path); return NULL; }
    char line[8192];
    int cap = 1024, n = 0;
    t->tokens = malloc(cap * sizeof(char*));
    while (fgets(line, sizeof(line), vf)) {
        // 去掉换行
        size_t L = strlen(line);
        while (L > 0 && (line[L-1]=='\n' || line[L-1]=='\r')) line[--L] = 0;
        if (L == 0) continue;
        char *tab = strchr(line, '\t');
        if (!tab) continue;
        *tab = 0;
        int id = atoi(line);
        const char *tok = tab + 1;
        if (n >= cap) { cap *= 2; t->tokens = realloc(t->tokens, cap*sizeof(char*)); }
        // tokens[id] = tok (按 id 存，方便 decode)
        // 先按顺序存，后面重排
        while (n <= id) {
            t->tokens = realloc(t->tokens, (n+1)*sizeof(char*));
            t->tokens[n] = NULL;
            n++;
        }
        t->tokens[id] = strdup(tok);
    }
    fclose(vf);
    t->vocab_size = n;
    // 特殊 token id
    t->pad_id = 0; t->unk_id = 1; t->eos_id = 2;

    // 读 merges.txt（二进制模式）
    FILE *mf = fopen(merges_path, "rb");
    if (!mf) { fprintf(stderr, "[Tokenizer] cannot open %s\n", merges_path); return t; }
    int mcap = 4096, mn = 0;
    t->merge_a = malloc(mcap * sizeof(char*));
    t->merge_b = malloc(mcap * sizeof(char*));
    while (fgets(line, sizeof(line), mf)) {
        size_t L = strlen(line);
        while (L > 0 && (line[L-1]=='\n' || line[L-1]=='\r')) line[--L] = 0;
        if (L == 0) continue;
        char *tab = strchr(line, '\t');
        if (!tab) continue;
        *tab = 0;
        if (mn >= mcap) { mcap *= 2; t->merge_a = realloc(t->merge_a, mcap*sizeof(char*)); t->merge_b = realloc(t->merge_b, mcap*sizeof(char*)); }
        t->merge_a[mn] = strdup(line);
        t->merge_b[mn] = strdup(tab + 1);
        mn++;
    }
    fclose(mf);
    t->num_merges = mn;
    fprintf(stderr, "[Tokenizer] vocab=%d merges=%d\n", t->vocab_size, t->num_merges);
    return t;
}

void bpe_free(BPETokenizer *t) {
    if (!t) return;
    for (int i = 0; i < t->vocab_size; i++) free(t->tokens[i]);
    free(t->tokens);
    for (int i = 0; i < t->num_merges; i++) { free(t->merge_a[i]); free(t->merge_b[i]); }
    free(t->merge_a); free(t->merge_b);
    free(t);
}

// 预切分：把文本拆成 unit 数组（动态）
typedef struct { char **items; int len; int cap; } UnitList;

static void ul_push(UnitList *ul, const char *s, int slen) {
    if (ul->len >= ul->cap) { ul->cap = ul->cap ? ul->cap*2 : 8; ul->items = realloc(ul->items, ul->cap*sizeof(char*)); }
    char *item = malloc(slen + 1);
    memcpy(item, s, slen); item[slen] = 0;
    ul->items[ul->len++] = item;
}

static UnitList pretokenize(const char *text) {
    UnitList ul = {0};
    int i = 0;
    while (text[i]) {
        // 空白
        if (text[i] == ' ' || text[i] == '\t' || text[i] == '\r' || text[i] == '\n') {
            int start = i;
            while (text[i]==' '||text[i]=='\t'||text[i]=='\r'||text[i]=='\n') i++;
            ul_push(&ul, text + start, i - start);
        }
        // CJK 字符
        else if ((unsigned char)text[i] >= 0xE4) {
            int clen = utf8_char_len(text + i);
            ul_push(&ul, text + i, clen);
            i += clen;
        }
        // ASCII 字母数字
        else if (isalnum((unsigned char)text[i])) {
            int start = i;
            while (isalnum((unsigned char)text[i])) i++;
            ul_push(&ul, text + start, i - start);
        }
        // 其他单字符
        else {
            ul_push(&ul, text + i, 1);
            i++;
        }
    }
    return ul;
}

int bpe_encode(BPETokenizer *t, const char *text, int *ids_out, int max_ids) {
    UnitList ul = pretokenize(text);
    // 应用 merges
    for (int m = 0; m < t->num_merges; m++) {
        const char *a = t->merge_a[m];
        const char *b = t->merge_b[m];
        UnitList next = {0};
        int i = 0;
        while (i < ul.len) {
            if (i+1 < ul.len && strcmp(ul.items[i], a)==0 && strcmp(ul.items[i+1], b)==0) {
                char *merged = malloc(strlen(a)+strlen(b)+1);
                strcpy(merged, a); strcat(merged, b);
                ul_push(&next, merged, strlen(merged));
                free(merged);
                i += 2;
            } else {
                ul_push(&next, ul.items[i], strlen(ul.items[i]));
                i++;
            }
        }
        // 释放旧 ul
        for (int k = 0; k < ul.len; k++) free(ul.items[k]);
        free(ul.items);
        ul = next;
    }
    // 转 id
    int n = 0;
    for (int i = 0; i < ul.len && n < max_ids; i++) {
        ids_out[n++] = vocab_find_id(t, ul.items[i]);
        free(ul.items[i]);
    }
    free(ul.items);
    return n;
}

int bpe_decode(BPETokenizer *t, const int *ids, int n, char *buf, int buf_size) {
    int pos = 0;
    buf[0] = 0;
    for (int i = 0; i < n; i++) {
        int id = ids[i];
        if (id == t->eos_id || id == t->pad_id) continue;
        if (id < 0 || id >= t->vocab_size) continue;
        const char *tok = t->tokens[id];
        int tl = strlen(tok);
        if (pos + tl >= buf_size) break;
        memcpy(buf + pos, tok, tl);
        pos += tl;
        buf[pos] = 0;
    }
    return pos;
}
