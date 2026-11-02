# -*- coding: utf-8 -*-
import sqlite3, json
DB = r"F:\LoveAI_Portable\LoveAI-v2\data\loveai.db"
con = sqlite3.connect("file:"+DB.replace("\\","/")+"?mode=ro", uri=True)
con.row_factory = sqlite3.Row
cur = con.cursor()
rows = cur.execute("""
  SELECT id, person_id, consumption_level, suggested_amount_limit, stress_index,
         income_estimate, disposable_income, raw_signals, report_json
  FROM financial_reports
  WHERE suggested_amount_limit <= 0
     OR consumption_level NOT IN ('low','mid','mid_high','high')
  ORDER BY id
""").fetchall()
print("dirty rows:", len(rows))
for r in rows:
    rj = r["report_json"]
    keys = {}
    if rj:
        try:
            p = json.loads(rj)
            if isinstance(p, dict):
                keys = {k: p.get(k) for k in ("consumption_level","suggested_amount_limit","stress_index")}
        except Exception as e:
            keys = {"_parse_err": str(e)}
    rs = r["raw_signals"]
    n_sig = 0
    if rs:
        try:
            s = json.loads(rs); n_sig = len(s) if isinstance(s, list) else -1
        except Exception:
            n_sig = -99
    print(f"id={r['id']} pid={r['person_id'][:28]:28} col(level={r['consumption_level']!r},lim={r['suggested_amount_limit']},stress={r['stress_index']}) "
          f"json={keys} nsig={n_sig} income={r['income_estimate']!r}")
con.close()
