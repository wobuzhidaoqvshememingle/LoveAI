# -*- coding: utf-8 -*-
import sqlite3, json
c = sqlite3.connect("file:data/loveai.db?mode=ro", uri=True)
tabs = [r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")]
print("has affection_v4_report:", "affection_v4_report" in tabs)
print("has chat_messages:", "chat_messages" in tabs)
print("has persons:", "persons" in tabs)
print("has self_study_log:", "self_study_log" in tabs)
print("affection/v4 tables:", [t for t in tabs if "affection" in t or "_v4" in t])
print("chat count:", c.execute("SELECT COUNT(*) FROM chat_messages").fetchone()[0])
# latest v4 report row
try:
    row = c.execute("SELECT * FROM affection_v4_report ORDER BY id DESC LIMIT 1").fetchone()
    cols = [d[0] for d in c.execute("SELECT * FROM affection_v4_report LIMIT 0").description]
    print("v4 cols:", cols)
    if row:
        d = dict(zip(cols, row))
        for k in ("mode", "scores_json", "confidence"):
            if k in d:
                v = str(d[k])[:300]
                print(f"  {k} = {v}")
except Exception as e:
    print("v4 read err:", e)
