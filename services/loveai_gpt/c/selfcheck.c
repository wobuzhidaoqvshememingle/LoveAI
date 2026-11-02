// selfcheck.c - 环境能力探测
#include "selfcheck.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <windows.h>

CapabilityReport selfcheck_run(void) {
    CapabilityReport r;
    memset(&r, 0, sizeof(r));
    // OCR：pytesseract 可调用（简单检测 tesseract.exe 是否在 PATH）
    r.has_ocr = (system("where tesseract >nul 2>&1") == 0) ? 1 : 0;
    // RDP：rdp_client 窗口存在（找 "LoveAI Remote View"）
    // 简化：检查进程
    r.has_rdp = (system("tasklist /FI \"IMAGENAME eq python.exe\" | findstr python >nul 2>&1") == 0) ? 1 : 0;
    // 模型文件
    r.has_model = (GetFileAttributesA("models/loveai_gpt/config.json") != INVALID_FILE_ATTRIBUTES);
    // ollama
    r.has_ollama = (system("curl -s http://localhost:11434/api/tags >nul 2>&1") == 0) ? 1 : 0;
    // DeepSeek auth
    r.has_deepseek = getenv("DEEPSEEK_AUTH") ? 1 : 0;
    return r;
}

void selfcheck_print(const CapabilityReport *r, char *buf, int bufsz) {
    snprintf(buf, bufsz,
        "环境探测: OCR=%s RDP=%s 模型=%s ollama=%s 云端=%s",
        r->has_ocr ? "Y" : "N",
        r->has_rdp ? "Y" : "N",
        r->has_model ? "Y" : "N",
        r->has_ollama ? "Y" : "N",
        r->has_deepseek ? "Y" : "N");
}
