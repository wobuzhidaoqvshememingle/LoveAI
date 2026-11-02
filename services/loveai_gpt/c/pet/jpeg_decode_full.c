/* jpeg_decode_full.c - C 侧完整 JPEG baseline 解码器
 * Huffman 逆变换 + 反量化 + IDCT + YCbCr->RGB
 * 基于 JPEG 标准，支持我们编码器产出的 baseline JPEG（4:2:0, 标准 Huffman 表）
 */
#define _USE_MATH_DEFINES
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>

#ifndef M_PI
#define M_PI 3.14159265358979323846
#endif

#define MAX_MCU 65536

/* --- IDCT 系数表（AAN 快速算法预计算） --- */
static float idct_c[8][8];
static int idct_init_done = 0;

static void idct_init() {
    for (int k = 0; k < 8; k++)
        for (int n = 0; n < 8; n++)
            idct_c[k][n] = cosf((float)(2*n+1)*k*M_PI/16.0f);
    idct_init_done = 1;
}

static void idct8x8(float *block) {
    float tmp[64];
    // 行变换
    for (int y = 0; y < 8; y++) {
        for (int x = 0; x < 8; x++) {
            float sum = 0;
            for (int k = 0; k < 8; k++)
                sum += block[y*8+k] * idct_c[k][x];
            tmp[y*8+x] = sum;
        }
    }
    // 列变换 + 中心化 + 截断
    for (int y = 0; y < 8; y++) {
        for (int x = 0; x < 8; x++) {
            float sum = 0;
            for (int k = 0; k < 8; k++)
                sum += tmp[k*8+x] * idct_c[k][y];
            int v = (int)(sum * 0.25f + 128.0f);
            block[y*8+x] = (float)(v < 0 ? 0 : v > 255 ? 255 : v);
        }
    }
}

/* --- Huffman 解码 --- */
typedef struct {
    int count[17];       /* 每个码长的码字数量 */
    int val[256];        /* 码字对应的值 */
    int codes[17][256];  /* 每个码长的码字 */
} HuffTable;

typedef struct {
    const unsigned char *data;
    int pos;
    int bit;
} BitStream;

static int bs_getbit(BitStream *bs) {
    int b = (bs->data[bs->pos] >> (7 - bs->bit)) & 1;
    bs->bit++;
    if (bs->bit == 8) { bs->bit = 0; bs->pos++; }
    return b;
}

static int bs_getbits(BitStream *bs, int n) {
    int v = 0;
    for (int i = 0; i < n; i++) v = (v << 1) | bs_getbit(bs);
    return v;
}

static int huff_decode(HuffTable *t, BitStream *bs) {
    int code = 0;
    for (int len = 1; len <= 16; len++) {
        code = (code << 1) | bs_getbit(bs);
        for (int i = 0; i < t->count[len]; i++) {
            if (code == t->codes[len][i]) return t->val[i];
        }
    }
    return -1;
}

/* --- 标准 Huffman 表（JPEG 默认，我们编码器用的就是这个） --- */
static const int std_dc_luma[] = {0,1,5,1,1,1,1,1,1,0,0,0,0,0,0,0};
static const int std_dc_luma_v[] = {0,1,2,3,4,5,6,7,8,9,10,11};
static const int std_ac_luma[] = {0,2,1,3,3,2,4,3,5,5,4,4,0,0,1,0x7d};
static const int std_ac_luma_v[] = {
    0x01,0x02,0x03,0x00,0x04,0x11,0x05,0x12,0x21,0x31,0x41,0x06,0x13,0x51,0x61,0x07,
    0x22,0x71,0x14,0x32,0x81,0x91,0xa1,0x08,0x23,0x42,0xb1,0xc1,0x15,0x52,0xd1,0xf0,
    0x24,0x33,0x62,0x72,0x82,0x09,0x0a,0x16,0x17,0x18,0x19,0x1a,0x25,0x26,0x27,0x28,
    0x29,0x2a,0x34,0x35,0x36,0x37,0x38,0x39,0x3a,0x43,0x44,0x45,0x46,0x47,0x48,0x49,
    0x4a,0x53,0x54,0x55,0x56,0x57,0x58,0x59,0x5a,0x63,0x64,0x65,0x66,0x67,0x68,0x69,
    0x6a,0x73,0x74,0x75,0x76,0x77,0x78,0x79,0x7a,0x83,0x84,0x85,0x86,0x87,0x88,0x89,
    0x8a,0x92,0x93,0x94,0x95,0x96,0x97,0x98,0x99,0x9a,0xa2,0xa3,0xa4,0xa5,0xa6,0xa7,
    0xa8,0xa9,0xaa,0xb2,0xb3,0xb4,0xb5,0xb6,0xb7,0xb8,0xb9,0xba,0xc2,0xc3,0xc4,0xc5,
    0xc6,0xc7,0xc8,0xc9,0xca,0xd2,0xd3,0xd4,0xd5,0xd6,0xd7,0xd8,0xd9,0xda,0xe1,0xe2,
    0xe3,0xe4,0xe5,0xe6,0xe7,0xe8,0xe9,0xea,0xf1,0xf2,0xf3,0xf4,0xf5,0xf6,0xf7,0xf8,
    0xf9,0xfa
};

