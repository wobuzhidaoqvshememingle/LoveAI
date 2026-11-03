# -*- coding: utf-8 -*-
"""R6 残留修复（短事务 + busy_timeout）：
- id=63/65: report_json.stress_index(88.53) 对齐列 stress_index(88, int 口径)
- id=6/61:  report_json.summary(int 0) -> 字符串 "0"
仅 UPDATE financial_reports.report_json；不动列、不动其它表。"""
import sqlite3, json
DB = r"F:\LoveAI_Portable\LoveAI-v2\data\loveai.db"
con = sqlite3.connect(DB, timeout=30)
con.execute("PRAGMA busy_timeout=5000")
con.row_factory = sqlite3.Row
cur = con.cursor()
cur.execute("BEGIN")
try:
    fixed = []
    # stress_index 对齐列（id=63/65）
    for rid in (63, 65):
        r = cur.execute("SELECT id, stress_index, report_json FROM financial_reports WHERE id=?", (rid,)).fetchone()
        col_stress = int(r["stress_index"])
        p = json.loads(r["report_json"])
        old = p.get("stress_index")
        p["stress_index"] = col_stress
        cur.execute("UPDATE financial_reports SET report_json=? WHERE id=?",
                    (json.dumps(p, ensure_ascii=False), rid))
        fixed.append(f"id={rid} stress_index json {old}->{col_stress}")
    # summary 统一字符串（id=6/61）
    for rid in (6, 61):
        r = cur.execute("SELECT id, report_json FROM financial_reports WHERE id=?", (rid,)).fetchone()
        p = json.loads(r["report_json"])
        old = p.get("summary")
        p["summary"] = "0"
        cur.execute("UPDATE financial_reports SET report_json=? WHERE id=?",
                    (json.dumps(p, ensure_ascii=False), rid))
        fixed.append(f"id={rid} summary {old!r}(int)->'0'")
    con.commit()
    print("R6_MIGRATION_OK")
    for f in fixed: print("  ", f)
except Exception as e:
    con.rollback()
    print("R6_ROLLBACK:", e); raise
finally:
    con.close()
