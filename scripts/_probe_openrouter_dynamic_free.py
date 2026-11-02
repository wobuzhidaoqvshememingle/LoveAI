# -*- coding: utf-8 -*-
"""动态拉 OpenRouter 目录，找出当前 pricing 五维全 0 的真免费模型，
并挑几个发 max_tokens=1 chat 实测可调用。等价于 free_model_router._fetch_openrouter_free。"""
import json, os, ssl, time, urllib.request

KEY = os.environ.get("OPENROUTER_API_KEY", "")
BASE = "https://openrouter.ai/api/v1"
CTX = ssl.create_default_context()

def get(url, auth=False, timeout=15.0):
    hdr = {}
    if auth:
        hdr["Authorization"] = "Bearer " + KEY
    req = urllib.request.Request(url, headers=hdr)
    with urllib.request.urlopen(req, timeout=timeout, context=CTX) as r:
        return json.loads(r.read().decode("utf-8", "replace"))

def strictly_free(p):
    if not isinstance(p, dict):
        return False
    for k in ("prompt", "completion", "request", "input_cache_read", "input_cache_write"):
        try:
            if float(p.get(k, "0")) != 0.0:
                return False
        except (TypeError, ValueError):
            return False
    return True

t0 = time.time()
data = get(BASE + "/models")
models = data.get("data", [])
free = [m for m in models if strictly_free(m.get("pricing"))]
free_ids = sorted(m["id"] for m in free)
print(f"total={len(models)} strictly_free={len(free_ids)} in {round((time.time()-t0)*1000)}ms")
print("--- 真免费模型 id（前 30）---")
for i in free_ids[:30]:
    print("  ", i)

# 挑 5 个不同厂商的真免费模型做真实 chat 探活
picks = []
seen_vendor = set()
for mid in free_ids:
    v = mid.split("/")[0]
    if v not in seen_vendor:
        picks.append(mid); seen_vendor.add(v)
    if len(picks) >= 5:
        break

def chat(mid, timeout=20.0):
    body = json.dumps({"model": mid,
                       "messages": [{"role": "user", "content": "hi"}],
                       "max_tokens": 1}).encode("utf-8")
    req = urllib.request.Request(BASE + "/chat/completions", data=body, method="POST",
                                headers={"Authorization": "Bearer " + KEY,
                                         "Content-Type": "application/json"})
    s = time.time()
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=CTX) as r:
            d = json.loads(r.read().decode("utf-8", "replace"))
            c = (d.get("choices") or [{}])[0].get("message", {}).get("content")
            return f"HTTP {r.status} {round((time.time()-s)*1000)}ms {mid} content={c!r}"
    except urllib.error.HTTPError as e:
        det = e.read().decode("utf-8", "replace")[:200]
        return f"HTTPError {e.code} {round((time.time()-s)*1000)}ms {mid} {det}"
    except Exception as e:
        return f"EXC {type(e).__name__}: {e} {round((time.time()-s)*1000)}ms {mid}"

print("--- 真实 chat 探活（max_tokens=1）---")
import urllib.error
for p in picks:
    print("  ", chat(p))
