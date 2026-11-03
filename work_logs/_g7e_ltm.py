# -*- coding: utf-8 -*-
import sqlite3
c=sqlite3.connect("file:F:/LoveAI_Portable/LoveAI-v2/data/loveai.db?mode=ro",uri=True)
cur=c.cursor()
print(cur.execute("SELECT sql FROM sqlite_master WHERE name='long_term_memory'").fetchone()[0])
cur.execute("SELECT * FROM long_term_memory LIMIT 1")
cols=[d[0] for d in cur.description]
print("COLS:",cols)
for col in cols:
    try:
        rows=list(cur.execute(f"SELECT DISTINCT {col} FROM long_term_memory LIMIT 10"))
        print(f"distinct {col}:",[r[0] for r in rows])
    except Exception as e:
        print(col,"err",e)
c.close()
