/* rosenthal_cli.c - 正面强化引擎 CLI（深化A 全链路联测的真实 C 调用点）
 * 编译：gcc -O2 -std=gnu11 -Wall -I rules -o rosenthal_cli.exe rosenthal_cli.c rosenthal.c state.c
 * 用法：rosenthal_cli.exe "<输入文本>" | rosenthal_cli.exe @<utf8文件>
 *       @文件 协议用于规避 Windows ANSI 参数编码（UTF-8 文本文件）。
 */
#include "rosenthal.h"
#include <stdio.h>
#include <string.h>

static int read_utf8_file(const char *path, char *buf, size_t buflen) {
    FILE *f = fopen(path, "rb");
    if (!f) return 0;
    size_t n = fread(buf, 1, buflen - 1, f);
    fclose(f);
    buf[n] = 0;
    return 1;
}

int main(int argc, char **argv) {
    if (argc < 2) {
        fprintf(stderr, "usage: rosenthal_cli.exe \"<input>\" | @<utf8file>\n");
        return 2;
    }
    char input[2048];
    if (argv[1][0] == '@') {
        if (!read_utf8_file(argv[1] + 1, input, sizeof(input))) {
            fprintf(stderr, "read file fail: %s\n", argv[1] + 1);
            return 2;
        }
    } else {
        snprintf(input, sizeof(input), "%s", argv[1]);
    }
    char out[1024];
    int r = rosenthal_rewrite(input, out, sizeof(out));
    printf("input:  %s\n", input);
    printf("rewrite:%s\n", out);
    printf("changed: %d\n", r);
    return 0;
}
