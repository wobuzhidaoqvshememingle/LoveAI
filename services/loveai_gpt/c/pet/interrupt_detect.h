// interrupt_detect.h - 打断识别
#ifndef LOVEAI_INTERRUPT_H
#define LOVEAI_INTERRUPT_H
#ifdef __cplusplus
extern "C" {
#endif
typedef struct {
    int is_break;
    char action[16];  // "continue" / "stop_and_listen"
} InterruptResult;
InterruptResult interrupt_detect(const char *text);
#ifdef __cplusplus
}
#endif
#endif
