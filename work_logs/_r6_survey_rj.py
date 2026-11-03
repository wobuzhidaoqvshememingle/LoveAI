# -*- coding: utf-8 -*-
"""R6 probe: report_json internal consistency (read-only)."""
import sqlite3, json, os
DB = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "loveai.db")
con = sqlite3.connect("file:" + DB.replace("\\","/") + "?mode=ro", uri=True)
con.row_factory = sqlite3.Row
cur = con.cursor()

rows = cur.execute("SELECT id, person_id, consumption_level, suggested_amount_limit, report_json FROM financial_reports").fetchall()
bad = 0
mismatch = 0
for r in rows:
    try:
        rj = json.loads(r["report_json"] or "{}")
    except Exception:
        print(f"id={r['id']} report_json parse FAIL")
        bad += 1
        continue
    rj_level = rj.get("consumption_level")
    rj_limit = rj.get("suggested_amount_limit")
    col_level = r["consumption_level"]
    col_limit = r["suggested_amount_limit"]
    # check rj internal
    if rj_level not in ("low","mid","mid_high","high"):
        print(f"id={r['id']} rj_level nonstandard={rj_level!r}")
        bad += 1
    try:
        if float(rj_limit or 0) <= 0:
            print(f"id={r['id']} rj_limit<=0={rj_limit!r}")
            bad += 1
    except Exception:
        print(f"id={r['id']} rj_limit unparsable={rj_limit!r}")
        bad += 1
    # check col vs rj mismatch
    if rj_level != col_level:
        print(f"id={r['id']} LEVEL MISMATCH col={col_level!r} rj={rj_level!r}")
        mismatch += 1
    try:
        if abs(float(rj_limit or 0) - float(col_limit or 0)) > 0.01:
            print(f"id={r['id']} LIMIT MISMATCH col={col_limit} rj={rj_limit}")
            mismatch += 1
    except Exception:
        pass

print(f"\ntotal rows={len(rows)} internal_bad={bad} mismatch={mismatch}")

# Also check: latest row per person has clean limit (the 4 originally-bad persons)
print("\n-- latest per person for the 4 originally-bad --")
for pid in ["person_4308df538e92","wx_Lee512769","wx_YONG692282836","wx_nimapi766492069"]:
    r = cur.execute("SELECT consumption_level, suggested_amount_limit FROM financial_reports WHERE person_id=? ORDER BY created_at DESC, id DESC LIMIT 1", (pid,)).fetchone()
    if r:
        print(f"  {pid}: level={r[0]} limit={r[1]}")
con.close()
