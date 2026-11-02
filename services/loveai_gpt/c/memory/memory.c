// memory.c - 长期记忆：追加式 jsonl + 召回
#include "memory.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

void memory_init(LongTermMemory *m, const char *log_path) {
    strncpy(m->log_path, log_path, sizeof(m->log_path)-1);
}

// 简单 JSON 字符串转义（避免破坏 jsonl 结构）
static void json_escape(const char *in, char *out, int out_sz) {
    int j = 0;
    for (int i = 0; in[i] && j < out_sz - 2; i++) {
        char c = in[i];
        if (c == '"' || c == '\\') { out[j++] = '\\'; out[j++] = c; }
        else if (c == '\n') { out[j++] = '\\'; out[j++] = 'n'; }
        else out[j++] = c;
    }
    out[j] = 0;
}

void memory_record(LongTermMemory *m, int worked,
                   const char *user_reaction, const char *reply) {
    FILE *f = fopen(m->log_path, "ab");
    if (!f) {
        // 目录可能不存在，尝试创建（Windows）
        #ifdef _WIN32
        system("mkdir \"..\\memory\" 2>nul");
        #endif
        f = fopen(m->log_path, "ab");
        if (!f) return;
    }
    char r_esc[MEM_REACTION_LEN*2];
    char p_esc[MEM_REPLY_LEN*2];
    json_escape(user_reaction ? user_reaction : "", r_esc, sizeof(r_esc));
    json_escape(reply ? reply : "", p_esc, sizeof(p_esc));
    long ts = (long)time(NULL);
    fprintf(f, "{\"worked\":%d,\"reaction\":\"%s\",\"reply\":\"%s\",\"ts\":%ld}\n",
            worked, r_esc, p_esc, ts);
    fclose(f);
}

int memory_recall(LongTermMemory *m, const char *keyword,
                  char *out, int out_sz) {
    out[0] = 0;
    if (!keyword || !*keyword) return 0;
    FILE *f = fopen(m->log_path, "rb");
    if (!f) return 0;
    int found = 0;
    char line[1024];
    // 从末尾往前读（简单逐行扫，文件小无所谓）
    while (fgets(line, sizeof(line), f)) {
        if (strstr(line, "\"worked\":1") == NULL) continue;  // 只要成功经验
        // 从行里抽 reply 字段
        char *p = strstr(line, "\"reply\":\"");
        if (!p) continue;
        p += 9;
        char *e = strchr(p, '"');
        if (!e) continue;
        *e = 0;
        // 简单匹配：reply 或 reaction 含关键词
        if (strstr(p, keyword)) {
            if (found > 0 && strlen(out) + strlen(p) + 2 < out_sz - 1) {
                strcat(out, ";");
            }
            if (strlen(out) + strlen(p) < out_sz - 1) {
                strcat(out, p);
                found++;
            }
        }
        *e = '"';
        if (found >= MEM_MAX_RECALL) break;
    }
    fclose(f);
    return found;
}
