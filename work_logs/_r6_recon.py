# -*- coding: utf-8 -*-
import sqlite3, json
DB = r"F:\LoveAI_Portable\LoveAI-v2\data\loveai.db"
con = sqlite3.connect("file:"+DB.replace("\\","/")+"?mode=ro", uri=True)
con.row_factory = sqlite3.Row
cur = con.cursor()
for rid in (6, 61, 63, 65):
    r = cur.execute("SELECT id,person_id,stress_index,suggested_amount_limit,consumption_level,report_json FROM financial_reports WHERE id=?", (rid,)).fetchone()
    if not r:
        print(f"id={rid}: NOT FOUND"); continue
    p = json.loads(r["report_json"]) if r["report_json"] else {}
    print(f"id={rid} pid={r['person_id']}")
    print(f"   COLUMN stress_index={r['stress_index']!r} limit={r['suggested_amount_limit']!r} level={r['consumption_level']!r}")
    print(f"   JSON   stress_index={p.get('stress_index')!r} summary={p.get('summary')!r} (type={type(p.get('summary')).__name__})")
# 全表 summary 类型普查
print("\n== 全表 report_json summary 类型/取值 ==")
rows = cur.execute("SELECT id, report_json FROM financial_reports").fetchall()
from collections import Counter
c = Counter()
for r in rows:
    try:
        p = json.loads(r["report_json"]); v = p.get("summary")
    except Exception:
        v = "<unparseable>"
    c[(type(v).__name__, str(v)[:20])] += 1
for k, v in c.items(): print(f"   {k}: {v}")
con.close()
