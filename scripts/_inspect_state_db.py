# -*- coding: utf-8 -*-
"""读 router_state.db（SQLite），看持久化的禁用/冷却/限流状态，还原运行态 eligible 真相。"""
import sqlite3, os
from pathlib import Path
DB = str(Path(__file__).resolve().parents[1] / "data" / "free_router" / "router_state.db")
print("db exists:", os.path.exists(DB), "size:", os.path.getsize(DB))
con = sqlite3.connect(DB)
cur = con.cursor()
cur.execute("SELECT name FROM sqlite_master WHERE type='table'")
tables = [r[0] for r in cur.fetchall()]
print("tables:", tables)
for t in tables:
    try:
        cur.execute(f"SELECT * FROM {t}")
        rows = cur.fetchall()
        cols = [d[0] for d in cur.description]
        print(f"\n== {t} ({len(rows)} rows) cols={cols} ==")
        for r in rows[:30]:
            print("  ", r)
    except Exception as e:
        print(f"  {t} ERR {e}")
con.close()
