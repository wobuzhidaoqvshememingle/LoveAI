# -*- coding: utf-8 -*-
# R3 data-cleanup PRE-FLIGHT (read-only). Captures baseline before any write.
import sqlite3, json, sys, io, hashlib, os
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

DB = r"F:\LoveAI_Portable\LoveAI-v2\data\loveai.db"

con = sqlite3.connect("file:" + DB.replace("\\", "/") + "?mode=ro", uri=True)
con.row_factory = sqlite3.Row
cur = con.cursor()

def q(sql, p=None):
    return cur.execute(sql, p or {}).fetchall()

def q1(sql, p=None):
    r = cur.execute(sql, p or {}).fetchone()
    return r[0] if r else None

print("== sqlite version:", sqlite3.sqlite_version)
print("== integrity_check:", q1("PRAGMA integrity_check"))
print("== journal_mode:", q1("PRAGMA journal_mode"))

# file sha256 (pre)
h = hashlib.sha256()
with open(DB, "rb") as f:
    for chunk in iter(lambda: f.read(1 << 20), b""):
        h.update(chunk)
print("== PRE sha256 loveai.db:", h.hexdigest(), "size=", os.path.getsize(DB))

# ---- R3-1 deception_events ----
print("\n-- R3-1 deception_events --")
print("total:", q1("SELECT COUNT(*) FROM deception_events"))
print("empty pid:", q1("SELECT COUNT(*) FROM deception_events WHERE person_id='' OR person_id IS NULL"))
for r in q("SELECT event_type, COUNT(*) c FROM deception_events WHERE person_id='' OR person_id IS NULL GROUP BY event_type"):
    print("  empty type:", r["event_type"], r["c"])
print("empty id range:", q1("SELECT MIN(id) FROM deception_events WHERE person_id=''"), "~",
      q1("SELECT MAX(id) FROM deception_events WHERE person_id=''"))

# ---- R3-2 current_affection loyalty ----
print("\n-- R3-2 current_affection loyalty --")
print("rows:", q1("SELECT COUNT(*) FROM current_affection"))
rows = q("SELECT person_id, scores_json, total_score, updated_at FROM current_affection")
with_loy = []
for r in rows:
    try:
        sj = json.loads(r["scores_json"])
    except Exception as e:
        print("  BAD JSON", r["person_id"], e); continue
    if "loyalty" in sj:
        with_loy.append((r["person_id"], sj.get("loyalty"), len(sj), r["total_score"]))
print("rows still carrying loyalty key:", len(with_loy))
for pid, loy, nkeys, tot in with_loy:
    print(f"  {pid:36s} loyalty={looy if False else loy} keys={nkeys} total={tot}")
print("loyalty table rows:", q1("SELECT COUNT(*) FROM loyalty"))
for r in q("SELECT person_id, score, source, updated_at FROM loyalty"):
    print("  loyalty:", dict(r))

# ---- R3-5 zombie ----
print("\n-- R3-5 zombie --")
zpid = "wx_brandprivatemsg@hardcode"
p = q("SELECT id, wechat_nickname, is_active, created_at, wxid FROM persons WHERE id=:p OR wxid=:p OR wechat_nickname=:p", {"p": zpid})
for r in p:
    print("  persons row:", dict(r))
for tbl in ["current_affection", "loyalty", "deception_events", "affection_events",
            "affection_snapshots", "chat_messages", "tasks", "affection_stage_log"]:
    try:
        c = q1(f"SELECT COUNT(*) FROM {tbl} WHERE person_id=:p", {"p": zpid})
        print(f"  ref {tbl}: {c}")
    except Exception as e:
        print(f"  ref {tbl}: ERR {e}")

# ---- chat_messages counts ----
print("\n-- chat_messages --")
print("total:", q1("SELECT COUNT(*) FROM chat_messages"))
print("egg roll 0d3d74cd:", q1("SELECT COUNT(*) FROM chat_messages WHERE person_id='0d3d74cd'"))

# ---- R3-6 egg roll baseline ----
print("\n-- R3-6 egg roll baseline --")
er = q("SELECT person_id, scores_json, total_score, updated_at FROM current_affection WHERE person_id='0d3d74cd'")
for r in er:
    sj = json.loads(r["scores_json"])
    print("  egg roll current_affection total=", r["total_score"], "updated_at=", r["updated_at"],
          "nkeys=", len(sj), "has_loyalty=", "loyalty" in sj, "health=", sj.get("health"))
pr = q("SELECT id, wechat_nickname, relationship_stage, created_at FROM persons WHERE id='0d3d74cd'")
for r in pr:
    print("  egg roll persons:", dict(r))
print("  affection_events max id:", q1("SELECT MAX(id) FROM affection_events"))
print("  affection_events egg roll count:", q1("SELECT COUNT(*) FROM affection_events WHERE person_id='0d3d74cd'"))
for r in q("SELECT id, changed_at, dim, delta, reason, total_before, total_after, event_type FROM affection_events WHERE person_id='0d3d74cd' ORDER BY id DESC LIMIT 5"):
    print("    recent:", dict(r))

con.close()
print("\nPREFLIGHT DONE (read-only)")
