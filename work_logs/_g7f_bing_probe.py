# -*- coding: utf-8 -*-
"""G7f-3 实测国内 Bing CN 搜索解析。"""
import sys, os, re
sys.path.insert(0, os.path.abspath("."))
import requests

H = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
q = "男生主动报备行程说明什么"
url = "https://cn.bing.com/search?q=" + requests.utils.quote(q)
r = requests.get(url, timeout=10, headers=H)
print("status:", r.status_code, "html_len:", len(r.text))
blocks = re.findall(r'<li class="b_algo".*?</li>', r.text, re.S)
print("b_algo blocks:", len(blocks))
clean = lambda x: re.sub(r"<[^>]+>", "", x or "").strip()
for b in blocks[:5]:
    t = re.search(r'<h2>.*?<a[^>]*href="([^"]+)"[^>]*>(.*?)</a>', b, re.S)
    s = re.search(r'<p[^>]*>(.*?)</p>', b, re.S)
    print("-", clean(t.group(2))[:50] if t else "?")
    print("  url=", (t.group(1)[:70] if t else "?"))
    print("  snip=", clean(s.group(1))[:100] if s else "?")
