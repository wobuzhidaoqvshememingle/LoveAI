// local_gguf.h - L2 本地 GGUF 网关（ollama HTTP API）
#ifndef LOVEAI_LOCAL_GGUF_H
#define LOVEAI_LOCAL_GGUF_H

#ifdef __cplusplus
extern "C" {
#endif

// 探测 ollama 是否在线（http://localhost:11434）
int gguf_available(void);

// 调 ollama /api/generate，模型名从环境变量 LOVEAI_L2_MODEL 读（默认 qwen2.5:3b）
// 返回 malloc 的回复字符串（调用者 free），失败返回 NULL
char *gguf_generate(const char *prompt);

#ifdef __cplusplus
}
#endif

#endif
