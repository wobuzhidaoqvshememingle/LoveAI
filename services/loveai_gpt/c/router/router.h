// router.h - 动态路由 + 弦外之音 + 信息失真诊断（预留接口，未实现）
#ifndef LOVEAI_ROUTER_H
#define LOVEAI_ROUTER_H

typedef enum {
    ROUTE_DIALOGUE = 0,
    ROUTE_EMOTION = 1,
    ROUTE_PERSONA = 2,
    ROUTE_FALLBACK = 3
} RouteTarget;

// 根据输入决定走哪个模块
RouteTarget router_route(const char *input);

// 弦外之音理解：分析语气/选词/省略，先直接返回原 prompt
const char* read_between_lines(const char *prompt);

// 信息失真诊断：分编码/信道/解码三层，先返回"无失真"
const char* diagnose_distortion(const char *prompt);

#endif
