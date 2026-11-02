# -*- coding: utf-8 -*-
# R3 survey script #1 - DB read-only inspection
# Covers: deception_events empty person_id, current_affection loyalty keys, loyalty table
import sqlite3, json, sys, io

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

DB = r"F:\LoveAI_Portable\LoveAI-v2\data\loveai.db"
con = sqlite3.connect("file:" + DB.replace("\\", "/") + "?mode=ro", uri=True)
con.row_factory = sqlite3.Row
cur = con.cursor()

def sep(t):
    print("\n" + "=" * 20 + " " + t + " " + "=" * 20)

# ---------- schema ----------
sep("SCHEMA: relevant tables")
for t in ["deception_events", "current_affection", "loyalty", "affection_events", "persons", "person"]:
    try:
        rows = cur.execute(f"SELECT sql FROM sqlite_master WHERE name=?", (t,)).fetchone()
        if rows:
            print(f"\n--- {t} ---")
            print(rows[0])
        else:
            print(f"\n--- {t} : NOT FOUND ---")
    except Exception as e:
        print(t, "ERR", e)

# tables actually present
tbls = [r[0] for r in cur.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]
sep("ALL TABLES")
print(tbls)

# ---------- 1. deception_events ----------
sep("1. deception_events counts")
try:
    total = cur.execute("SELECT COUNT(*) FROM deception_events").fetchone()[0]
    empty_pid = cur.execute("SELECT COUNT(*) FROM deception_events WHERE person_id IS NULL OR person_id=''").fetchone()[0]
    nonempty = total - empty_pid
    print(f"total_rows={total}, empty_person_id={empty_pid}, nonempty_person_id={nonempty}")

    sep("1a. deception_events empty-pid event_type distribution")
    for r in cur.execute("SELECT event_type, COUNT(*) c FROM deception_events WHERE person_id IS NULL OR person_id='' GROUP BY event_type ORDER BY c DESC"):
        print(dict(r))

    sep("1b. deception_events empty-pid detected_at range")
    r = cur.execute("SELECT MIN(detected_at), MAX(detected_at) FROM deception_events WHERE person_id IS NULL OR person_id=''").fetchone()
    print("min_detected_at=", r[0], "max_detected_at=", r[1])

    sep("1c. deception_events empty-pid sample 10")
    cols = [d[1] for d in cur.execute("PRAGMA table_info(deception_events)").fetchall()]
    print("columns:", cols)
    for r in cur.execute("SELECT * FROM deception_events WHERE person_id IS NULL OR person_id='' LIMIT 10"):
        d = dict(r)
        # truncate long content
        for k in list(d.keys()):
            if isinstance(d[k], str) and len(d[k]) > 120:
                d[k] = d[k][:120] + "...<trunc>"
        print(d)

    sep("1d. deception_events empty-pid by date (day histogram top)")
    try:
        for r in cur.execute("SELECT substr(detected_at,1,10) d, COUNT(*) c FROM deception_events WHERE person_id IS NULL OR person_id='' GROUP BY d ORDER BY c DESC LIMIT 15"):
            print(dict(r))
    except Exception as e:
        print("hist err", e)
except Exception as e:
    print("deception_events ERR", e)

# ---------- 2. current_affection loyalty keys ----------
sep("2. current_affection loyalty scan")
try:
    cols = [d[1] for d in cur.execute("PRAGMA table_info(current_affection)").fetchall()]
    print("columns:", cols)
    total_ca = cur.execute("SELECT COUNT(*) FROM current_affection").fetchone()[0]
    print("current_affection total rows:", total_ca)

    # rows whose scores_json contains loyalty key
    rows = cur.execute("SELECT * FROM current_affection WHERE scores_json LIKE '%\"loyalty\"%'").fetchall()
    print("rows with loyalty in scores_json (LIKE):", len(rows))
    for r in rows:
        d = dict(r)
        try:
            sj = json.loads(d.get("scores_json") or "{}")
        except Exception:
            sj = {"_unparsable": True}
        d["_scores_keys"] = list(sj.keys())
        d["_loyalty_value"] = sj.get("loyalty")
        d["_dim_count"] = len(sj)
        if isinstance(d.get("scores_json"), str) and len(d["scores_json"]) > 200:
            d["scores_json"] = d["scores_json"][:200] + "...<trunc>"
        print(d)

    # also check for loyalty stored with different quoting (single quotes etc.)
    rows2 = cur.execute("SELECT person_id, scores_json FROM current_affection WHERE scores_json LIKE '%loyalty%'").fetchall()
    print("\nrows mentioning loyalty (any form):", len(rows2))
    for r in rows2:
        d = dict(r)
        sj = d.get("scores_json") or ""
        # find loyalty substring context
        idx = sj.find("loyalty")
        print("pid=", d["person_id"], "ctx=", sj[max(0, idx-30): idx+60])
except Exception as e:
    print("current_affection ERR", e)

# ---------- 3. loyalty table ----------
sep("3. loyalty table")
try:
    cnt = cur.execute("SELECT COUNT(*) FROM loyalty").fetchone()[0]
    print("loyalty rows:", cnt)
    cols = [d[1] for d in cur.execute("PRAGMA table_info(loyalty)").fetchall()]
    print("columns:", cols)
    for r in cur.execute("SELECT * FROM loyalty LIMIT 20"):
        print(dict(r))
    # distinct persons covered
    try:
        pc = cur.execute("SELECT COUNT(DISTINCT person_id) FROM loyalty").fetchone()[0]
        print("distinct person_id in loyalty:", pc)
    except Exception as e:
        print("distinct err", e)
except Exception as e:
    print("loyalty ERR", e)

# ---------- persons table peek (egg roll) ----------
sep("persons peek for egg roll 0d3d74cd")
try:
    cols = [d[1] for d in cur.execute("PRAGMA table_info(persons)").fetchall()]
    print("persons cols:", cols)
    for r in cur.execute("SELECT * FROM persons WHERE person_id LIKE '0d3d74cd%' LIMIT 3"):
        d = dict(r)
        for k in list(d.keys()):
            if isinstance(d[k], str) and len(d[k]) > 100:
                d[k] = d[k][:100] + "...<trunc>"
        print(d)
except Exception as e:
    print("persons ERR", e)

con.close()
print("\nDONE")
