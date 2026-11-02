# -*- coding: utf-8 -*-
# R4: (1) whole-DB backup; (2) DROP _startup_probe; (3) backfill affection_stage_log egg roll 6->7.
import sqlite3, sys, io, hashlib, os
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

DB = r"F:\LoveAI_Portable\LoveAI-v2\data\loveai.db"
BAK = r"F:\LoveAI_Portable\LoveAI-v2\data\loveai.db.bak_20261103_r4_startup_probe"

def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()

# ---- 1) backup via sqlite backup API ----
src = sqlite3.connect(DB, timeout=30)
src.execute("PRAGMA busy_timeout=30000")
dst = sqlite3.connect(BAK)
src.backup(dst, pages=1000)
dst.close(); src.close()
chk = sqlite3.connect("file:" + BAK.replace("\\", "/") + "?mode=ro", uri=True)
print("backup integrity:", chk.execute("PRAGMA integrity_check").fetchone()[0])
print("backup has _startup_probe:",
      chk.execute("SELECT COUNT(*) FROM sqlite_master WHERE type='table' AND name='_startup_probe'").fetchone()[0])
chk.close()
print("BACKUP path:", BAK)
print("BACKUP sha256:", sha(BAK))
print("PRE loveai.db sha256:", sha(DB))

# ---- 2) DROP _startup_probe (short txn) ----
con = sqlite3.connect(DB, timeout=30)
con.execute("PRAGMA busy_timeout=30000")
c = con.cursor()
# evidence before
c.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='_startup_probe'")
row = c.fetchone()
print("\n_startup_probe DDL:", row[0] if row else "<missing>")
print("rows before:", c.execute("SELECT COUNT(*) FROM _startup_probe").fetchone()[0])
try:
    c.execute("BEGIN")
    c.execute("DROP TABLE IF EXISTS _startup_probe")
    con.commit()
except Exception as e:
    con.rollback(); print("DROP ROLLBACK:", e); raise
exists = c.execute("SELECT COUNT(*) FROM sqlite_master WHERE type='table' AND name='_startup_probe'").fetchone()[0]
print("after DROP, table exists:", exists, "(expect 0)")

# ---- 3) backfill affection_stage_log egg roll 6->7 ----
print("\n-- backfill affection_stage_log --")
c.execute("SELECT COUNT(*) FROM affection_stage_log WHERE person_id='0d3d74cd'")
print("egg rows in stage_log before:", c.fetchone()[0])
try:
    c.execute("BEGIN")
    c.execute(
        "INSERT INTO affection_stage_log (person_id, stage_from, stage_to, score_at, changed_at) "
        "VALUES (?, ?, ?, ?, ?)",
        ("0d3d74cd", 6, 7, 73.9, "2026-11-02 20:22:30"),
    )
    con.commit()
except Exception as e:
    con.rollback(); print("INSERT ROLLBACK:", e); raise
for r in c.execute("SELECT * FROM affection_stage_log WHERE person_id='0d3d74cd'").fetchall():
    print("  inserted:", tuple(r))

# ---- verify ----
print("\nintegrity_check:", c.execute("PRAGMA integrity_check").fetchone()[0])
print("chat_messages total:", c.execute("SELECT COUNT(*) FROM chat_messages").fetchone()[0])
print("egg chat_messages:", c.execute("SELECT COUNT(*) FROM chat_messages WHERE person_id='0d3d74cd'").fetchone()[0])
con.close()
print("POST loveai.db sha256:", sha(DB))
print("R4 step1+2 DONE")
