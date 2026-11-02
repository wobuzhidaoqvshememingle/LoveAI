// pet_local_rdp.c - 本地远程桌面窗口
// AI 读这个窗口的内容，不直接读微信，微信检测不到
#include <windows.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "pet_local_rdp.h"
#include "dxgi_capture.h"
#include "jpeg_encode.h"

static HWND g_rdp_hwnd = NULL;
static HWND g_wechat_hwnd = NULL;
static int g_dxgi_inited = 0;
static int g_frame_w = 0, g_frame_h = 0;  // 记录当前帧宽高

// 找微信主窗口
static HWND find_wechat(void) {
    return FindWindowA("WeChatMainWndForPC", NULL);
}

int pet_local_rdp_init(void) {
    // 创建一个透明窗口，大小和微信聊天框差不多
    WNDCLASSA wc = {0};
    wc.lpfnWndProc = DefWindowProcA;
    wc.hInstance = GetModuleHandleA(NULL);
    wc.lpszClassName = "LoveAILocalRDP";
    RegisterClassA(&wc);

    g_rdp_hwnd = CreateWindowExA(
        WS_EX_LAYERED | WS_EX_TRANSPARENT | WS_EX_TOPMOST,
        "LoveAILocalRDP", "LoveAI-RDP",
        WS_POPUP,
        100, 100, 400, 600,
        NULL, NULL, GetModuleHandleA(NULL), NULL);

    if (!g_rdp_hwnd) { printf("[local_rdp] create failed\n"); return -1; }

    SetLayeredWindowAttributes(g_rdp_hwnd, RGB(0,0,0), 128, LWA_ALPHA);
    ShowWindow(g_rdp_hwnd, SW_SHOWNOACTIVATE);
    printf("[local_rdp] init ok hwnd=%p\n", g_rdp_hwnd);
    return 0;
}

int pet_local_rdp_track_wechat(void) {
    g_wechat_hwnd = find_wechat();
    if (!g_wechat_hwnd) { printf("[local_rdp] wechat not found\n"); return -1; }

    RECT rc;
    GetWindowRect(g_wechat_hwnd, &rc);
    int w = rc.right - rc.left;
    int h = rc.bottom - rc.top;

    // 把本地远程桌面窗口移到微信窗口正上方
    SetWindowPos(g_rdp_hwnd, HWND_TOPMOST,
                 rc.left, rc.top, w, h,
                 SWP_NOACTIVATE);

    printf("[local_rdp] tracking wechat at (%d,%d) %dx%d\n", rc.left, rc.top, w, h);
    return 0;
}

