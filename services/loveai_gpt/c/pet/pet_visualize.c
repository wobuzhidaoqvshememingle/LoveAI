// pet_visualize.c - Mouse Highlighter
#include <windows.h>
#include <stdio.h>

void pet_visualize_click(int x, int y) {
    HDC dc = GetDC(NULL);
    HPEN pen = CreatePen(PS_SOLID, 4, RGB(255,0,0));
    HGDIOBJ old = SelectObject(dc, pen);
    SelectObject(dc, GetStockObject(NULL_BRUSH));
    Ellipse(dc, x-20, y-20, x+20, y+20);
    SelectObject(dc, old);
    DeleteObject(pen);
    ReleaseDC(NULL, dc);
    fprintf(stderr, "[visualize] click at (%d,%d)\n", x, y);
}
