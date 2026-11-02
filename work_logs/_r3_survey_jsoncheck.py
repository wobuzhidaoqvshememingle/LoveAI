# -*- coding: utf-8 -*-
import sqlite3, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
print("sqlite lib version:", sqlite3.sqlite_version)
con = sqlite3.connect(":memory:")
try:
    r = con.execute("SELECT json_remove('{\"a\":1,\"b\":2}', '$.b')").fetchone()
    print("json_remove OK ->", r[0])
except Exception as e:
    print("json_remove FAIL:", e)
# also confirm on the real DB connection (read-only)
con2 = sqlite3.connect("file:F:/LoveAI_Portable/LoveAI-v2/data/loveai.db?mode=ro", uri=True)
try:
    r = con2.execute("SELECT json_extract(scores_json, '$.loyalty') FROM current_affection WHERE person_id='0d3d74cd'").fetchone()
    print("json_extract on real DB ->", r[0])  # expect None (egg roll has no loyalty key)
except Exception as e:
    print("json_extract on real DB FAIL:", e)
con.close(); con2.close()
