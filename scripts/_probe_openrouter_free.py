# -*- coding: utf-8 -*-
"""真实健康探测：用 stdlib urllib 打 OpenRouter :free 模型 chat 端点。
凭据来源：环境变量 OPENROUTER_API_KEY（providers.toml 里 ${OPENROUTER_API_KEY} 引用的同一个）。
只发 max_tokens=1 的 'hi'，与 free_model_router._probe_one 等价。
"""
import json, os, ssl, sys, time, urllib.request, urllib.error

KEY = os.environ.get("OPENROUTER_API_KEY", "")
BASE = "https://openrouter.ai/api/v1"
MODELS = [
    "deepseek/deepseek-chat-v3-0324:free",
    "meta-llama/llama-3.3-70b-instruct:free",
    "qwen/qwen-2.5-72b-instruct:free",
]

def probe(model, timeout=15.0):
    body = json.dumps({
        "model": model,
        "messages": [{"role": "user", "content": "hi"}],
        "max_tokens": 1,
    }).encode("utf-8")
    req = urllib.request.Request(
        BASE + "/chat/completions", data=body, method="POST",
        headers={"Authorization": "Bearer " + KEY,
                 "Content-Type": "application/json"})
    ctx = ssl.create_default_context()
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=ctx) as r:
            dt = round((time.time() - t0) * 1000)
            data = json.loads(r.read().decode("utf-", "replace"))
            txt = (data.get("choices") or [{}])[0].get("message", {}).get("content")
            return f"HTTP {r.status} in {dt}ms model={model} content={txt!r}"
    except urllib.error.HTTPError as e:
        dt = round((time.time() - t0) * 1000)
        detail = e.read().decode("utf-8", "replace")[:300]
        return f"HTTPError {e.code} in {dt}ms model={model} body={detail}"
    except Exception as e:
        dt = round((time.time() - t0) * 1000)
        return f"EXC {type(e).__name__}: {e} in {dt}ms model={model}"

print(f"OPENROUTER_API_KEY present={bool(KEY)} len={len(KEY)} tail4={KEY[-4:] if KEY else ''}")
# 1) 先打公开目录（免 key），确认网络通
t0 = time.time()
try:
    with urllib.request.urlopen(BASE + "/models", timeout=10) as r:
        n = len(json.loads(r.read().decode("utf-8", "replace")).get("data", []))
    print(f"directory /models HTTP {r.status} models={n} in {round((time.time()-t0)*1000)}ms")
except Exception as e:
    print(f"directory /models EXC {type(e).__name__}: {e}")
# 2) 逐个 :free 模型真实 chat 探活
for m in MODELS:
    print(probe(m))
