// pet_ocr.c - 框选区域截图 + Python OCR
#include <windows.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

// 截屏幕区域到 BMP
static int capture_bmp(int x, int y, int w, int h, const char *path) {
    HDC screen = GetDC(NULL);
    HDC mem = CreateCompatibleDC(screen);
    HBITMAP bmp = CreateCompatibleBitmap(screen, w, h);
    HGDIOBJ old = SelectObject(mem, bmp);
    BitBlt(mem, 0, 0, w, h, screen, x, y, SRCCOPY);

    BITMAPINFOHEADER bi = {0};
    bi.biSize = sizeof(bi);
    bi.biWidth = w;
    bi.biHeight = h;
    bi.biPlanes = 1;
    bi.biBitCount = 24;
    bi.biCompression = BI_RGB;
    int sz = w*h*3;
    BYTE *bits = malloc(sz);
    GetDIBits(mem, bmp, 0, h, bits, (BITMAPINFO*)&bi, DIB_RGB_COLORS);

    BITMAPFILEHEADER fh = {0};
    fh.bfType = 0x4D42;
    fh.bfOffBits = sizeof(fh) + sizeof(bi);
    fh.bfSize = fh.bfOffBits + sz;
    FILE *f = fopen(path, "wb");
    if (!f) { free(bits); return 0; }
    fwrite(&fh, 1, sizeof(fh), f);
    fwrite(&bi, 1, sizeof(bi), f);
    fwrite(bits, 1, sz, f);
    fclose(f);
    free(bits);

    SelectObject(mem, old);
    DeleteObject(bmp);
    DeleteDC(mem);
    ReleaseDC(NULL, screen);
    return 1;
}

// 调 Python OCR
static void run_ocr(const char *bmp, char *out, int outsz) {
    char cmd[512];
    snprintf(cmd, sizeof(cmd), ".venv\\Scripts\\python.exe tools\\ocr_extract.py %s", bmp);
    FILE *pipe = _popen(cmd, "r");
    if (!pipe) { strncpy(out, "(popen fail)", outsz); return; }
    out[0] = 0;
    while (fgets(out + strlen(out), outsz - strlen(out), pipe));
    _pclose(pipe);
    // 去尾换行
    int n = strlen(out);
    while (n>0 && (out[n-1]=='\n'||out[n-1]=='\r')) out[--n]=0;
}

char *pet_ocr_capture(int x, int y, int w, int h) {
    static char out[4096];
    const char *bmp = "scratch/region.bmp";
    if (!capture_bmp(x, y, w, h, bmp)) { strcpy(out, "(capture fail)"); return out; }
    fprintf(stderr, "[ocr] captured %d,%d %dx%d -> %s\n", x, y, w, h, bmp);
    run_ocr(bmp, out, sizeof(out));
    return out;
}

char *pet_ocr_get_wechat_preview(void) {
    // 假设微信窗口在屏幕左侧
    return pet_ocr_capture(100, 200, 400, 600);
}
