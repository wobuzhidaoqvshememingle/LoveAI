# -*- coding: utf-8 -*-
import sqlite3, json
c=sqlite3.connect("file:F:/LoveAI_Portable/LoveAI-v2/data/loveai.db?mode=ro",uri=True); c.row_factory=sqlite3.Row; cur=c.cursor()
# table exists?
t=cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='affection_v4_report'").fetchone()
print("table_exists=", bool(t))
if t:
    cur.execute("SELECT COUNT(*) n FROM affection_v4_report WHERE person_id='0d3d74cd'")
    print("danju_rows=", cur.fetchone()["n"])
    cur.execute("""SELECT COUNT(*) total,
        SUM(CASE WHEN attachment_type IS NOT NULL AND attachment_type!='' THEN 1 ELSE 0 END) att,
        SUM(CASE WHEN trend IS NOT NULL AND trend!='' THEN 1 ELSE 0 END) tr,
        SUM(CASE WHEN one_line_summary IS NOT NULL AND one_line_summary!='' THEN 1 ELSE 0 END) ol
        FROM affection_v4_report WHERE person_id='0d3d74cd'""")
    r=cur.fetchone(); print("total/att/trend/oneline=", dict(r))
    cur.execute("SELECT * FROM affection_v4_report WHERE person_id='0d3d74cd' ORDER BY rowid DESC LIMIT 1")
    row=cur.fetchone()
    if row:
        d=dict(row)
        print("cols=", list(d.keys()))
        for k in ["baseline_metrics","recent500_metrics"]:
            v=d.get(k)
            try:
                j=json.loads(v) if v else {}
                # could be nested {baseline:{}} or flat
                def count_keys(x):
                    if isinstance(x,dict):
                        n=0
                        for vv in x.values():
                            n+= count_keys(vv) if isinstance(vv,dict) else 1
                        return n
                    return 0
                print(f"{k}: top_keys={list(j.keys())[:5]} leaf_count={count_keys(j)}")
            except Exception as e:
                print(k,"parse err",e, repr(v)[:80])
c.close()
