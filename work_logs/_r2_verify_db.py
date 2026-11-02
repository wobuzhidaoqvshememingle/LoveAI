# R2 read-only DB verification
import sqlite3, json, os, sys

DB = r"F:\LoveAI_Portable\LoveAI-v2\data\loveai.db"
PID = "0d3d74cd"

# Open read-only via URI
uri = "file:" + DB.replace("\\", "/") + "?mode=ro"
con = sqlite3.connect(uri, uri=True)
con.row_factory = sqlite3.Row
cur = con.cursor()

def q1(sql, params=()):
    cur.execute(sql, params)
    return cur.fetchone()

def qall(sql, params=()):
    cur.execute(sql, params)
    return cur.fetchall()

print("=== 2a. integrity_check & counts ===")
row = q1("PRAGMA integrity_check")
print("integrity_check:", row[0])

row = q1("SELECT COUNT(*) FROM chat_messages")
print("chat_messages total:", row[0])

row = q1("SELECT COUNT(*) FROM chat_messages WHERE person_id=?", (PID,))
print("chat_messages 蛋卷 total:", row[0])

row = q1("SELECT direction, COUNT(*) FROM chat_messages WHERE person_id=? GROUP BY direction", (PID,))
for r in qall("SELECT direction, COUNT(*) c FROM chat_messages WHERE person_id=? GROUP BY direction", (PID,)):
    print(f"  direction={r['direction']} count={r['c']}")

print("\n=== 2b. persons 蛋卷行 ===")
row = qall("SELECT * FROM persons WHERE id=?", (PID,))
if row:
    d = dict(row[0])
    for k in ("id","name","occupation","birthday","user_birthday","soul_path","personality_path"):
        print(f"  {k} = {d.get(k)!r}")

print("\n=== 2c. loyalty 表 ===")
tables = [r[0] for r in qall("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]
print("  loyalty in tables:", "loyalty" in tables)
if "loyalty" in tables:
    cols = [r[1] for r in qall("PRAGMA table_info(loyalty)")]
    print("  loyalty cols:", cols)
    row = qall("SELECT * FROM loyalty WHERE person_id=?", (PID,))
    if row:
        print("  蛋卷 loyalty:", dict(row[0]))

print("\n=== 2d. current_affection 蛋卷 ===")
row = qall("SELECT * FROM current_affection WHERE person_id=?", (PID,))
if row:
    d = dict(row[0])
    print("  total_score:", d.get("total_score"))
    print("  updated_at:", d.get("updated_at"))
    sj = d.get("scores_json")
    try:
        sjd = json.loads(sj) if isinstance(sj, str) else sj
        print("  scores_json keys count:", len(sjd))
        print("  scores_json keys:", sorted(sjd.keys()))
        print("  has loyalty key:", "loyalty" in sjd)
        print("  intimacy:", sjd.get("intimacy"))
        print("  trust:", sjd.get("trust"))
        print("  affinity:", sjd.get("affinity"))
    except Exception as e:
        print("  parse scores_json err:", e)

print("\n=== 2e. deception_events ===")
row = q1("SELECT COUNT(*) FROM deception_events WHERE person_id=''")
print("  person_id='' rows:", row[0])
row = q1("SELECT COUNT(*) FROM deception_events")
print("  total deception_events:", row[0])
row = qall("SELECT person_id, COUNT(*) c FROM deception_events GROUP BY person_id ORDER BY c DESC LIMIT 8")
print("  top person_id distribution:")
for r in row:
    print(f"    pid={r['person_id']!r} c={r['c']}")
# sample filled rows
row = qall("SELECT person_id, event_type, substr(content,1,40) c, detected_at FROM deception_events WHERE person_id=? LIMIT 3", (PID,))
print("  蛋卷 sample filled rows:")
for r in row:
    print(f"    pid={r['person_id']!r} type={r['event_type']} content={r['c']!r} at={r['detected_at']}")

print("\n=== 2f. affection_events 蛋卷 ===")
row = q1("SELECT COUNT(*) FROM affection_events WHERE person_id=?", (PID,))
print("  蛋卷 affection_events total:", row[0])
row = qall("SELECT event_type, COUNT(*) c FROM affection_events WHERE person_id=? GROUP BY event_type", (PID,))
print("  event_type distribution:")
for r in row:
    print(f"    {r['event_type']}: {r['c']}")
row = qall("SELECT id, event_type, dim, delta, substr(reason,1,60) reason, created_at FROM affection_events WHERE person_id=? ORDER BY id DESC LIMIT 10", (PID,))
print("  last 10 rows:")
for r in row:
    print(f"    id={r['id']} type={r['event_type']} dim={r['dim']} delta={r['delta']} reason={r['reason']!r} at={r['created_at']}")

print("\n=== 2g. schema 快照 ===")
print("  total tables:", len(tables))
print("  table names:", tables)
cols_persons = [r[1] for r in qall("PRAGMA table_info(persons)")]
print("  persons cols:", cols_persons)

con.close()
print("\nDONE")
