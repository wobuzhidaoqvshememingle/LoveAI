import json, ssl, urllib.request, urllib.error
CTX = ssl.create_default_context()
def get(url, timeout=15.0):
    try:
        with urllib.request.urlopen(url, timeout=timeout, context=CTX) as r:
            return r.status, r.read().decode("utf-8","replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8","replace")[:500]
    except Exception as e:
        return "EXC", f"{type(e).__name__}: {e}"

st, body = get("https://api.llm7.io/v1/models")
print("llm7 /models ->", st)
try:
    d = json.loads(body)
    ids = [m.get("id") for m in d.get("data", [])]
    print("model count =", len(ids))
    for i in ids[:40]:
        print("  ", i)
except Exception:
    print(body[:800])