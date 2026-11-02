# -*- coding: utf-8 -*-
# R3 survey script #2 - deeper read-only checks
import sqlite3, json, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

DB = r"F:\LoveAI_Portable\LoveAI-v2\data\loveai.db"
con = sqlite3.connect("file:" + DB.replace("\\", "/") + "?mode=ro", uri=True)
con.row_factory = sqlite3.Row
cur = con.cursor()

def sep(t): print("\n" + "=" * 15 + " " + t + " " + "=" * 15)

sep("A. deception_events empty-pid: distinct content & dedup")
rows = cur.execute("SELECT id, event_type, content, severity, classification, detected_at FROM deception_events WHERE person_id IS NULL OR person_id=''").fetchall()
print("total empty rows:", len(rows))
from collections import Counter
c = Counter((r["event_type"], r["content"][:80]) for r in rows)
print("distinct (event_type, content[:80]) groups:", len(c))
for k, v in c.most_common(10):
    print(v, "|", k[0], "|", k[1][:70])

sep("A2. late_night sample content (first 5)")
for r in cur.execute("SELECT id, content, context, detected_at FROM deception_events WHERE person_id IS NULL OR person_id='' AND event_type='late_night' LIMIT 5"):
    print(dict(r))

sep("A3. do non-empty rows overlap same content (was late-night batch attributed later)?")
for r in cur.execute("SELECT person_id, COUNT(*) c FROM deception_events WHERE content LIKE '%宝宝借我700%' GROUP BY person_id"):
    print(dict(r))
print("--- late_night content distribution among NON-empty pid rows ---")
for r in cur.execute("SELECT person_id, COUNT(*) c FROM deception_events WHERE event_type='late_night' AND (person_id IS NOT NULL AND person_id!='') GROUP BY person_id ORDER BY c DESC LIMIT 10"):
    print(dict(r))

sep("A4. min/max id of empty rows (batch marker)")
r = cur.execute("SELECT MIN(id), MAX(id) FROM deception_events WHERE person_id IS NULL OR person_id=''").fetchone()
print("id range:", r[0], r[1])

sep("B. current_affection: the row WITHOUT loyalty key (expect egg roll)")
for r in cur.execute("SELECT person_id, scores_json, total_score, updated_at FROM current_affection WHERE scores_json NOT LIKE '%loyalty%'"):
    sj = json.loads(r["scores_json"])
    print("pid=", r["person_id"], "total=", r["total_score"], "updated=", r["updated_at"])
    print("keys(", len(sj), "):", list(sj.keys()))

sep("B2. egg roll full row join persons")
r = cur.execute("""SELECT p.id, p.nickname, p.wechat_nickname, p.relationship_stage, p.wxid,
                          ca.scores_json, ca.total_score, ca.updated_at
                   FROM persons p LEFT JOIN current_affection ca ON ca.person_id=p.id
                   WHERE p.id LIKE '0d3d74cd%'""").fetchone()
if r:
    d = dict(r); sj = json.loads(d["scores_json"] or "{}")
    d["scores_json_keys"] = list(sj.keys()); d["scores_json"] = None
    print(d)
    print("scores_json:", json.dumps(sj, ensure_ascii=False))

sep("B3. do the 28 loyalty-holding pids exist in persons table?")
rows = cur.execute("SELECT person_id FROM current_affection WHERE scores_json LIKE '%loyalty%'").fetchall()
pids = [r["person_id"] for r in rows]
print("28 pids; found in persons:", end=" ")
found = 0
for pid in pids:
    q = cur.execute("SELECT id FROM persons WHERE id=?", (pid,)).fetchone()
    if q: found += 1
print(found, "/", len(pids))

sep("B4. loyalty value distinct among the 28")
vals = Counter()
for r in cur.execute("SELECT scores_json FROM current_affection WHERE scores_json LIKE '%loyalty%'"):
    sj = json.loads(r["scores_json"])
    vals[sj.get("loyalty")] += 1
print("loyalty value distribution:", dict(vals))

sep("C. affection_events for egg roll (recalc history baseline)")
try:
    n = cur.execute("SELECT COUNT(*) FROM affection_events WHERE person_id='0d3d74cd'").fetchone()[0]
    print("affection_events rows for 0d3d74cd:", n)
    for r in cur.execute("SELECT event_type, COUNT(*) c FROM affection_events WHERE person_id='0d3d74cd' GROUP BY event_type"):
        print(dict(r))
    print("--- last 5 affection_events egg roll ---")
    for r in cur.execute("SELECT changed_at, dim, delta, total_before, total_after, event_type FROM affection_events WHERE person_id='0d3d74cd' ORDER BY id DESC LIMIT 5"):
        print(dict(r))
except Exception as e:
    print("err", e)

sep("D. chat_messages count for egg roll (claimed 11,608)")
try:
    cols = [d[1] for d in cur.execute("PRAGMA table_info(chat_messages)").fetchall()]
    print("chat_messages cols:", cols)
    # guess person column
    for cand in ["person_id", "talker", "sender", "wxid"]:
        if cand in cols:
            n = cur.execute(f"SELECT COUNT(*) FROM chat_messages WHERE {cand} LIKE '0d3d74cd%' OR {cand} IN (SELECT wxid FROM persons WHERE id='0d3d74cd')").fetchone()[0]
            print(f"col={cand}: rows linked to egg roll =", n)
except Exception as e:
    print("err", e)

con.close()
print("\nDONE")
