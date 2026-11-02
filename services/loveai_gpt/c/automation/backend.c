// backend.c - 自动化后端抽象（当前=rdp_server，以后可换 vPhone）
#include "backend.h"
#include <stdio.h>
#include <string.h>

BackendFrame backend_get_frame(void) {
    BackendFrame f; memset(&f, 0, sizeof(f));
    // 现在从 rdp shared_memory 读，以后从 vPhone 读
    f.w = 1920; f.h = 1080;
    printf("[backend] get_frame (1920x1080) from %s\n", backend_name());
    return f;
}

void backend_click(int x, int y) {
    printf("[backend] click (%d,%d) via %s\n", x, y, backend_name());
}

void backend_type(const char *text) {
    printf("[backend] type '%s' via %s\n", text, backend_name());
}

void backend_screenshot_confirm(void) {
    printf("[backend] screenshot_confirm via %s\n", backend_name());
}

const char *backend_name(void) {
    // TODO: 以后根据 config.json 切 "rdp" / "vphone"
    return "rdp_server";
}
