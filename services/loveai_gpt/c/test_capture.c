/* test_capture.c - 单独测 capture 链路 */
#include <windows.h>
#include <stdio.h>
#include <stdlib.h>
#include "pet/pet_local_rdp.h"

int main() {
    printf("[test] init...\n");
    pet_local_rdp_init();
    printf("[test] capturing...\n");
    unsigned char *buf = (unsigned char*)malloc(4*1024*1024);
    int n = pet_local_rdp_capture(buf, 4*1024*1024);
    printf("[test] capture returned %d bytes\n", n);
    if (n > 0) {
        FILE *f = fopen("rdp_frame.jpg", "wb");
        if (f) {
            fwrite(buf, 1, n, f);
            fclose(f);
            printf("[test] saved rdp_frame.jpg (%d bytes, cwd-relative)\n", n);
        } else {
            printf("[test] fopen failed!\n");
        }
    }
    free(buf);
    return 0;
}
