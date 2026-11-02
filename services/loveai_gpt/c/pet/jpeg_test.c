/* jpeg_test.c - 自测 JPEG 编码：生成 64x64 彩色渐变测试帧，编码后存文件 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
int jpeg_encode_rgb(const unsigned char *rgb, int w, int h, unsigned char *out, int out_size);

int main() {
    int w = 64, h = 64;
    unsigned char *rgb = (unsigned char*)malloc(w*h*3);
    for (int y = 0; y < h; y++)
        for (int x = 0; x < w; x++) {
            rgb[(y*w+x)*3+0] = x*4;       // R 渐变
            rgb[(y*w+x)*3+1] = y*4;       // G 渐变
            rgb[(y*w+x)*3+2] = 128;       // B 固定
        }
    unsigned char *jpg = (unsigned char*)malloc(w*h*3);
    int n = jpeg_encode_rgb(rgb, w, h, jpg, w*h*3);
    if (n > 0) {
        FILE *f = fopen("test_frame.jpg", "wb");
        fwrite(jpg, 1, n, f);
        fclose(f);
        printf("[test] wrote test_frame.jpg %d bytes\n", n);
        printf("[test] JPEG magic: FF D8 = %02X %02X\n", jpg[0], jpg[1]);
        printf("[test] EOI marker: FF D9 at end = %02X %02X\n", jpg[n-2], jpg[n-1]);
    }
    free(rgb); free(jpg);
    return 0;
}
