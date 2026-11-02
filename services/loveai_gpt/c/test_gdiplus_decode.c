/* test_gdiplus_decode.c - 用 GDI+ 真解码 JPEG 到 RGB，存 BMP */
#include <windows.h>
#include <gdiplus.h>
#include <stdio.h>
#include <wchar.h>
#pragma comment(lib, "gdiplus.lib")

int main() {
    GdiplusStartupInput si = {1};
    ULONG_PTR token;
    GdiplusStartup(&token, &si, NULL);

    // 加载 JPEG
    GpImage *img = NULL;
    GpStatus st = GdipLoadImageFromFile(L"output_from_c.jpg", &img);
    if (st != Ok) { printf("GdipLoadImage failed %d\n", st); return -1; }

    UINT w, h;
    GdipGetImageWidth(img, &w);
    GdipGetImageHeight(img, &h);
    printf("[gdiplus] image %ux%u\n", w, h);

    // 锁像素拿 RGB（JPEG image 本身就是 bitmap）
    GpRect rc = {0, 0, (INT)w, (INT)h};
    BitmapData bd;
    st = GdipBitmapLockBits((GpBitmap*)img, &rc, ImageLockModeRead, PixelFormat24bppRGB, &bd);
    if (st != Ok) { printf("LockBits failed %d\n", st); return -1; }

    printf("[gdiplus] stride=%d, scan0=%p\n", bd.Stride, bd.Scan0);

    // 存 BMP 文件
    HANDLE hFile = CreateFileW(L"..\\..\\..\\output\\decoded_by_c_gdiplus.bmp",
                                GENERIC_WRITE, 0, NULL, CREATE_ALWAYS, FILE_ATTRIBUTE_NORMAL, NULL);
    if (hFile == INVALID_HANDLE_VALUE) { printf("CreateFile failed\n"); return -1; }

    BITMAPFILEHEADER bfh = {0};
    bfh.bfType = 0x4D42; // BM
    bfh.bfOffBits = 54;
    bfh.bfSize = 54 + w * h * 3;
    BITMAPINFOHEADER bih = {0};
    bih.biSize = sizeof(BITMAPINFOHEADER);
    bih.biWidth = w;
    bih.biHeight = -(INT)h; // top-down
    bih.biPlanes = 1;
    bih.biBitCount = 24;
    bih.biCompression = BI_RGB;

    DWORD written;
    WriteFile(hFile, &bfh, 14, &written, NULL);
    WriteFile(hFile, &bih, 40, &written, NULL);
    // GDI+ BGR 顺序直接写（BMP 也是 BGR）
    WriteFile(hFile, bd.Scan0, bd.Stride * h, &written, NULL);
    CloseHandle(hFile);

    printf("[gdiplus] wrote BMP %ux%u, %d bytes\n", w, h, (int)(54 + w*h*3));

    GdipBitmapUnlockBits((GpBitmap*)img, &bd);
    GdipDisposeImage(img);
    GdiplusShutdown(token);
    return 0;
}
