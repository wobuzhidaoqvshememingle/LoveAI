# -*- coding: utf-8 -*-
import sqlite3
DB = r"F:\LoveAI_Portable\LoveAI-v2\data\loveai.db"
con = sqlite3.connect("file:%s?mode=ro" % DB, uri=True)
cur = con.cursor()
print("=== settings keys ===")
for r in cur.execute("SELECT key, value FROM settings WHERE key LIKE '%person%' OR key LIKE '%active%'"):
    print(r)
print("=== current_affection columns ===")
print([x[1] for x in cur.execute("PRAGMA table_info(current_affection)").fetchall()])
print("=== current_affection rows ===")
for r in cur.execute("SELECT person_id, total_score, scores_json FROM current_affection"):
    print(r)
con.close()
