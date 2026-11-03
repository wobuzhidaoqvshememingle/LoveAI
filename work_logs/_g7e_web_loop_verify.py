# -*- coding: utf-8 -*-
"""G7e-12 离线验证：web 知识缺口自驱闭环（规则/本地优先/联网触发/落库）。"""
import sys, sqlite3, tempfile, os
sys.path.insert(0, os.path.abspath("."))
from services.analysis_orchestrator import AnalysisOrchestrator


class DBShim:
    """包 sqlite3，提供 MemoryService 需要的 execute/fetch_all/fetch_one。"""
    def __init__(self, path):
        self.conn = sqlite3.connect(path)
    def execute(self, sql, params=None):
        cur = self.conn.cursor()
        cur.execute(sql, params or {})
        self.conn.commit()
        return cur
    def fetch_all(self, sql, params=None):
        cur = self.conn.cursor(); cur.execute(sql, params or {})
        cols = [d[0] for d in cur.description] if cur.description else []
        return [dict(zip(cols, row)) for row in cur.fetchall()]
    def fetch_one(self, sql, params=None):
        r = self.fetch_all(sql, params or {})
        return r[0] if r else None


tmp = tempfile.mktemp(suffix=".db")
db = DBShim(tmp)
orch = AnalysisOrchestrator(db=db, config={"llm.free.web_search.enabled": True,
                                            "web.autofill.threshold": 2})

# 规则触发
print("[1] 事实疑问规则:")
print("    '恋爱中男生主动报备行程说明什么' ->", orch._is_factual_question("恋爱中男生主动报备行程说明什么"))
print("    '哈哈好的' ->", orch._is_factual_question("哈哈好的"))

# 注入假搜索器：本地无命中时会被调
import services.web_search_service as wss
def fake_searcher(q):
    return [{"title": "报备行程=安全感与在意", "url": "https://example.com/a",
             "content": "男生主动报备行程通常说明重视关系、给安全感",
             "source": "测试AI搜索"}]
wss.default_free_ai_searcher = fake_searcher  # 覆盖默认（真搜卡外部）
wss.default_kb_retriever = lambda q: []
wss.default_keyword_retriever = lambda q: []

print("[2] 本地无命中 -> 触发联网 -> 落库:")
info = orch._web_knowledge_step("test_pid", "恋爱中男生主动报备行程说明什么")
print("    factual=%s local_hit=%s triggered=%s used_web=%s sunk=%d reason=%s"
      % (info["factual_question"], info["local_hit"], info["triggered"],
         info["used_web"], info["sunk"], info["reason"]))

# 沉淀落库证据：再查一次，应命中本地记忆 -> 跳过联网
print("[3] 沉淀后再问 -> 本地命中跳过联网:")
info2 = orch._web_knowledge_step("test_pid", "恋爱中男生主动报备行程说明什么")
print("    local_hit=%s triggered=%s reason=%s" % (info2["local_hit"], info2["triggered"], info2["reason"]))

# sqlite 落库行证据
rows = db.fetch_all("SELECT memory_type,category,source,importance,content FROM long_term_memory WHERE source='web_search'")
print("[4] long_term_memory 落库行(source=web_search):")
for r in rows:
    print("    ", r["memory_type"], r["category"], r["source"], r["importance"], r["content"][:50])

os.remove(tmp)
print("DONE")
