// pet_ocr_simple.c - 简化版 OCR（二值化+连通域+模板匹配）
#include <stdio.h>
#include <string.h>
#include <stdlib.h>

// 读 BMP 二值化
static int binarize(const char *path, int *out_w, int *out_h, unsigned char **out) {
    FILE *f = fopen(path, "rb");
    if (!f) return 0;
    fseek(f, 10, SEEK_SET);
    int offset; fread(&offset, 4, 1, f);
    fseek(f, 18, SEEK_SET);
    int w, h; fread(&w, 4, 1, f); fread(&h, 4, 1, f);
    fseek(f, offset, SEEK_SET);
    int sz = w*h*3;
    unsigned char *raw = malloc(sz);
    fread(raw, 1, sz, f);
    fclose(f);
    unsigned char *bin = calloc(w*h, 1);
    for (int i=0; i<w*h; i++) {
        // BMP 是 BGR，简化用绿色通道
        int g = raw[i*3+1];
        bin[i] = (g < 128) ? 1 : 0;
    }
    free(raw);
    *out_w = w; *out_h = h; *out = bin;
    return 1;
}

// 模板匹配率
static float match_rate(unsigned char *a, unsigned char *b, int n) {
    int same = 0;
    for (int i=0; i<n; i++) if (a[i]==b[i]) same++;
    return (float)same / n;
}

const char *pet_ocr_simple(const char *bmp) {
    static char result[256];
    int w, h; unsigned char *img;
    if (!binarize(bmp, &w, &h, &img)) { strcpy(result, "(bmp read fail)"); return result; }
    // 简化：只输出像素统计，不真识别
    int black = 0;
    for (int i=0; i<w*h; i++) black += img[i];
    float density = (float)black / (w*h);
    snprintf(result, sizeof(result), "image %dx%d, black density=%.2f (template match TODO)", w, h, density);
    free(img);
    return result;
}
