/* bezier_mouse.c - 贝塞尔曲线鼠标移动（rustdesk P1）
 * 直线移动太假，被微信风控识别。用贝塞尔曲线+随机间隔模拟真人。
 */
#include <windows.h>
#include <stdio.h>
#include <stdlib.h>
#include <math.h>
#include "bezier_mouse.h"

static float randf(void) { return (float)rand() / (float)RAND_MAX; }

int bezier_mouse_move(int x1, int y1, int x2, int y2) {
    // 生成 2 个随机控制点（在起点终点之间的随机位置）
    float cx1 = x1 + randf() * (x2 - x1) * 0.5f + randf() * 50 - 25;
    float cy1 = y1 + randf() * (y2 - y1) * 0.5f + randf() * 50 - 25;
    float cx2 = x1 + randf() * (x2 - x1) * 0.5f + randf() * 50 - 25;
    float cy2 = y1 + randf() * (y2 - y1) * 0.5f + randf() * 50 - 25;

    int steps = 20 + (int)(randf() * 20);  // 20-40 步
    printf("[bezier] move (%d,%d)->(%d,%d) steps=%d\n", x1, y1, x2, y2, steps);

    for (int i = 1; i <= steps; i++) {
        float t = (float)i / (float)steps;
        float mt = 1.0f - t;
        // 三次贝塞尔：B(t) = (1-t)^3 P0 + 3(1-t)^2 t P1 + 3(1-t) t^2 P2 + t^3 P3
        float x = mt*mt*mt*x1 + 3*mt*mt*t*cx1 + 3*mt*t*t*cx2 + t*t*t*x2;
        float y = mt*mt*mt*y1 + 3*mt*mt*t*cy1 + 3*mt*t*t*cy2 + t*t*t*y2;
        SetCursorPos((int)x, (int)y);
        Sleep(5 + (int)(randf() * 10));  // 5-15ms 随机延迟
    }
    return 0;
}

int bezier_mouse_click(int x, int y) {
    POINT cur;
    GetCursorPos(&cur);
    bezier_mouse_move(cur.x, cur.y, x, y);
    Sleep(100 + (int)(randf() * 200));  // 100-300ms 随机延迟
    mouse_event(MOUSEEVENTF_LEFTDOWN, 0, 0, 0, 0);
    mouse_event(MOUSEEVENTF_LEFTUP, 0, 0, 0, 0);
    printf("[bezier] click at (%d,%d)\n", x, y);
    return 0;
}
