/* test_decode_mem.c - 测试 jpeg_decode_mem 模块（从内存 JPEG 解码到 RGB） */
#include <stdio.h>
#include <stdlib.h>
#include "pet/jpeg_decode_gdiplus.h"

int main() {
    FILE *f = fopen("rdp_frame.jpg", "rb");
    if (!f) { printf("no rdp_frame.jpg\n"); return -1; }
    fseek(f, 0, SEEK_END);
    int jlen = ftell(f);
    fseek(f, 0, SEEK_SET);
    unsigned char *jpeg = (unsigned char*)malloc(jlen);
    fread(jpeg, 1, jlen, f);
    fclose(f);
    printf("[test] read %d bytes JPEG\n", jlen);

    unsigned char *rgb = (unsigned char*)calloc(4*1024*1024, 1);
    int w, h;
    int n = jpeg_decode_mem(jpeg, jlen, rgb, 4*1024*1024, &w, &h);
    printf("[test] jpeg_decode_mem returned %d, image %dx%d\n", n, w, h);

    if (n > 0) {
        // 写 BMP
        FILE *out = fopen("../../output/v4_decoded.bmp", "wb");
        unsigned char bfh[14] = {0x42,0x4D};
        int fsize = 54 + w*h*3;
        bfh[2]=fsize&0xFF; bfh[3]=(fsize>>8)&0xFF; bfh[4]=(fsize>>16)&0xFF; bfh[5]=(fsize>>24)&0xFF;
        bfh[10]=54;
        unsigned char bih[40] = {0};
        bih[0]=40;
        bih[4]=w&0xFF; bih[5]=(w>>8)&0xFF; bih[6]=(w>>16)&0xFF; bih[7]=(w>>24)&0xFF;
        int h2 = -h;
        bih[8]=h2&0xFF; bih[9]=(h2>>8)&0xFF; bih[10]=(h2>>16)&0xFF; bih[11]=(h2>>24)&0xFF;
        bih[12]=1; bih[14]=24;
        fwrite(bfh, 1, 14, out);
        fwrite(bih, 1, 40, out);
        fwrite(rgb, 1, w*h*3, out);
        fclose(out);
        printf("[test] wrote ../../output/v4_decoded.bmp (%dx%d, %d bytes)\n", w, h, fsize);
    }

    free(jpeg);
    free(rgb);
    jpeg_gdiplus_shutdown();
    return 0;
}
