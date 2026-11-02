/* test_decode_full.c - 测试 C 侧完整 JPEG 解码（Huffman + IDCT） */
#include <stdio.h>
#include <stdlib.h>

int jpeg_decode_to_rgb(const unsigned char *jpeg, int jpeg_len,
                        unsigned char *rgb_out, int *out_w, int *out_h);

int main() {
    FILE *f = fopen("rdp_frame.jpg", "rb");
    if (!f) { printf("[test] no rdp_frame.jpg\n"); return -1; }
    fseek(f, 0, SEEK_END);
    int sz = ftell(f);
    fseek(f, 0, SEEK_SET);
    unsigned char *jpeg = (unsigned char*)malloc(sz);
    fread(jpeg, 1, sz, f);
    fclose(f);
    printf("[test] read %d bytes JPEG\n", sz);

    int w, h;
    // 先读宽高分配 buffer
    int pos = 2;
    while (pos + 1 < sz) {
        if (jpeg[pos] != 0xFF) { pos++; continue; }
        unsigned char m = jpeg[pos+1];
        pos += 2;
        if (pos + 1 >= sz) break;
        int seglen = (jpeg[pos] << 8) | jpeg[pos+1];
        pos += 2;
        if (m == 0xC0) {
            h = (jpeg[pos+1] << 8) | jpeg[pos+2];
            w = (jpeg[pos+3] << 8) | jpeg[pos+4];
            break;
        }
        pos += seglen - 2;
    }
    printf("[test] image %dx%d\n", w, h);

    unsigned char *rgb = (unsigned char*)calloc(w * h * 3, 1);
    int r = jpeg_decode_to_rgb(jpeg, sz, rgb, &w, &h);
    printf("[test] decode returned %d, rgb buffer %d bytes\n", r, w*h*3);

    // 存 PPM 格式（最简单的图像格式，能直接看）
    FILE *out = fopen("output/decoded_c.ppm", "wb");
    fprintf(out, "P6\n%d %d\n255\n", w, h);
    fwrite(rgb, 1, w*h*3, out);
    fclose(out);
    printf("[test] wrote output/decoded_c.ppm (%dx%d, %d bytes raw RGB)\n", w, h, w*h*3);

    free(jpeg);
    free(rgb);
    return 0;
}
