// pet_ocr_match.c - 模板匹配 OCR
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include "ocr_templates_generated.h"

// 简单匹配：把整幅 BMP 和每个模板比对，找最像的
const char *pet_ocr_match(unsigned char *bin, int w, int h) {
    static char result[256];
    int best = 0;
    float best_score = -1;
    // 简化：取图像中心 32x32 区域和模板比
    int cx = w/2-16, cy = h/2-16;
    for (int t=0; t<N_OCR_TPLS; t++) {
        int same = 0;
        for (int y=0; y<32; y++) {
            for (int x=0; x<32; x++) {
                int px = (cy+y)*w + (cx+x);
                int b = bin[px];
                int m = OCR_TPLS[t].pix[y*32+x];
                if (b == m) same++;
            }
        }
        float score = same / 1024.0f;
        if (score > best_score) { best_score = score; best = t; }
    }
    // 把 Unicode 码点转 UTF-8
    int code = OCR_TPLS[best].ch_code;
    int len = 0;
    if (code < 0x80) { result[len++] = code; }
    else if (code < 0x800) { result[len++] = 0xC0 | (code>>6); result[len++] = 0x80 | (code&0x3F); }
    else { result[len++] = 0xE0 | (code>>12); result[len++] = 0x80 | ((code>>6)&0x3F); result[len++] = 0x80 | (code&0x3F); }
    result[len] = 0;
    char tail[32]; snprintf(tail, sizeof(tail), " (score=%.2f)", best_score);
    strcat(result, tail);
    return result;
}
