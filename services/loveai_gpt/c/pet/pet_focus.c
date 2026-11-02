// pet_focus.c - Find My Mouse 注意力引导
#include <windows.h>
#include <stdio.h>

void pet_focus_flash(void) {
    int sw = GetSystemMetrics(SM_CXSCREEN), sh = GetSystemMetrics(SM_CYSCREEN);
    HDC dc = GetDC(NULL);
    for (int i=0; i<3; i++) {
        // 画一个黄色框闪一下
        HPEN pen = CreatePen(PS_SOLID, 8, RGB(255,255,0));
        HGDIOBJ old = SelectObject(dc, pen);
        Rectangle(dc, sw/2-100, sh/2-50, sw/2+100, sh/2+50);
        SelectObject(dc, old);
        DeleteObject(pen);
        Sleep(200);
        InvalidateRect(NULL, NULL, TRUE);
        Sleep(200);
    }
    ReleaseDC(NULL, dc);
    fprintf(stderr, "[focus] flashed 3x at center\n");
}
