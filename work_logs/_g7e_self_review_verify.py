# -*- coding: utf-8 -*-
"""G7e-12 第4件 离线复盘回路验证。"""
import sys, os, sqlite3, tempfile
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
conn.execute("CREATE TABLE chat_messages(id INTEGER PRIMARY KEY AUTOINCREMENT, person_id TEXT, direction TEXT, content TEXT, msg_type TEXT DEFAULT 'text', emotion TEXT, emotion_score REAL, wechat_msg_id TEXT, created_at TEXT DEFAULT (datetime('now')), is_withdrawn INTEGER NOT NULL DEFAULT 0)")
# 种子：同一问题重复 3 次（答不准信号）+ 一个正常闲聊
for i in range(3):
    conn.execute("INSERT INTO chat_messages(person_id,direction,content,is_withdrawn,created_at) VALUES('p1','other',?,0,datetime('now'))",
                 ("恋爱中男生不主动找我是什么意思",))
conn.execute("INSERT INTO chat_messages(person_id,direction,content,is_withdrawn) VALUES('p1','other','今天天气不错',0)")
conn.commit()

db = DBShim(conn)
from services.self_review_loop import SelfReviewLoop

def fake_searcher(q):
    return [{"title": "男生不主动=可能忙/不确定", "url": "https://x.com/a",
             "content": "男生不主动找你可能是忙或不确定关系，建议观察回应质量",
             "source": "测试AI搜索"}]

loop = SelfReviewLoop(db, work_logs_dir="work_logs", web_searcher=fake_searcher)
res = loop.run()
print("=== repeated_count:", res["repeated_count"])
print("=== plans:")
for p in res["plans"]: print("   ", p["category"], "->", p["action"])
print("=== executed:", res["executed"])
print("=== report:", res["report"])
print("=== data_sources:", res["data_sources"])

# 记忆落库证据
rows = db.fetch_all("SELECT memory_type,category,source,importance,content FROM long_term_memory WHERE source='web_search'")
print("=== memory rows:")
for r in rows: print("   ", r["category"], r["source"], r["importance"], r["content"][:60])

print("\n=== report file content ===")
print(open(res["report"], encoding="utf-8").read())
os.remove(tmp)
print("DONE")
