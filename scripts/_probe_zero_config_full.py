# -*- coding: utf-8 -*-
"""摸清 llm7 / pollinations 全部内置模型的真实存活，决定 provider 可用性。"""
import json, os, ssl, time, urllib.request, urllib.error
CTX = ssl.create_default_context()
def chat(base, model, key="zero-config", timeout=15.0, max_tokens=8):
    body = json.dumps({"model": model,
                       "messages": [{"role": "user", "content": "say ok"}],
                       "max_tokens": max_tokens}).encode()
    req = urllib.request.Request(base + "/chat/completions", data=body, method="POST",
                                headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"})
    s = time.time()
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=CTX) as r:
            d = json.loads(r.read().decode("utf-8", "replace"))
            c = (d.get("choices") or [{}])[0].get("message", {}).get("content")
            return f"HTTP {r.status} {round((time.time()-s)*1000)}ms content={c!r}"
    except urllib.error.HTTPError as e:
        return f"HTTPError {e.code} {round((time.time()-s)*1000)}ms {e.read().decode('utf-8','replace')[:140]}"
    except Exception as e:
        return f"EXC {type(e).__name__}: {e} {round((time.time()-s)*1000)}ms"

print("### llm7 all models (base=https://api.llm7.io/v1) ###")
for m in ["DeepSeek-V4-Flash-0731", "gpt-4o-mini", "claude-3-5-sonnet", "llama-3.3-70b"]:
    print(f"  {m:30} -> {chat('https://api.llm7.io/v1', m)}")

print("\n### pollinations all models (base=https://text.pollinations.ai/openai) ###")
for m in ["openai-fast", "openai", "llama", "mistral"]:
    print(f"  {m:15} -> {chat('https://text.pollinations.ai/openai', m)}")
