# -*- coding: utf-8 -*-
import sqlite3, json
c=sqlite3.connect("file:F:/LoveAI_Portable/LoveAI-v2/data/loveai.db?mode=ro",uri=True); c.row_factory=sqlite3.Row; cur=c.cursor()
cur.execute("SELECT baseline_metrics_json, recent500_metrics_json FROM affection_v4_report WHERE person_id='0d3d74cd' ORDER BY rowid DESC LIMIT 1")
row=cur.fetchone()
def count_leaves(x):
    if isinstance(x,dict):
        return sum(count_leaves(v) if isinstance(v,dict) else 1 for v in x.values())
    return 0
for k in ["baseline_metrics_json","recent500_metrics_json"]:
    v=row[k]
    try:
        j=json.loads(v) if v else {}
        print(f"{k}: type={type(j).__name__} top_keys={list(j.keys())[:8]} leaf_count={count_leaves(j)}")
    except Exception as e:
        print(k,"err",e, repr(v)[:100])
c.close()
