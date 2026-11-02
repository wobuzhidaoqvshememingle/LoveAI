# -*- coding: utf-8 -*-
# R3 whole-DB backup via sqlite backup API (WAL-consistent). Then sha256.
import sqlite3, sys, io, hashlib, os
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

DB = r"F:\LoveAI_Portable\LoveAI-v2\data\loveai.db"
BAK = r"F:\LoveAI_Portable\LoveAI-v2\data\loveai.db.bak_20261103_r3_dataops"

src = sqlite3.connect(DB, timeout=30)
src.execute("PRAGMA busy_timeout=30000")
dst = sqlite3.connect(BAK)
src.backup(dst, pages=1000)
dst.close()
src.close()

# verify backup opens + integrity + row spot-check
chk = sqlite3.connect("file:" + BAK.replace("\\", "/") + "?mode=ro", uri=True)
print("backup integrity:", chk.execute("PRAGMA integrity_check").fetchone()[0])
print("backup deception_events:", chk.execute("SELECT COUNT(*) FROM deception_events").fetchone()[0])
print("backup chat_messages:", chk.execute("SELECT COUNT(*) FROM chat_messages").fetchone()[0])
print("backup current_affection:", chk.execute("SELECT COUNT(*) FROM current_affection").fetchone()[0])
chk.close()

h = hashlib.sha256()
with open(BAK, "rb") as f:
    for chunk in iter(lambda: f.read(1 << 20), b""):
        h.update(chunk)
print("BACKUP path:", BAK)
print("BACKUP size:", os.path.getsize(BAK))
print("BACKUP sha256:", h.hexdigest())
