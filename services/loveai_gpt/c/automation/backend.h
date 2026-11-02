// backend.h - 自动化后端抽象层（现在=rdp_server，以后=vPhone）
#ifndef LOVEAI_BACKEND_H
#define LOVEAI_BACKEND_H
#ifdef __cplusplus
extern "C" {
#endif

typedef struct {
    int w, h;
    unsigned char *pixels;  // RGB
} BackendFrame;

// 获取一帧（现在从 rdp shared_memory，以后从 vPhone 截屏）
BackendFrame backend_get_frame(void);

// 点击
void backend_click(int x, int y);

// 打字
void backend_type(const char *text);

// 截图确认
void backend_screenshot_confirm(void);

// 当前后端名
const char *backend_name(void);

#ifdef __cplusplus
}
#endif
#endif
