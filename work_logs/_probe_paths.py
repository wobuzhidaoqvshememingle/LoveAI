# -*- coding: utf-8 -*-
import sqlite3
DB = r"F:\LoveAI_Portable\LoveAI-v2\data\loveai.db"
c = sqlite3.connect("file:%s?mode=ro" % DB, uri=True)
c.row_factory = sqlite3.Row
r = c.execute("SELECT id, soul_path, personality_path FROM persons WHERE id='0d3d74cd'").fetchone()
print("id:", r["id"])
print("soul_path:", repr(r["soul_path"]))
print("personality_path:", repr(r["personality_path"]))
# 顺带看 persons 表里所有非空 soul_path 的前缀分布
print("\n--- distinct soul_path prefixes (非空) ---")
for row in c.execute("SELECT DISTINCT soul_path FROM persons WHERE soul_path IS NOT NULL AND soul_path != '' LIMIT 20"):
    print(repr(row[0]))
print("\n--- distinct personality_path (非空) ---")
for row in c.execute("SELECT DISTINCT personality_path FROM persons WHERE personality_path IS NOT NULL AND personality_path != '' LIMIT 20"):
    print(repr(row[0]))
c.close()
