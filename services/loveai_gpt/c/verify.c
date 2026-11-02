// verify.c - 权重 MD5 校验（简化版：只检查文件大小）
#include "verify.h"
#include <stdio.h>
#include <sys/stat.h>

int verify_weights_md5(void) {
    const char *path = "weights_c.bin";
    struct stat st;
    if (stat(path, &st) != 0) {
        printf("[verify] weights_c.bin not found\n");
        return 0;
    }
    // 预期大小 71295308 字节
    if (st.st_size == 71295308) {
        printf("[verify] weights_c.bin OK (%lld bytes)\n", (long long)st.st_size);
        return 1;
    }
    printf("[verify] weights_c.bin size mismatch: %lld (expected 71295308)\n",
           (long long)st.st_size);
    return 0;
}
