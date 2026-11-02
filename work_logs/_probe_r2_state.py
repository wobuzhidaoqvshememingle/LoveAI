# -*- coding: utf-8 -*-
import sqlite3, json
DB = r"F:\LoveAI_Portable\LoveAI-v2\data\loveai.db"
c = sqlite3.connect(DB)
c.row_factory = sqlite3.Row
print("--- persons ---")
for r in c.execute("SELECT id, nickname, is_active FROM persons"):
    print(dict(r))
print("--- active setting ---")
row = c.execute("SELECT * FROM settings WHERE key='active_person_id'").fetchone()
print(dict(row) if row else None)
print("--- current_affection ---")
for r in c.execute("SELECT person_id, total_score, scores_json, updated_at FROM current_affection"):
    d = dict(r)
    try:
        sc = json.loads(d["scores_json"] or "{}")
        d["scores_intimacy"] = sc.get("intimacy")
        d["scores_trust"] = sc.get("trust")
    except Exception:
        pass
    d["scores_json"] = (d["scores_json"] or "")[:100]
    print(d)
c.close()
