// path_check.c - 路径四项校验
#include "path_check.h"
#include <string.h>
#include <sys/stat.h>

int path_check_safe(const char *path) {
    if (!path || !*path) return 0;

    // 1. 不越界（不写 ../）
    if (strstr(path, "..")) return 0;

    // 2. 不写系统目录
    if (strstr(path, "C:\\Windows") || strstr(path, "C:\\Program Files")) return 0;

    // 3. 不写只读目录（简化：不写 C:\\）
    if (strncmp(path, "C:\\", 3) == 0 && strstr(path, "LoveAI-v2") == 0) return 0;

    // 4. 路径存在
    struct stat st;
    if (stat(path, &st) != 0) return 0;

    return 1;
}
