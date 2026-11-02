// pet_window.c - 窗口置顶 + 布局控制
#include <windows.h>
#include <stdio.h>
#include <string.h>

void pet_window_always_on_top(int on) {
    HWND hwnd = GetForegroundWindow();
    if (!hwnd) { fprintf(stderr, "[window] no hwnd\n"); return; }
    SetWindowPos(hwnd, on?HWND_TOPMOST:HWND_NOTOPMOST, 0,0,0,0, SWP_NOMOVE|SWP_NOSIZE);
    fprintf(stderr, "[window] always_on_top=%d\n", on);
}

void pet_window_layout(const char *zone) {
    int sw = GetSystemMetrics(SM_CXSCREEN), sh = GetSystemMetrics(SM_CYSCREEN);
    int w = 200, h = 200, x = 0, y = 0;
    if (strcmp(zone, "top_right")==0) { x=sw-w; y=0; }
    else if (strcmp(zone, "top_left")==0) { x=0; y=0; }
    else if (strcmp(zone, "bottom_left")==0) { x=0; y=sh-h; }
    else if (strcmp(zone, "bottom_right")==0) { x=sw-w; y=sh-h; }
    else if (strcmp(zone, "full")==0) { x=0; y=0; w=sw; h=sh; }
    fprintf(stderr, "[window] layout=%s at (%d,%d) %dx%d\n", zone, x, y, w, h);
}
