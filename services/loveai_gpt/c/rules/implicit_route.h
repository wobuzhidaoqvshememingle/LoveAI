// implicit_route.h - 隐式路线预判（引导线/反制线/ex线）
#ifndef LOVEAI_IMPLICIT_ROUTE_H
#define LOVEAI_IMPLICIT_ROUTE_H

#ifdef __cplusplus
extern "C" {
#endif

typedef struct {
    char line[16];        // "guide" / "counter" / "ex"
    double confidence;     // 0-1
    char reason[128];
} RouteDecision;

RouteDecision implicit_route_decide(const char *msg);

#ifdef __cplusplus
}
#endif

#endif
