// tokenizer_char.c - 字符级 tokenizer（C 侧实现）
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

// 哈希表：UTF-8 字符字符串 -> id
#define HASH_SIZE 8192
typedef struct Entry {
    char key[8];   // UTF-8 char (最多4字节+\0)
    int id;
    struct Entry *next;
} Entry;

static Entry *htable[HASH_SIZE];
static int vocab_size = 0;
static char id_to_char[8192][8];  // id -> utf-8 string

static unsigned int hash_str(const char *s) {
    unsigned int h = 0;
    while (*s) h = h * 31 + (unsigned char)(*s++);
    return h % HASH_SIZE;
}

int tok_char_load(const char *path) {
    FILE *f = fopen(path, "r", encoding="utf-8");
    if (!f) { fprintf(stderr, "[tok_char] open fail: %s\n", path); return -1; }
    char line[64];
    vocab_size = 0;
    while (fgets(line, sizeof(line), f)) {
        // 格式: "char\tid"
        char *tab = strchr(line, '\t');
        if (!tab) continue;
        *tab = 0;
        int id = atoi(tab + 1);
        if (id >= 8192) continue;

        // 存到哈希表
        unsigned int h = hash_str(line);
        Entry *e = (Entry*)calloc(1, sizeof(Entry));
        strncpy(e->key, line, 7);
        e->id = id;
        e->next = htable[h];
        htable[h] = e;

        // id->char 反查表
        strncpy(id_to_char[id], line, 7);
        vocab_size = vocab_size > id ? vocab_size : id + 1;
    }
    fclose(f);
    printf("[tok_char] loaded %d tokens\n", vocab_size);
    return 0;
}

int tok_char_encode(const char *text, int *out_ids, int max_len) {
    int n = 0;
    const unsigned char *p = (const unsigned char*)text;
    while (*p && n < max_len) {
        // 解析 UTF-8 字符长度
        int clen;
        if      (*p < 0x80) clen = 1;
        else if (*p < 0xE0) clen = 2;
        else if (*p < 0xF0) clen = 3;
        else                clen = 4;

        char ch[8] = {0};
        memcpy(ch, p, clen);

        // 查表
        unsigned int h = hash_str(ch);
        int found = -1;
        for (Entry *e = htable[h]; e; e = e->next) {
            if (strcmp(e->key, ch) == 0) { found = e->id; break; }
        }
        out_ids[n++] = found >= 0 ? found : 2;  // unk=2
        p += clen;
    }
    return n;
}

void tok_char_decode(int id, char *out, int out_size) {
    if (id < 0 || id >= 8192) { out[0] = 0; return; }
    strncpy(out, id_to_char[id], out_size - 1);
    out[out_size - 1] = 0;
}

int tok_char_vocab_size(void) { return vocab_size; }
