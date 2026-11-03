# -*- coding: utf-8 -*-
"""R6 survey read-only probe against loveai.db (mode=ro)."""
import sqlite3, json, os, sys

DB = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "loveai.db")
uri = "file:" + DB.replace("\\", "/") + "?mode=ro"
con = sqlite3.connect(uri, uri=True)
con.row_factory = sqlite3.Row
cur = con.cursor()

def section(title):
    print("\n==== %s ====" % title)

# 1) affection_snapshots shape
section("affection_snapshots rows")
rows = cur.execute("SELECT id, person_id, date, total_score, scores_json FROM affection_snapshots ORDER BY id DESC LIMIT 10").fetchall()
for r in rows:
    try:
        sj = json.loads(r["scores_json"] or "{}")
        keys = sorted(sj.keys())
        print(f"id={r['id']} pid={r['person_id']} date={r['date']} total={r['total_score']} nkeys={len(keys)} keys={keys}")
    except Exception as e:
        print(f"id={r['id']} parse_err={e}")

# 2) current_affection shape for comparison
section("current_affection shape")
rows = cur.execute("SELECT person_id, scores_json, total_score FROM current_affection LIMIT 5").fetchall()
for r in rows:
    try:
        sj = json.loads(r["scores_json"] or "{}")
        keys = sorted(sj.keys())
        print(f"pid={r['person_id']} total={r['total_score']} nkeys={len(keys)} keys={keys}")
    except Exception as e:
        print(f"pid={r['person_id']} parse_err={e}")

# 3) stage_log
section("affection_stage_log")
for r in cur.execute("SELECT id, person_id, stage_from, stage_to, score_at FROM affection_stage_log ORDER BY id").fetchall():
    print(dict(r))
idx = cur.execute("PRAGMA index_list('affection_stage_log')").fetchall()
print("indexes:", [dict(x) for x in idx])

# 4) financial_reports residual
section("financial_reports residual")
print("limit<=0:", cur.execute("SELECT COUNT(*) c FROM financial_reports WHERE suggested_amount_limit<=0").fetchone()["c"])
print("nonstandard level:", cur.execute("SELECT COUNT(*) c FROM financial_reports WHERE consumption_level NOT IN ('low','mid','mid_high','high')").fetchone()["c"])
print("distinct levels:", [r[0] for r in cur.execute("SELECT DISTINCT consumption_level FROM financial_reports").fetchall()])

# 5) affection_events columns vs game_system insert
section("affection_events schema")
for r in cur.execute("PRAGMA table_info('affection_events')").fetchall():
    print(dict(r))

# 6) persons count / chat_messages red line
section("red line")
print("chat_messages total:", cur.execute("SELECT COUNT(*) c FROM chat_messages").fetchone()["c"])
print("persons total:", cur.execute("SELECT COUNT(*) c FROM persons").fetchone()["c"])

con.close()
print("\nDONE")
