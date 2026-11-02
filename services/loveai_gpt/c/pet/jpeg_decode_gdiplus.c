// jpeg_decode_gdiplus.c - C 侧 GDI+ JPEG 解码真实现
#include <windows.h>
#include <gdiplus.h>
#include <shlwapi.h>
#include <stdio.h>
#include <stdlib.h>
#include "jpeg_decode_gdiplus.h"

#pragma comment(lib, "gdiplus.lib")
#pragma comment(lib, "shlwapi.lib")

static ULONG_PTR g_gdiplus_token = 0;
static int g_gdiplus_inited = 0;

int jpeg_gdiplus_init(void) {
    if (g_gdiplus_inited) return 0;
    GdiplusStartupInput si = {1};
    GpStatus st = GdiplusStartup(&g_gdiplus_token, &si, NULL);
    if (st != Ok) {
        printf("[jpeg_gdiplus] GdiplusStartup failed: %d\n", st);
        return -1;
    }
    g_gdiplus_inited = 1;
    printf("[jpeg_gdiplus] GDI+ initialized\n");
    return 0;
}

void jpeg_gdiplus_shutdown(void) {
    if (g_gdiplus_inited) {
        GdiplusShutdown(g_gdiplus_token);
        g_gdiplus_inited = 0;
    }
}

int jpeg_decode_mem(const unsigned char *jpeg_data, int jpeg_len,
                    unsigned char *rgb_out, int rgb_buf_size,
                    int *out_w, int *out_h) {
    if (!g_gdiplus_inited) {
        if (jpeg_gdiplus_init() != 0) return -1;
    }

    // 从内存创建 IStream
    IStream *stm = SHCreateMemStream(jpeg_data, jpeg_len);
    if (!stm) {
        printf("[jpeg_gdiplus] SHCreateMemStream failed\n");
        return -1;
    }

    GpImage *img = NULL;
    GpStatus st = GdipLoadImageFromStream(stm, &img);
    stm->lpVtbl->Release(stm);
    if (st != Ok) {
        printf("[jpeg_gdiplus] GdipLoadImageFromStream failed: %d\n", st);
        return -1;
    }

    UINT w, h;
    GdipGetImageWidth(img, &w);
    GdipGetImageHeight(img, &h);
    *out_w = (int)w;
    *out_h = (int)h;

    int needed = (int)(w * h * 3);
    if (needed > rgb_buf_size) {
        printf("[jpeg_gdiplus] rgb buffer too small: need %d, have %d\n", needed, rgb_buf_size);
        GdipDisposeImage(img);
        return -1;
    }

    GpRect rc = {0, 0, (INT)w, (INT)h};
    BitmapData bd;
    st = GdipBitmapLockBits((GpBitmap*)img, &rc, ImageLockModeRead, PixelFormat24bppRGB, &bd);
    if (st != Ok) {
        printf("[jpeg_gdiplus] LockBits failed: %d\n", st);
        GdipDisposeImage(img);
        return -1;
    }

    // BGR -> RGB
    unsigned char *src = (unsigned char*)bd.Scan0;
    int stride = bd.Stride;
    for (UINT y = 0; y < h; y++) {
        for (UINT x = 0; x < w; x++) {
            int si = y * stride + x * 3;
            int di = (y * w + x) * 3;
            rgb_out[di+0] = src[si+2];
            rgb_out[di+1] = src[si+1];
            rgb_out[di+2] = src[si+0];
        }
    }

    GdipBitmapUnlockBits((GpBitmap*)img, &bd);
    GdipDisposeImage(img);

    printf("[jpeg_gdiplus] decoded %dx%d -> %d bytes RGB\n", w, h, needed);
    return needed;
}
