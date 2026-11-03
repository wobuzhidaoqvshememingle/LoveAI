# -*- coding: utf-8 -*-
import sqlite3, json
DB = r"F:\LoveAI_Portable\LoveAI-v2\data\loveai.db"
con = sqlite3.connect("file:"+DB.replace("\\","/")+"?mode=ro", uri=True)
con.row_factory = sqlite3.Row
cur = con.cursor()
rows = cur.execute("SELECT id, person_id, date, scores_json, total_score FROM affection_snapshots ORDER BY id").fetchall()
print("total snapshots:", len(rows))
for r in rows:
    try:
        p = json.loads(r["scores_json"])
        keys = list(p.keys())
    except Exception as e:
        p, keys = {}, [f"<err {e}>"]
    has_health = "health" in p
    print(f"id={r['id']:2} pid={r['person_id'][:26]:26} date={r['date']} total={r['total_score']} nkeys={len(keys)} health={has_health}")
    print(f"      keys={keys}")
    if has_health:
        print(f"      health={p.get('health')!r}")
con.close()
