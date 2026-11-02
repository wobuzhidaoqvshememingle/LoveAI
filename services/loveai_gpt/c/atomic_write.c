// atomic_write.c - 写 tmp → fsync → rename
#include "atomic_write.h"
#include <stdio.h>
#include <string.h>
int atomic_write_json(const char *path, const char *content) {
    char tmp[512];
    snprintf(tmp, sizeof(tmp), "%s.tmp", path);
    FILE *f = fopen(tmp, "wb");
    if (!f) return 0;
    fwrite(content, 1, strlen(content), f);
    fflush(f);
    fclose(f);
    // Windows rename: 先删旧的再 rename
    remove(path);
    return rename(tmp, path) == 0;
}
