# -*- coding: utf-8 -*-
"""G7d batch1 端到端验证：蛋卷真实消息走 orchestrate 完整链路。"""
import sys, os, sqlite3, json
sys.path.insert(0, os.path.abspath("."))

# 1) 找蛋卷 person_id
c = sqlite3.connect(r"data/loveai.db")
c.row_factory = sqlite3.Row
print("persons cols:", [r[1] for r in c.execute("PRAGMA table_info(persons)").fetchall()])
persons = [dict(r) for r in c.execute("SELECT * FROM persons").fetchall()]
print("== persons ==")
for p in persons: print(" ", {k:p[k] for k in list(p)[:6]})

dj = next((p for p in persons if "蛋卷" in json.dumps(p, ensure_ascii=False)), None)
if dj is None and persons:
    dj = persons[0]
pid = dj["id"]
print(f"\n== 选中 person_id={pid} ==")

# 2) 取一条该 person 的真实消息
print("chat_messages cols:", [r[1] for r in c.execute("PRAGMA table_info(chat_messages)").fetchall()])
msgs = [dict(r) for r in c.execute(
    "SELECT * FROM chat_messages WHERE person_id=? ORDER BY created_at DESC LIMIT 1",
    (pid,)).fetchall()]
print("最近一条真实消息列:", list(msgs[0].keys()) if msgs else "NONE")
chat_text = ""
if msgs:
    m = msgs[0]
    for k in ("text","content","message","body"):
        if m.get(k):
            chat_text = str(m[k]); break
print("真实 chat_text =", chat_text[:80])

# 3) 跑完整 orchestrate
from services.analysis_orchestrator import AnalysisOrchestrator
orch = AnalysisOrchestrator(db=c)
res = orch.orchestrate(person_id=pid, chat_text=chat_text or "在吗，最近怎么样", context={})
print("\n== modules_called ==")
print(json.dumps(res.get("modules_called",{}), ensure_ascii=False, indent=2))
print("\n== psych_theory ==")
print(json.dumps(res.get("psych_theory"), ensure_ascii=False, indent=2)[:800])
print("\n== realtime_feedback ==")
print(json.dumps(res.get("realtime_feedback"), ensure_ascii=False, indent=2)[:800])
print("\n== tts_voice ==")
print(json.dumps(res.get("tts_voice"), ensure_ascii=False, indent=2))

# 4) attribution_registry.db 落行 + 查询
print("\n== attribution_registry.db (built_in 最近5条) ==")
ar = sqlite3.connect(r"data/attribution_registry.db")
ar.row_factory = sqlite3.Row
rows = [dict(r) for r in ar.execute(
    "SELECT id,source,origin,tags,created_at FROM attribution WHERE origin='built_in' ORDER BY id DESC LIMIT 5"
).fetchall()]
for r in rows: print(" ", r)
print("built_in 总数:", ar.execute("SELECT COUNT(*) FROM attribution WHERE origin='built_in'").fetchone()[0])
