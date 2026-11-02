/* four_layer_cli.c - 四层记忆 CLI 入口（第一批收尾/任务5：python 侧对接的 C 侧接口）
 * 用法:
 *   four_layer_cli.exe ingest <text> <type:int> <imp:float>   → {"id":N}
 *   four_layer_cli.exe recall <keyword> [top_k]               → {"n":N,"items":[...]}
 *   four_layer_cli.exe decay <now_days>                       → {"moved_to_sleep":N}
 *   four_layer_cli.exe awaken <keyword>                       → {"awakened":0|1}
 *   four_layer_cli.exe prune                                  → {"ok":1}
 *   four_layer_cli.exe selftest                               → 内建自测（PASS/FAIL）
 * 文本参数编码约定：Windows 窄字符参数为 ANSI 代码页，为避免中文乱码，
 *   文本参数支持 "@文件路径" 形式——从 UTF-8 文件读取（python bridge 一律用此形式）。
 * 数据路径: 运行目录 data\mem_long.jsonl + data\mem_sleep.jsonl（相对当前工作目录）
 * 编译: gcc -O2 -std=gnu11 -Wall -o four_layer_cli.exe four_layer_cli.c four_layer.c -lm
 */
#include "four_layer.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

#define DATA_DIR "data\\"
#define LONG_PATH DATA_DIR "mem_long.jsonl"
#define SLEEP_PATH DATA_DIR "mem_sleep.jsonl"

static const char *TYPE_NAMES[] = {
    "L1_FACT", "L3_FACT", "L4_REL", "EVENT",
    "PROMISE", "EMOTION", "PREF", "SYSTEM"
};

/* 文本参数：@path 时从 UTF-8 文件读取（最大 4095 字节），否则原样拷贝 */
static int get_text_arg(const char *arg, char *buf, int bufsz) {
    if (!arg) return -1;
    if (arg[0] == '@') {
        FILE *f = fopen(arg + 1, "rb");
        if (!f) return -1;
        size_t n = fread(buf, 1, bufsz - 1, f);
        fclose(f);
        buf[n] = 0;
        return (int)n;
    }
    strncpy(buf, arg, bufsz - 1);
    buf[bufsz - 1] = 0;
    return (int)strlen(buf);
}

static void print_recall(MemEntry *out, int n) {
    printf("{\"n\":%d,\"items\":[", n);
    for (int i = 0; i < n; i++) {
        printf("{\"id\":%llu,\"type\":%d,\"strength\":%.4f,\"content\":\"",
               (unsigned long long)out[i].id, (int)out[i].type,
               (double)out[i].strength);
        /* 简单转义输出 */
        for (const char *p = out[i].content_min; *p; p++) {
            if (*p == '"' || *p == '\\') putchar('\\');
            putchar(*p);
        }
        putchar('"'); putchar('}');
        if (i < n - 1) printf(",");
    }
    printf("]}");
}