int pet_local_rdp_capture(unsigned char *buf, int buf_size) {
    // 优先 DXGI 截屏（rustdesk P1：CPU 0%，60fps）
    if (!g_dxgi_inited) {
        if (dxgi_capture_init() == 0) g_dxgi_inited = 1;
    }
    if (g_dxgi_inited) {
        // DXGI 返回 BGRA 4字节/像素
        int max_w = GetSystemMetrics(SM_CXSCREEN);
        int max_h = GetSystemMetrics(SM_CYSCREEN);
        unsigned char *bgra = (unsigned char*)malloc(max_w * max_h * 4);
        if (bgra) {
            int n = dxgi_capture_frame(bgra, max_w * max_h * 4);
            if (n > 0) {
                // BGRA -> RGB 转换
                int fw = max_w, fh = max_h;
                unsigned char *rgb = (unsigned char*)malloc(fw * fh * 3);
                if (rgb) {
                    for (int i = 0; i < fw * fh; i++) {
                        rgb[i*3+0] = bgra[i*4+2];  // R
                        rgb[i*3+1] = bgra[i*4+1];  // G
                        rgb[i*3+2] = bgra[i*4+0];  // B
                    }
                    int jpg_n = jpeg_encode_rgb(rgb, fw, fh, buf, buf_size);
                    free(rgb); free(bgra);
                    if (jpg_n > 0) {
                        printf("[local_rdp] DXGI %dx%d -> JPEG %d bytes\n", fw, fh, jpg_n);
                        return jpg_n;
                    }
                }
            }
            free(bgra);
        }
        printf("[local_rdp] DXGI fail, fallback GDI\n");
    }

    // 回退：GDI BitBlt + GetDIBits
    if (!g_rdp_hwnd) return -1;
    HDC hdc = GetDC(g_rdp_hwnd);
    if (!hdc) return -1;
    HDC mem = CreateCompatibleDC(hdc);
    RECT rc;
    GetClientRect(g_rdp_hwnd, &rc);
    int w = rc.right - rc.left;
    int h = rc.bottom - rc.top;
    g_frame_w = w; g_frame_h = h;

    HBITMAP bmp = CreateCompatibleBitmap(hdc, w, h);
    HGDIOBJ old = SelectObject(mem, bmp);
    BitBlt(mem, 0, 0, w, h, hdc, 0, 0, SRCCOPY);

    int rgb_size = w * h * 3;
    unsigned char *rgb = (unsigned char*)malloc(rgb_size);
    if (!rgb) { SelectObject(mem, old); DeleteObject(bmp); DeleteDC(mem); ReleaseDC(g_rdp_hwnd, hdc); return -1; }

    BITMAPINFO bmi = {0};
    bmi.bmiHeader.biSize = sizeof(BITMAPINFOHEADER);
    bmi.bmiHeader.biWidth = w;
    bmi.bmiHeader.biHeight = -h;
    bmi.bmiHeader.biPlanes = 1;
    bmi.bmiHeader.biBitCount = 24;
    bmi.bmiHeader.biCompression = BI_RGB;
    int rows = GetDIBits(mem, bmp, 0, h, rgb, &bmi, DIB_RGB_COLORS);

    SelectObject(mem, old);
    DeleteObject(bmp);
    DeleteDC(mem);
    ReleaseDC(g_rdp_hwnd, hdc);

    if (rows <= 0) { printf("[local_rdp] GetDIBits fail\n"); free(rgb); return -1; }

    for (int i = 0; i < w * h; i++) {
        unsigned char t = rgb[i*3+0];
        rgb[i*3+0] = rgb[i*3+2];
        rgb[i*3+2] = t;
    }

    int jpg_n = jpeg_encode_rgb(rgb, w, h, buf, buf_size);
    free(rgb);
    if (jpg_n <= 0) { printf("[local_rdp] jpeg encode fail\n"); return -1; }

    printf("[local_rdp] GDI %dx%d -> JPEG %d bytes\n", w, h, jpg_n);
    return jpg_n;
}

// 在本地远程桌面窗口点击，映射到下面微信的对应位置
int pet_local_rdp_click(int x, int y) {
    if (!g_wechat_hwnd) { printf("[local_rdp] wechat not tracked\n"); return -1; }

    RECT rc;
    GetWindowRect(g_wechat_hwnd, &rc);
    int abs_x = rc.left + x;
    int abs_y = rc.top + y;

    // 贝塞尔曲线移动鼠标（简化：直接 SetCursorPos + 随机延迟）
    SetCursorPos(abs_x, abs_y);
    Sleep(50 + rand() % 100);  // 模拟真人移动时间

    // 鼠标按下+释放
    mouse_event(MOUSEEVENTF_LEFTDOWN, abs_x, abs_y, 0, 0);
    Sleep(30 + rand() % 50);
    mouse_event(MOUSEEVENTF_LEFTUP, abs_x, abs_y, 0, 0);

    printf("[local_rdp] click at (%d,%d) -> wechat (%d,%d)\n", x, y, abs_x, abs_y);
    return 0;
}

// 在本地远程桌面窗口输入，映射到微信输入框
int pet_local_rdp_type(const char *text) {
    if (!g_wechat_hwnd) { printf("[local_rdp] wechat not tracked\n"); return -1; }

    // 先点击输入框（假设输入框在窗口下方 80% 位置）
    RECT rc;
    GetWindowRect(g_wechat_hwnd, &rc);
    int w = rc.right - rc.left;
    int h = rc.bottom - rc.top;
    pet_local_rdp_click(w/2, h*8/10);

    Sleep(100);

    // 逐字输入，随机间隔 100-300ms（模拟真人）
    for (const char *p = text; *p; p++) {
        // 简化：用 keybd_event 发字符
        SHORT vk = VkKeyScanA(*p);
        if (vk != -1) {
            keybd_event(vk & 0xFF, 0, 0, 0);
            keybd_event(vk & 0xFF, 0, KEYEVENTF_KEYUP, 0);
        }
        Sleep(100 + rand() % 200);
    }

    printf("[local_rdp] typed '%s' (%d chars)\n", text, (int)strlen(text));
    return 0;
}
