// pet_ocr_segment.c - 连通域字符分割
#include <stdio.h>
#include <string.h>
#include <stdlib.h>

// 按列扫描，找连续黑色块 = 字符
void pet_ocr_segment(const unsigned char *bin, int w, int h,
                     int *out_x, int *out_w, int *n_chars) {
    int n = 0;
    int in_char = 0;
    int start = 0;
    for (int x = 0; x < w; x++) {
        int col_black = 0;
        for (int y = 0; y < h; y++) {
            if (bin[y*w + x]) { col_black = 1; break; }
        }
        if (col_black && !in_char) {
            start = x;
            in_char = 1;
        } else if (!col_black && in_char) {
            out_x[n] = start;
            out_w[n] = x - start;
            n++;
            in_char = 0;
        }
    }
    if (in_char) { out_x[n] = start; out_w[n] = w - start; n++; }
    *n_chars = n;
}