int main(int argc, char **argv) {
    if (argc < 2) {
        fprintf(stderr, "usage: four_layer_cli <ingest|recall|decay|awaken|prune|selftest> ...\n");
        return 2;
    }
    MemStore s;
    if (mem_init(&s, LONG_PATH, SLEEP_PATH) != 0) {
        fprintf(stderr, "mem_init failed\n");
        return 1;
    }
    const char *cmd = argv[1];

    if (strcmp(cmd, "ingest") == 0 && argc >= 4) {
        int type = argc > 4 ? atoi(argv[3]) : (int)MEM_EVENT;
        float imp = argc > 5 ? (float)atof(argv[4]) : 0.5f;
        if (type < 0 || type > (int)MEM_SYSTEM) type = (int)MEM_EVENT;
        if (imp < 0.0f) imp = 0.0f;
        if (imp > 1.0f) imp = 1.0f;
        char text[4096];
        if (get_text_arg(argv[2], text, sizeof(text)) < 0) {
            fprintf(stderr, "ingest: 无法读取文本参数（@文件）\n");
            return 2;
        }
        mem_ingest(&s, text, (MemType)type, imp);
        printf("{\"id\":%llu,\"type\":%d,\"type_name\":\"%s\",\"strength\":%.4f}\n",
               (unsigned long long)(s.next_id - 1), type, TYPE_NAMES[type], imp);
        return 0;
    }
    if (strcmp(cmd, "recall") == 0 && argc >= 3) {
        int top_k = argc > 3 ? atoi(argv[3]) : 5;
        char kw[512];
        if (get_text_arg(argv[2], kw, sizeof(kw)) < 0) {
            fprintf(stderr, "recall: 无法读取关键词参数\n");
            return 2;
        }
        MemEntry *out = NULL; int n = 0;
        mem_recall(&s, kw, top_k, &out, &n);
        print_recall(out, n);
        printf("\n");
        free(out);
        return 0;
    }
    if (strcmp(cmd, "decay") == 0) {
        int64_t days = argc > 2 ? (int64_t)atoll(argv[2]) : (int64_t)(time(NULL) / 86400);
        int moved = mem_decay_tick(&s, days);
        printf("{\"moved_to_sleep\":%d}\n", moved);
        return 0;
    }
    if (strcmp(cmd, "awaken") == 0 && argc >= 3) {
        char kw[512];
        if (get_text_arg(argv[2], kw, sizeof(kw)) < 0) return 2;
        int r = mem_awaken(&s, kw);
        printf("{\"awakened\":%d}\n", r);
        return 0;
    }
    if (strcmp(cmd, "prune") == 0) {
        mem_prune_sleep(&s);
        printf("{\"ok\":1}\n");
        return 0;
    }
    if (strcmp(cmd, "selftest") == 0) {
        int pass = 0, fail = 0;
        #define CHK(c) do { if (c) pass++; else { fail++; printf("  FAIL: %s\n", #c); } } while (0)
        printf("=== four_layer_cli selftest ===\n");
        /* 清理旧数据 */
        remove(LONG_PATH); remove(SLEEP_PATH);
        mem_init(&s, LONG_PATH, SLEEP_PATH);
        mem_ingest(&s, "她喜欢喝草莓味奶茶", MEM_PREF, 0.7f);
        mem_ingest(&s, "答应周六陪她看电影", MEM_PROMISE, 0.9f);
        mem_ingest(&s, "那天她哭得很伤心", MEM_EMOTION, 0.3f);
        CHK(s.short_n == 3);
        MemEntry *out = NULL; int n = 0;
        mem_recall(&s, "奶茶", 3, &out, &n);
        CHK(n >= 1 && strstr(out[0].content_min, "奶茶") != NULL);
        free(out); out = NULL;
        int64_t now_days = (int64_t)(time(NULL) / 86400) + 400;
        int moved = mem_decay_tick(&s, now_days);
        /* 情绪条目 importance 0.3, lambda 0.02, 400 天 → 0.3*exp(-8)≈0.0001 <0.01 → 必沉 */
        CHK(moved > 0);
        /* 承诺类慢衰减 400 天仍保强属预期 */
        for (int i = 0; i < s.short_n; i++) {
            if (s.short_term[i].type == MEM_PROMISE) {
                CHK(s.short_term[i].strength > 0.3f);
                CHK(s.short_term[i].layer != LAYER_SLEEP);
            }
        }
        mem_awaken(&s, "奶茶");
        mem_prune_sleep(&s);
        CHK(mem_recall(&s, "奶茶", 3, &out, &n) == 0 && n >= 0);
        if (out) free(out);
        printf("=== selftest: %d PASS, %d FAIL ===\n", pass, fail);
        return fail > 0 ? 1 : 0;
    }
    fprintf(stderr, "unknown cmd: %s\n", cmd);
    return 2;
}
