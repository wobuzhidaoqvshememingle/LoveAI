# -*- coding: utf-8 -*-
# R3-5: remove zombie account wx_brandprivatemsg@hardcode.
#   - dynamically scan every table that has a person_id column
#   - export related rows to per-table CSV backups
#   - single short transaction: delete children first, then persons row
import sqlite3, sys, io, csv, os
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

DB = r"F:\LoveAI_Portable\LoveAI-v2\data\loveai.db"
ZPID = "wx_brandprivatemsg@hardcode"
OUTDIR = r"F:\LoveAI_Portable\LoveAI-v2\work_logs"

con = sqlite3.connect(DB, timeout=30)
con.execute("PRAGMA busy_timeout=30000")
con.row_factory = sqlite3.Row
cur = con.cursor()

# 1) scan all tables with a person_id column
tables = [r["name"] for r in cur.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()]
ref_tables = []
for t in tables:
    cols = [c[1] for c in cur.execute(f"PRAGMA table_info({t})").fetchall()]
    if "person_id" in cols:
        c = cur.execute(f"SELECT COUNT(*) FROM {t} WHERE person_id=?", (ZPID,)).fetchone()[0]
        if c:
            ref_tables.append((t, c))
print("tables with zombie rows:", ref_tables)

# persons row itself (primary key id)
prow = cur.execute("SELECT * FROM persons WHERE id=?", (ZPID,)).fetchone()
print("persons row exists:", prow is not None)

# 2) export CSV per table
def export(table, where_sql, params):
    cur.execute(where_sql, params)
    cols = [d[0] for d in cur.description]
    rows = cur.fetchall()
    fn = os.path.join(OUTDIR, f"_r3_backup_zombie_{table}.csv")
    with open(fn, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(cols)
        w.writerows(rows)
    print(f"  exported {table}: {len(rows)} rows -> {os.path.basename(fn)}")
    return len(rows)

counts = {}
for t, c in ref_tables:
    counts[t] = export(t, f"SELECT * FROM {t} WHERE person_id=?", (ZPID,))
# persons row export
cur.execute("SELECT * FROM persons WHERE id=?", (ZPID,))
pcols = [d[0] for d in cur.description]
prows = cur.fetchall()
with open(os.path.join(OUTDIR, "_r3_backup_zombie_persons.csv"), "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f); w.writerow(pcols); w.writerows(prows)
print("  exported persons:", len(prows))

# 3) delete in one transaction, children first
cm_before = cur.execute("SELECT COUNT(*) FROM chat_messages").fetchone()[0]
try:
    cur.execute("BEGIN")
    deleted = {}
    # child tables (everything with person_id), order irrelevant under FK off, but do children first
    for t, _ in ref_tables:
        cur.execute(f"DELETE FROM {t} WHERE person_id=?", (ZPID,))
        deleted[t] = cur.rowcount
    # parent
    cur.execute("DELETE FROM persons WHERE id=?", (ZPID,))
    deleted["persons"] = cur.rowcount
    con.commit()
except Exception as e:
    con.rollback()
    print("ROLLBACK:", e); raise

print("deleted:", deleted)

# 4) verify
print("\n-- verify --")
for t, _ in ref_tables:
    left = cur.execute(f"SELECT COUNT(*) FROM {t} WHERE person_id=?", (ZPID,)).fetchone()[0]
    print(f"  {t} remaining = {left}")
print("  persons remaining =", cur.execute("SELECT COUNT(*) FROM persons WHERE id=?", (ZPID,)).fetchone()[0])
cm_after = cur.execute("SELECT COUNT(*) FROM chat_messages").fetchone()[0]
print(f"  chat_messages total: before={cm_before} after={cm_after} (expect {cm_before}-8={cm_before-8})")
print("  egg roll messages still =", cur.execute("SELECT COUNT(*) FROM chat_messages WHERE person_id='0d3d74cd'").fetchone()[0])
print("  loyalty rows now =", cur.execute("SELECT COUNT(*) FROM loyalty").fetchone()[0])
print("  current_affection rows now =", cur.execute("SELECT COUNT(*) FROM current_affection").fetchone()[0])
con.close()
print("R3-5 OK")
