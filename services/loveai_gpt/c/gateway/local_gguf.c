// local_gguf.c - L2 本地 GGUF 网关（通过 curl.exe 调 ollama HTTP API）
#include "local_gguf.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <windows.h>

// 用 curl.exe 发 POST 请求，返回响应体（malloc，调用者 free）
static char *curl_post_json(const char *url, const char *json_body, int timeout_sec) {
    char cmd[2048];
    snprintf(cmd, sizeof(cmd),
        "curl -s -m %d -X POST \"%s\" -H \"Content-Type: application/json\" -d \"%s\"",
        timeout_sec, url, json_body);

    FILE *pipe = _popen(cmd, "rb");
    if (!pipe) return NULL;
    char *buf = malloc(65536);
    size_t n = fread(buf, 1, 65535, pipe);
    buf[n] = 0;
    _pclose(pipe);
    if (n == 0) { free(buf); return NULL; }
    return buf;
}

int gguf_available(void) {
    // curl http://localhost:11434/api/tags
    char cmd[512];
    snprintf(cmd, sizeof(cmd), "curl -s -m 3 http://localhost:11434/api/tags 2>nul");
    FILE *pipe = _popen(cmd, "rb");
    if (!pipe) return 0;
    char buf[256] = {0};
    fread(buf, 1, 255, pipe);
    _pclose(pipe);
    return strstr(buf, "\"models\"") != NULL;
}

char *gguf_generate(const char *prompt) {
    if (!gguf_available()) return NULL;
    const char *model = getenv("LOVEAI_L2_MODEL");
    if (!model) model = "qwen2.5:3b";

    // JSON body: {"model":"...","prompt":"...","stream":false}
    // 简单转义引号
    char json[2048];
    int j = 0;
    j += snprintf(json + j, sizeof(json) - j,
        "{\"model\":\"%s\",\"prompt\":\"", model);
    for (const char *p = prompt; *p && j < (int)sizeof(json) - 100; p++) {
        if (*p == '"' || *p == '\\') json[j++] = '\\';
        json[j++] = *p;
    }
    snprintf(json + j, sizeof(json) - j, "\",\"stream\":false}");

    char *resp = curl_post_json("http://localhost:11434/api/generate", json, 15);
    if (!resp) return NULL;

    // 从 ollama 响应里抽 "response":"..."
    // ollama 非流式响应: {"model":"...","created_at":"...","response":"...","done":true,...}
    const char *key = "\"response\":\"";
    const char *p = strstr(resp, key);
    if (!p) { free(resp); return NULL; }
    p += strlen(key);
    const char *e = strchr(p, '"');
    if (!e) { free(resp); return NULL; }
    int len = (int)(e - p);
    char *out = malloc(len + 1);
    memcpy(out, p, len);
    out[len] = 0;
    free(resp);
    return out;
}
