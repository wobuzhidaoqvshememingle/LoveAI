# -*- coding: utf-8 -*-
"""G7e-13 A1/A2/A3/A4 综合验证。"""
import sys, os, sqlite3, tempfile, time
sys.path.insert(0, os.path.abspath("."))


class DBShim:
    def __init__(self, conn): self.conn = conn
    def execute(self, sql, params=None):
        cur = self.conn.cursor(); cur.execute(sql, params or {}); self.conn.commit(); return cur
    def fetch_all(self, sql, params=None):
        cur = self.conn.cursor(); cur.execute(sql, params or {})
        cols = [d[0] for d in cur.description] if cur.description else []
        return [dict(zip(cols, row)) for row in cur.fetchall()]
    def fetch_one(self, sql, params=None):
        r = self.fetch_all(sql, params or {}); return r[0] if r else None


tmp = tempfile.mktemp(suffix=".db")
conn = sqlite3.connect(tmp)
db = DBShim(conn)

# ---- A1: source_ref 溯源 ----
from services.memory_service import MemoryService
mem = MemoryService(db=db)
mem.add_memory(person_id="p1", memory_type="fact", content="男生报备行程=在意",
               source="web_search", importance=0.5, source_ref="msg:1001")
mem.add_memory(person_id="p1", memory_type="fact", content="无出处的推断句",
               source="rule", importance=0.4)
rows = db.fetch_all("SELECT content,source,source_ref FROM long_term_memory WHERE person_id='p1'")
print("=== A1 source_ref 落库 ===")
for r in rows: print("   ", r["source_ref"], "|", r["content"][:20])
print("   provenance_rank msg:1001 =", MemoryService.provenance_rank("msg:1001"),
      "; url =", MemoryService.provenance_rank("https://x.com/a"),
      "; unattributed =", MemoryService.provenance_rank("unattributed"))

# ---- A3: 三通道兜底（搜索器全失败） ----
from services.web_search_service import WebSearchService
def boom(q): raise RuntimeError("network down")
svc = WebSearchService(free_ai_searcher=boom,
                       kb_retriever=lambda q: [], keyword_retriever=lambda q: [])
res = svc.search_with_fallback("恋爱中男生报备说明什么")
print("=== A3 三通道尝试 ===")
print("   ok=", res["ok"], "msg=", res.get("message"))
for c in res["channels"]: print("   通道:", c)

# ---- A2: 复盘报告带建议修复路径 ----
conn.execute("CREATE TABLE IF NOT EXISTS chat_messages(id INTEGER PRIMARY KEY AUTOINCREMENT, person_id TEXT, direction TEXT, content TEXT, msg_type TEXT DEFAULT 'text', emotion TEXT, emotion_score REAL, wechat_msg_id TEXT, created_at TEXT DEFAULT (datetime('now')), is_withdrawn INTEGER NOT NULL DEFAULT 0)")
for i in range(3):
    conn.execute("INSERT INTO chat_messages(person_id,direction,content,is_withdrawn) VALUES('p1','other','男生不主动找我为什么',0)")
conn.commit()
from services.self_review_loop import SelfReviewLoop
def fake_s(q): return [{"title":"x","url":"https://x.com/a","content":"男生不主动=忙/不确定","source":"t"}]
loop = SelfReviewLoop(db, work_logs_dir="work_logs", web_searcher=fake_s, memory=mem)
out = loop.run()
print("=== A2 修复路径 ===")
for p in out["plans"]: print("   ", p["category"], "->", p["repair_path"])
print("   报告:", out["report"])

# ---- A4: persona TTL 缓存 ----
conn.execute("CREATE TABLE IF NOT EXISTS persons(id TEXT PRIMARY KEY, soul_path TEXT)")
conn.execute("INSERT OR REPLACE INTO persons(id,soul_path) VALUES('p1','soul/蛋卷.json')")
conn.commit()
from services.analysis_orchestrator import AnalysisOrchestrator
o = AnalysisOrchestrator(db=db)
r1 = o._load_persona_from_db("p1"); hit1 = o._persona_cache.get("p1")
r2 = o._load_persona_from_db("p1")
print("=== A4 TTL 缓存 ===")
print("   两次结果相同:", r1 == r2, "结果:", r1, "缓存存在:", hit1 is not None)
os.remove(tmp)
print("DONE")
