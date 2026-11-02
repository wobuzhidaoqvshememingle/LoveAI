# -*- coding: utf-8 -*-
# R3-2: for each current_affection row whose scores_json contains 'loyalty':
#   1) UPSERT loyalty(person_id, score=<loyalty value>, source='migrate_r2_unify', updated_at=now)
#   2) remove 'loyalty' key from scores_json (keep health + all 18 dims verbatim)
# total_score column is NOT recomputed/changed (loyalty is outside WEIGHTS).
import sqlite3, sys, io, json
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

DB = r"F:\LoveAI_Portable\LoveAI-v2\data\loveai.db"

con = sqlite3.connect(DB, timeout=30)
con.execute("PRAGMA busy_timeout=30000")
con.row_factory = sqlite3.Row
cur = con.cursor()

rows = cur.execute("SELECT person_id, scores_json, total_score FROM current_affection").fetchall()
targets = []
for r in rows:
    sj = json.loads(r["scores_json"])
    if "loyalty" in sj:
        targets.append((r["person_id"], r["scores_json"], r["total_score"], sj.get("loyalty")))

print("rows with loyalty key:", len(targets))
pre_loy_count = cur.execute("SELECT COUNT(*) FROM loyalty").fetchone()[0]
print("loyalty table rows before:", pre_loy_count)

updated = 0
upserted = 0
changed_total = []
try:
    cur.execute("BEGIN")
    for pid, old_sj, old_total, loy_val in targets:
        # 1) UPSERT loyalty
        cur.execute(
            """INSERT INTO loyalty (person_id, score, updated_at, source)
               VALUES (?, ?, datetime('now'), 'migrate_r2_unify')
               ON CONFLICT(person_id) DO UPDATE SET
                 score=excluded.score, updated_at=excluded.updated_at,
                 source=excluded.source""",
            (pid, float(loy_val)),
        )
        upserted += 1
        # 2) strip loyalty key
        sj = json.loads(old_sj)
        removed = sj.pop("loyalty", None)
        new_sj = json.dumps(sj, ensure_ascii=False)
        cur.execute(
            "UPDATE current_affection SET scores_json=? WHERE person_id=? AND total_score=?",
            (new_sj, pid, old_total),
        )
        assert cur.rowcount == 1, f"update mismatch for {pid}"
        updated += 1
    con.commit()
except Exception as e:
    con.rollback()
    print("ROLLBACK:", e); raise

# verify
after_with_loyalty = 0
for r in cur.execute("SELECT person_id, scores_json, total_score FROM current_affection").fetchall():
    sj = json.loads(r["scores_json"])
    if "loyalty" in sj:
        after_with_loyalty += 1
after_loy_count = cur.execute("SELECT COUNT(*) FROM loyalty").fetchone()[0]
egg = cur.execute("SELECT scores_json, total_score FROM current_affection WHERE person_id='0d3d74cd'").fetchone()
egg_sj = json.loads(egg["scores_json"])

print(f"upserted loyalty rows = {upserted}")
print(f"stripped scores_json rows = {updated}")
print(f"rows STILL carrying loyalty key after = {after_with_loyalty} (expect 0)")
print(f"loyalty table rows after = {after_loy_count} (expect {pre_loy_count + len(targets)})")
print(f"egg roll: nkeys={len(egg_sj)} has_loyalty={'loyalty' in egg_sj} health={egg_sj.get('health')} total_score={egg['total_score']}")

# invariant: every current_affection person has a loyalty row
ca_pids = {r["person_id"] for r in cur.execute("SELECT person_id FROM current_affection").fetchall()}
loy_pids = {r["person_id"] for r in cur.execute("SELECT person_id FROM loyalty").fetchall()}
missing = ca_pids - loy_pids
extra = loy_pids - ca_pids
print("current_affection persons:", len(ca_pids))
print("loyalty rows missing vs current_affection:", missing)
print("loyalty rows extra (will be cleaned by R3-5 if zombie):", extra)
con.close()
assert after_with_loyalty == 0
print("R3-2 OK")
