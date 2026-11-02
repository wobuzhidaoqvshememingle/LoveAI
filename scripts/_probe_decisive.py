# -*- coding: utf-8 -*-
"""决定性探活：3 个候选 openrouter :free 模型，max_tokens=8，证明真出文本。
同时探活 pollinations / llm7（改前的 2 个零配置 provider）与 ollama（应死）。
凭据：env OPENROUTER_API_KEY。"""
import json, os, ssl, time, urllib.request, urllib.error

CTX = ssl.create_default_context()
KEY = os.environ.get("OPENROUTER_API_KEY", "")

def chat(base, model, key, timeout=20.0, max_tokens=8):
    body = json.dumps({"model": model,
                       "messages": [{"role": "user", "content": "say ok"}],
                       "max_tokens": max_tokens}).encode()
    req = urllib.request.Request(base + "/chat/completions", data=body, method="POST",
                                headers={"Authorization": "Bearer " + key,
                                         "Content-Type": "application/json"})
    s = time.time()
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=CTX) as r:
            d = json.loads(r.read().decode("utf-8", "replace"))
            c = (d.get("choices") or [{}])[0].get("message", {}).get("content")
            return f"HTTP {r.status} {round((time.time()-s)*1000)}ms content={c!r}"
    except urllib.error.HTTPError as e:
        return f"HTTPError {e.code} {round((time.time()-s)*1000)}ms {e.read().decode('utf-8','replace')[:160]}"
    except Exception as e:
        return f"EXC {type(e).__name__}: {e} {round((time.time()-s)*1000)}ms"

print("### A. openrouter 候选 :free 模型（key=" + ("len%d"%len(KEY) if KEY else "NONE")+"）###")
OR = "https://openrouter.ai/api/v1"
for m in ["cohere/north-mini-code:free",
          "liquid/lfm-2.5-2.6b:free",
          "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free"]:
    print(f"  {m:55} -> {chat(OR, m, KEY)}")

print("\n### B. pollinations（零配置，改前 provider#1）###")
print("  openai-fast ->", chat("https://text.pollinations.ai/openai", "openai-fast", "zero-config"))

print("\n### C. llm7（零配置，改前 provider#2）###")
print("  DeepSeek-V4-Flash-0731 ->", chat("https://api.llm7.io/v1", "DeepSeek-V4-Flash-0731", "zero-config"))

print("\n### D. ollama 本地（应死：未运行）###")
print("  loveai-qwen05b:latest ->", chat("http://127.0.0.1:11434/v1", "loveai-qwen05b:latest", "ollama", timeout=3.0))
