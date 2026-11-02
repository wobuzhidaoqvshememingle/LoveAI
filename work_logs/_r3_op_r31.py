# -*- coding: utf-8 -*-
# R3-1: export deception_events rows with empty person_id to CSV, then DELETE them.
import sqlite3, sys, io, csv, os
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

DB = r"F:\LoveAI_Portable\LoveAI-v2\data\loveai.db"
CSV = r"F:\LoveAI_Portable\LoveAI-v2\work_logs\_r3_backup_deception_empty_person_id.csv"

con = sqlite3.connect(DB, timeout=30)
con.execute("PRAGMA busy_timeout=30000")
cur = con.cursor()

# 1) export
cur.execute("SELECT * FROM deception_events WHERE person_id='' OR person_id IS NULL")
cols = [d[0] for d in cur.description]
rows = cur.fetchall()
print("to export:", len(rows), "cols:", cols)
with open(CSV, "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f)
    w.writerow(cols)
    w.writerows(rows)
print("CSV written:", CSV, "size=", os.path.getsize(CSV))

# 2) short transaction DELETE
before_total = cur.execute("SELECT COUNT(*) FROM deception_events").fetchone()[0]
before_empty = cur.execute("SELECT COUNT(*) FROM deception_events WHERE person_id='' OR person_id IS NULL").fetchone()[0]
before_nonempty = cur.execute("SELECT COUNT(*) FROM deception_events WHERE person_id<>'' AND person_id IS NOT NULL").fetchone()[0]
try:
    cur.execute("BEGIN")
    cur.execute("DELETE FROM deception_events WHERE person_id='' OR person_id IS NULL")
    deleted = cur.rowcount
    con.commit()
except Exception as e:
    con.rollback()
    print("ROLLBACK due to:", e); raise

# 3) verify
after_total = cur.execute("SELECT COUNT(*) FROM deception_events").fetchone()[0]
after_empty = cur.execute("SELECT COUNT(*) FROM deception_events WHERE person_id='' OR person_id IS NULL").fetchone()[0]
after_nonempty = cur.execute("SELECT COUNT(*) FROM deception_events WHERE person_id<>'' AND person_id IS NOT NULL").fetchone()[0]
print(f"before: total={before_total} empty={before_empty} nonempty={before_nonempty}")
print(f"deleted rowcount={deleted}")
print(f"after : total={after_total} empty={after_empty} nonempty={after_nonempty}")
assert after_empty == 0, "empty rows remain!"
assert after_total == before_total - deleted
assert after_nonempty == before_nonempty
con.close()
print("R3-1 OK: empty person_id rows = 0")
