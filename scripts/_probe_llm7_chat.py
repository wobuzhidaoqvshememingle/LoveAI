import json, ssl, time, urllib.request, urllib.error
CTX = ssl.create_default_context()
def chat(model, timeout=15.0, max_tokens=8):
    body = json.dumps({"model": model,
                       "messages":[{"role":"user","content":"say ok"}],
                       "max_tokens":max_tokens}).encode()
    req = urllib.request.Request("https://api.llm7.io/v1/chat/completions", data=body, method="POST",
        headers={"Authorization":"Bearer zero-config","Content-Type":"application/json"})
    s=time.time()
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=CTX) as r:
            d=json.loads(r.read().decode("utf-8","replace"))
            c=(d.get("choices") or [{}])[0].get("message",{}).get("content")
            return f"HTTP {r.status} {round((time.time()-s)*1000)}ms content={c!r}"
    except urllib.error.HTTPError as e:
        return f"HTTPError {e.code} {round((time.time()-s)*1000)}ms {e.read().decode('utf-8','replace')[:120]}"
    except Exception as e:
        return f"EXC {type(e).__name__}: {e} {round((time.time()-s)*1000)}ms"
for m in ["deepseek-v4-flash:0731","DeepSeek-V4.1-Flash","chroma-v.46-flash","gemma4:31b","glm-5.2","gpt-5.6-luna"]:
    print(f"  {m:28} -> {chat(m)}")