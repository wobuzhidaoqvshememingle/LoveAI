# -*- coding: utf-8 -*-
"""G7f-3 端到端：国内 Bing CN 真搜 + 落库 source=web_search。"""
import sys, os, sqlite3, json
sys.path.insert(0, os.path.abspath("."))
from services.web_search_service import WebSearchService, bing_cn_search

# 1) 真搜
print("=== 1) bing_cn 直连真搜 ===")
res = bing_cn_search("恋爱中男生主动报备行程说明什么")
print("结果条数:", len(res))
for r in res[:3]:
    print(" -", r["title"][:40])
    print("   url:", r["url"][:60])
    print("   snip:", r["content"][:80])

# 2) 走 WebSearchService 链路并落库
class DBShim:
    def __init__(self, c): self.c = c
    def execute(self, sql, p=None):
        cur = self.c.cursor(); cur.execute(sql, p or {}); self.c.commit(); return cur
    def fetch_all(self, sql, p=None):
        cur = self.c.cursor(); cur.execute(sql, p or {})
        cols = [d[0] for d in cur.description] if cur.description else []
        return [dict(zip(cols, x)) for x in cur.fetchall()]
    def fetch_one(self, sql, p=None):
        r = self.fetch_all(sql, p or {}); return r[0] if r else None

conn = sqlite3.connect(":memory:")
db = DBShim(conn)
svc = WebSearchService(config={"web.autofill.enabled": True, "web.autofill.threshold": 2})
oc = svc.retrieve_or_autofill("恋爱中男生主动报备行程说明什么")
print("\n=== 2) WebSearchService 链路 used_web:", oc.used_web, "web条数:", oc.counts["web"])

from services.memory_service import MemoryService
mem = MemoryService(db=db)
sunk = 0
for r in oc.results:
    if r.retrieved_via == "web_ai":
        mem.add_memory(person_id="g7f_test", memory_type="fact",
                       category="web_knowledge",
                       content=f"[web搜索] Q=恋爱中男生主动报备行程说明什么 | {r.title}：{(r.content or '')[:120]}",
                       source="web_search", importance=0.5, source_ref=r.url)
        sunk += 1
print("=== 3) 落库 source=web_search 行数:", sunk)
rows = db.fetch_all("SELECT source,importance,source_ref,substr(content,1,50) FROM long_term_memory WHERE source='web_search'")
for x in rows[:3]:
    print("   ", x["source"], x["importance"], x["source_ref"][:40], x[3])
print("DONE")
