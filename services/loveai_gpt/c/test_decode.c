/* test_decode.c - 测试 C 侧 JPEG 头解析 */
#include <stdio.h>
#include <stdlib.h>
int jpeg_decode_header(const unsigned char *data, int len, int *out_w, int *out_h);

int main() {
    FILE *f = fopen("rdp_frame.jpg", "rb");
    if (!f) { printf("[test] no rdp_frame.jpg\n"); return -1; }
    fseek(f, 0, SEEK_END);
    int sz = ftell(f);
    fseek(f, 0, SEEK_SET);
    unsigned char *buf = (unsigned char*)malloc(sz);
    fread(buf, 1, sz, f);
    fclose(f);
    printf("[test] read %d bytes\n", sz);
    int w, h;
    int r = jpeg_decode_header(buf, sz, &w, &h);
    if (r == 0) printf("[test] decoded %dx%d OK\n", w, h);
    else printf("[test] decode header fail\n");
    free(buf);
    return 0;
}
