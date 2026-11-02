// selfcheck.h - 环境能力探测
#ifndef LOVEAI_SELFCHECK_H
#define LOVEAI_SELFCHECK_H

#ifdef __cplusplus
extern "C" {
#endif

typedef struct {
    int has_ocr;
    int has_rdp;
    int has_model;
    int has_ollama;
    int has_deepseek;
} CapabilityReport;

CapabilityReport selfcheck_run(void);
void selfcheck_print(const CapabilityReport *r, char *buf, int bufsz);

#ifdef __cplusplus
}
#endif

#endif
