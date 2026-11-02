// backend_test.c
#include <stdio.h>
#include "backend.h"
int main(void) {
    printf("=== backend 抽象层测试 ===\n");
    printf("当前后端: %s\n", backend_name());
    BackendFrame f = backend_get_frame();
    printf("frame: %dx%d\n", f.w, f.h);
    backend_click(100, 200);
    backend_type("你好");
    backend_screenshot_confirm();
    printf("=== 完成（换 vPhone 时只需改 backend.c 内部实现）===\n");
    return 0;
}
