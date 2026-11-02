# -*- coding: utf-8 -*-
"""只读确认：生产库 loveai.db 未被复现脚本污染（复现跑在临时副本上）。"""
import sqlite3, json
DB = r"F:\LoveAI_Portable\LoveAI-v2\data\loveai.db"
c = sqlite3.connect("file:%s?mode=ro" % DB, uri=True)
c.row_factory = sqlite3.Row
pid = c.execute("SELECT value FROM settings WHERE key='active_person_id'").fetchone()["value"]
row = c.execute("SELECT total_score, scores_json, updated_at FROM current_affection WHERE person_id=?", (pid,)).fetchone()
sc = json.loads(row["scores_json"] or "{}")
print("生产库 active_person_id =", pid)
print("生产库 total_score =", row["total_score"], "| intimacy =", sc.get("intimacy"), "| trust =", sc.get("trust"))
print("生产库 updated_at =", row["updated_at"])
c.close()
