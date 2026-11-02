# -*- coding: utf-8 -*-
import sqlite3, hashlib, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
DB = r"F:\LoveAI_Portable\LoveAI-v2\data\loveai.db"
c = sqlite3.connect("file:" + DB.replace("\\", "/") + "?mode=ro", uri=True)
print("integrity:", c.execute("PRAGMA integrity_check").fetchone()[0])
print("chat_messages:", c.execute("SELECT COUNT(*) FROM chat_messages").fetchone()[0])
print("egg:", c.execute("SELECT COUNT(*) FROM chat_messages WHERE person_id='0d3d74cd'").fetchone()[0])
print("_startup_probe exists:", c.execute("SELECT COUNT(*) FROM sqlite_master WHERE type='table' AND name='_startup_probe'").fetchone()[0])
print("stage_log egg:", c.execute("SELECT id,person_id,stage_from,stage_to,score_at,changed_at FROM affection_stage_log WHERE person_id='0d3d74cd'").fetchall())
c.close()
h = hashlib.sha256(open(DB, "rb").read()).hexdigest()
print("FINAL loveai.db sha256:", h)
