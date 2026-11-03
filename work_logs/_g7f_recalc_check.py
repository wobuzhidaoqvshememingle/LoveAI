import sqlite3, os
root = r"F:\LoveAI_Portable\LoveAI-v2"
db = os.path.join(root, "data", "loveai.db")
c = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
c.row_factory = sqlite3.Row

print("=== recalc 审计事件（最新 8 条） ===")
rows = c.execute("SELECT rowid, id, person_id, changed_at, dim, total_before, total_after, stage_before, stage_after, event_type, reason FROM affection_events WHERE person_id='0d3d74cd' ORDER BY rowid DESC LIMIT 8").fetchall()
for r in rows:
    print("  ", dict(r))

print("=== recalc 事件总数 ===")
cnt = c.execute("SELECT COUNT(*) FROM affection_events WHERE event_type='recalc' AND person_id='0d3d74cd'").fetchone()[0]
print(f"  蛋卷 recalc events: {cnt}")

print("=== current_affection 时间戳 ===")
r = c.execute("SELECT person_id, total_score, updated_at FROM current_affection WHERE person_id='0d3d74cd'").fetchone()
print("  ", dict(r))
