// probe_detect.h - 试探与反试探
#ifndef LOVEAI_PROBE_H
#define LOVEAI_PROBE_H
#ifdef __cplusplus
extern "C" {
#endif
typedef struct { int is_probe; char type[32]; } ProbeResult;
ProbeResult probe_detect(const char *msg);
#ifdef __cplusplus
}
#endif
#endif
