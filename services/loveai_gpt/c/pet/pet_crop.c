// pet_crop.c - Crop And Lock 窗口裁剪
#include <windows.h>
#include <stdio.h>

void pet_crop_wechat(void) {
    HWND hwnd = FindWindowA("WeChatMainWndForPC", NULL);
    if (!hwnd) { fprintf(stderr, "[crop] wechat window not found\n"); return; }
    RECT r; GetWindowRect(hwnd, &r);
    fprintf(stderr, "[crop] wechat rect: %d,%d %dx%d\n",
        r.left, r.top, r.right-r.left, r.bottom-r.top);
    // 只显示聊天区域（左侧+顶部，去掉会话列表）
    SetWindowPos(hwnd, NULL, r.left, r.top, 400, r.bottom-r.top, SWP_NOZORDER);
    fprintf(stderr, "[crop] wechat cropped to 400px wide\n");
}
