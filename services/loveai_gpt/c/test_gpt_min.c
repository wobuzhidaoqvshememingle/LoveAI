/* test_gpt_min.c - 最小化 GPT 推理测试 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>

#define V 4420
#define D 384
#define L 6
#define BLOCK 384

static float *wte, *wpe;
static float *lw[L][12];
static float *lnfw, *lnfb;

static int load_w(const char *path) {
    FILE *f = fopen(path, "rb");
    if (!f) { printf("no file\n"); return -1; }
    char magic[7] = {0};
    fread(magic, 1, 6, f);
    printf("[w] magic=%.6s\n", magic);
    int v,d,l,b,n;
    fread(&v,4,1,f); fread(&d,4,1,f); fread(&l,4,1,f); fread(&b,4,1,f); fread(&n,4,1,f);
    printf("[w] V=%d D=%d L=%d n=%d\n", v,d,l,n);

    int tlen;
    fread(&tlen,4,1,f); wte = malloc(tlen*4); fread(wte,4,tlen,f);
    printf("[w] wte %d floats\n", tlen);
    fread(&tlen,4,1,f); wpe = malloc(tlen*4); fread(wpe,4,tlen,f);
    printf("[w] wpe %d floats\n", tlen);
    for (int i=0;i<L;i++) for (int j=0;j<12;j++) {
        fread(&tlen,4,1,f); lw[i][j] = malloc(tlen*4); fread(lw[i][j],4,tlen,f);
    }
    printf("[w] layers loaded\n");
    fread(&tlen,4,1,f); lnfw = malloc(tlen*4); fread(lnfw,4,tlen,f);
    fread(&tlen,4,1,f); lnfb = malloc(tlen*4); fread(lnfb,4,tlen,f);
    fclose(f);
    printf("[w] done\n");
    return 0;
}

int main() {
    printf("[main] start\n");
    load_w("../../../models/loveai_gpt/weights_c_v4.bin");
    printf("[main] weights loaded OK\n");
    return 0;
}
