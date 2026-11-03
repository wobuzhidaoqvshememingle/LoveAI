# -*- coding: utf-8 -*-
import sqlite3, json
c = sqlite3.connect("file:data/loveai.db?mode=ro", uri=True)
rows = c.execute("SELECT id,gap_type,gap_detail,search_query,used_count FROM self_study_log ORDER BY id DESC LIMIT 12").fetchall()
print("self_study_log 总行数:", c.execute("SELECT COUNT(*) FROM self_study_log").fetchone()[0])
for r in rows:
    print(f"  #{r[0]} [{r[1]}] q={r[4] if r[4] else '-'} :: {r[2][:70]}")
print("---- search_query 清单（证无方法论） ----")
qs = [r[3] for r in c.execute("SELECT DISTINCT search_query FROM self_study_log WHERE search_query IS NOT NULL")]
print("  queries:", qs if qs else "(本轮无未知术语，未发检索——符合红线)")
