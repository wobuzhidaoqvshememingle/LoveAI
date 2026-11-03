# -*- coding: utf-8 -*-
import sqlite3, sys
sys.path.insert(0, ".")
from services.self_diagnostics import ensure_schema, diagnose_v4, diagnose_cold_signal
c = sqlite3.connect(":memory:"); c.row_factory = sqlite3.Row
ensure_schema(c)
c.execute("CREATE TABLE affection_v4_report(id INTEGER,mode TEXT,scores_json TEXT,confidence REAL)")
c.execute("INSERT INTO affection_v4_report VALUES(1,'hardcode_only','{}',0.3)")
c.execute("CREATE TABLE chat_messages(id INTEGER,direction TEXT,content TEXT)")
print("v4 gaps:", len(diagnose_v4(c)), "cold:", len(diagnose_cold_signal(c)))
# 正常 mode=llm 时不报 LLM 通道缺口
c.execute("DELETE FROM affection_v4_report")
c.execute("INSERT INTO affection_v4_report VALUES(2,'llm','{\"a\":80}',0.8)")
types = [g["gap_type"] for g in diagnose_v4(c)]
print("llm-mode gap types:", types)
print("UNIT_OK")
