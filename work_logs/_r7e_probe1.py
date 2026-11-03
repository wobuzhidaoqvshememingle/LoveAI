# -*- coding: utf-8 -*-
# R7-E 只读探针：蛋卷 0d3d74cd 画像面板字段真实值 + 好感度 + 快照/忠诚度来源
import sqlite3, os, json
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = os.path.join(ROOT, "data", "loveai.db")
con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
con.row_factory = sqlite3.Row
cur = con.cursor()

def q1(sql, p=()):
    try:
        r = cur.execute(sql, p).fetchone()
        return dict(r) if r else None
    except Exception as e:
        return {"_err": str(e)}

def qa(sql, p=()):
    try:
        return [dict(r) for r in cur.execute(sql, p).fetchall()]
    except Exception as e:
        return [{"_err": str(e)}]

PID = "0d3d74cd"
print("=== persons row (key display cols) ===")
cols = qa("PRAGMA table_info(persons)")
print("persons columns:", [c['name'] for c in cols])
row = q1("""SELECT id,nickname,wechat_nickname,gender,occupation,birthday,user_birthday,
            relationship_stage,soul_path,portrait_path,is_active,created_at,updated_at
            FROM persons WHERE id=?""", (PID,))
print(json.dumps(row, ensure_ascii=False, indent=2, default=str))

print("\n=== all persons: how many have occupation/birthday/user_birthday non-empty? ===")
print(qa("""SELECT COUNT(*) n,
  SUM(CASE WHEN occupation IS NULL OR occupation='' THEN 1 ELSE 0 END) occ_empty,
  SUM(CASE WHEN birthday IS NULL OR birthday='' THEN 1 ELSE 0 END) bd_empty,
  SUM(CASE WHEN user_birthday IS NULL OR user_birthday='' THEN 1 ELSE 0 END) ubd_empty,
  SUM(CASE WHEN soul_path IS NULL OR soul_path='' THEN 1 ELSE 0 END) soul_empty
  FROM persons"""))

print("\n=== current_affection (好感度) ===")
print(qa("PRAGMA table_info(current_affection)"))
print(q1("SELECT * FROM current_affection WHERE person_id=?", (PID,)))

print("\n=== snapshots (快照面板来源) ===")
print(qa("PRAGMA table_info(snapshots)"))
print(qa("SELECT * FROM snapshots WHERE person_id=? ORDER BY rowid DESC LIMIT 3", (PID,)))

print("\n=== loyalty 相关表 ===")
print(qa("SELECT name FROM sqlite_master WHERE type='table' AND (name LIKE '%loyal%' OR name LIKE '%snapshot%' OR name LIKE '%stage%')"))
for t in [r['name'] for r in qa("SELECT name FROM sqlite_master WHERE type='table' AND (name LIKE '%loyal%' OR name LIKE '%snapshot%' OR name LIKE '%stage%')")]:
    try:
        n = q1(f"SELECT COUNT(*) c FROM {t} WHERE person_id=?", (PID,))
        print(t, "rows_for_pid=", n)
    except Exception as e:
        # maybe no person_id col
        try:
            n = q1(f"SELECT COUNT(*) c FROM {t}")
            print(t, "(no pid col?) total=", n)
        except Exception as e2:
            print(t, "ERR", e2)

print("\n=== data/persons/0d3d74cd dir listing ===")
pdir = os.path.join(ROOT, "data", "persons", PID)
if os.path.isdir(pdir):
    for f in os.listdir(pdir):
        fp = os.path.join(pdir, f)
        print(" ", f, os.path.getsize(fp), "bytes")
else:
    print("  DIR NOT FOUND:", pdir)

print("\n=== affection_events latest 5 ===")
print(qa("SELECT event_type,total_score,dim,created_at FROM affection_events WHERE person_id=? ORDER BY rowid DESC LIMIT 5", (PID,)))
con.close()