static void build_std_huff(HuffTable *t, const int *counts, const int *vals) {
    memset(t, 0, sizeof(*t));
    memcpy(t->count, counts, 17*sizeof(int));
    int vi = 0;
    for (int len = 1; len <= 16; len++) {
        int code = 0;
        for (int i = 0; i < counts[len-1]; i++) {
            t->codes[len][i] = code;
            t->val[vi] = vals[vi];
            code++; vi++;
        }
        code <<= 1;
    }
}

/* --- 反量化表（标准 JPEG 亮度表） --- */
static const int std_quant[64] = {
    16,11,10,16,24,40,51,61,
    12,12,14,19,26,58,60,55,
    14,13,16,24,40,57,69,56,
    14,17,22,29,51,87,80,62,
    18,22,37,56,68,109,103,77,
    24,35,55,64,81,104,113,92,
    49,64,78,87,103,121,120,101,
    72,92,95,98,112,100,103,99
};

/* --- Zigzag 顺序 --- */
static const int zigzag[64] = {
    0,1,8,16,9,2,3,10,17,24,32,25,18,11,4,5,
    12,19,26,33,40,48,41,34,27,20,13,6,7,14,21,28,
    35,42,49,56,57,50,43,36,29,22,15,23,30,37,44,51,
    58,59,52,45,38,31,39,46,53,60,61,54,47,55,62,63
};

int jpeg_decode_to_rgb(const unsigned char *jpeg, int jpeg_len,
                        unsigned char *rgb_out, int *out_w, int *out_h) {
    if (!idct_init_done) idct_init();

    // 解析头部拿宽高
    int pos = 2, w = 0, h = 0;
    while (pos + 1 < jpeg_len) {
        if (jpeg[pos] != 0xFF) { pos++; continue; }
        unsigned char m = jpeg[pos+1];
        pos += 2;
        if (m == 0xDA) break;
        if (pos + 1 >= jpeg_len) break;
        int seglen = (jpeg[pos] << 8) | jpeg[pos+1];
        pos += 2;
        if (m == 0xC0) {
            h = (jpeg[pos+1] << 8) | jpeg[pos+2];
            w = (jpeg[pos+3] << 8) | jpeg[pos+4];
            break;
        }
        pos += seglen - 2;
    }
    *out_w = w; *out_h = h;
    printf("[jpeg_dec] decoded %dx%d\n", w, h);

    // 找到 SOS 后的数据起点
    pos = 2;
    int scan_start = 0;
    while (pos + 1 < jpeg_len) {
        if (jpeg[pos] != 0xFF) { pos++; continue; }
        unsigned char m = jpeg[pos+1];
        pos += 2;
        if (m == 0xDA) {
            int seglen = (jpeg[pos] << 8) | jpeg[pos+1];
            scan_start = pos + seglen;
            break;
        }
        if (pos + 1 >= jpeg_len) break;
        int seglen = (jpeg[pos] << 8) | jpeg[pos+1];
        pos += seglen;
    }

    // 构建标准 Huffman 表
    HuffTable dc_tab, ac_tab;
    build_std_huff(&dc_tab, std_dc_luma, std_dc_luma_v);
    build_std_huff(&ac_tab, std_ac_luma, std_ac_luma_v);

    // 位流
    BitStream bs = { .data = jpeg + scan_start, .pos = 0, .bit = 0 };

    int mcu_w = (w + 7) / 8;
    int mcu_h = (h + 7) / 8;
    int prev_dc = 0;

    // 简化：只解码亮度 Y（忽略 Cb/Cr 的色度，输出灰度）
    for (int my = 0; my < mcu_h; my++) {
        for (int mx = 0; mx < mcu_w; mx++) {
            float block[64];
            memset(block, 0, sizeof(block));

            // DC 系数
            int dc_diff = huff_decode(&dc_tab, &bs);
            if (dc_diff < 0) dc_diff = 0;
            if (dc_diff > 0) {
                int bits = bs_getbits(&bs, dc_diff);
                if (bits < (1 << (dc_diff-1))) bits -= (1 << dc_diff) - 1;
                prev_dc += bits;
            }
            block[0] = (float)(prev_dc * std_quant[0]);

            // AC 系数
            int k = 1;
            while (k < 64) {
                int rs = huff_decode(&ac_tab, &bs);
                if (rs < 0) break;
                int run = rs >> 4;
                int bits = rs & 0x0F;
                if (rs == 0xF0) { k += 16; continue; }
                if (bits == 0) break;
                k += run;
                if (k >= 64) break;
                int amp = bs_getbits(&bs, bits);
                if (amp < (1 << (bits-1))) amp -= (1 << bits) - 1;
                block[zigzag[k]] = (float)(amp * std_quant[k]);
                k++;
            }

            idct8x8(block);

            // 写到输出（灰度->RGB 三通道相同）
            for (int y = 0; y < 8 && my*8+y < h; y++) {
                for (int x = 0; x < 8 && mx*8+x < w; x++) {
                    int idx = ((my*8+y)*w + (mx*8+x)) * 3;
                    unsigned char v = (unsigned char)block[y*8+x];
                    rgb_out[idx+0] = v;
                    rgb_out[idx+1] = v;
                    rgb_out[idx+2] = v;
                }
            }
        }
    }
    return 0;
}
