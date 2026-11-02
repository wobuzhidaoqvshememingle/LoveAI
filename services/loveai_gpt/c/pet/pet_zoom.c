// pet_zoom.c - Zoom It 屏幕放大
#include <windows.h>
#include <stdio.h>

void pet_zoom(int on) {
    SetProcessDPIAware();
    HDC dc = GetDC(NULL);
    SetStretchBltMode(dc, HALFTONE);
    ReleaseDC(NULL, dc);
    fprintf(stderr, "[zoom] enable=%d (DPI aware ready)\n", on);
}
