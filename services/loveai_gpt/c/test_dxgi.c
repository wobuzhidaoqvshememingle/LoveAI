/* test_dxgi.c - 单独测 DXGI init */
#include <stdio.h>
#include "pet/dxgi_capture.h"

int main() {
    printf("[test] calling dxgi_capture_init...\n");
    int r = dxgi_capture_init();
    printf("[test] init returned %d\n", r);
    return 0;
}
