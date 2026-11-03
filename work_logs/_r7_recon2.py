# -*- coding: utf-8 -*-
import sqlite3, json
DB = r"F:\LoveAI_Portable\LoveAI-v2\data\loveai.db"
con = sqlite3.connect("file:"+DB.replace("\\","/")+"?mode=ro", uri=True)
con.row_factory = sqlite3.Row
cur = con.cursor()

print("== 孤儿样例（前15）==")
for r in cur.execute("""
  SELECT n.id ann_id, n.chat_message_id, n.media_type, n.label, n.source, n.created_at
  FROM nontext_annotations n LEFT JOIN chat_messages m ON n.chat_message_id=m.id
  WHERE m.id IS NULL ORDER BY n.id LIMIT 15
"""):
    print("  ", dict(r))

print("== 有效行样例 ==")
for r in cur.execute("""
  SELECT n.id ann_id, n.chat_message_id, n.media_type, n.label, n.created_at
  FROM nontext_annotations n JOIN chat_messages m ON n.chat_message_id=m.id LIMIT 5
"""):
    print("  ", dict(r))

rng = cur.execute("SELECT MIN(id) mn, MAX(id) mx FROM chat_messages").fetchone()
print("chat_messages id range:", dict(rng))
rng2 = cur.execute("SELECT MIN(chat_message_id) mn, MAX(chat_message_id) mx FROM nontext_annotations").fetchone()
print("nontext chat_message_id range:", dict(rng2))

# 孤儿 chat_message_id 是否都 > chat_messages max（即指向被删/后删的大 id）
hi = cur.execute("""
  SELECT COUNT(*) c FROM nontext_annotations n LEFT JOIN chat_messages m ON n.chat_message_id=m.id
  WHERE m.id IS NULL AND n.chat_message_id > (SELECT MAX(id) FROM chat_messages)
""").fetchone()["c"]
print("orphans with chat_message_id > chat_messages.max(id):", hi)
lo = cur.execute("""
  SELECT COUNT(*) c FROM nontext_annotations n LEFT JOIN chat_messages m ON n.chat_message_id=m.id
  WHERE m.id IS NULL AND n.chat_message_id <= (SELECT MAX(id) FROM chat_messages)
""").fetchone()["c"]
print("orphans within chat_messages id range (gap/tombstone):", lo)

# created_at 分布：孤儿 vs 有效
print("== nontext_annotations created_at 月份分布 ==")
for r in cur.execute("""
  SELECT substr(n.created_at,1,7) mon,
    SUM(CASE WHEN m.id IS NULL THEN 1 ELSE 0 END) orphan,
    COUNT(*) total
  FROM nontext_annotations n LEFT JOIN chat_messages m ON n.chat_message_id=m.id
  GROUP BY mon ORDER BY mon
"""):
    print("  ", dict(r))

print("\n== affection_snapshots ==")
print(" schema:", [tuple(c) for c in cur.execute("PRAGMA table_info(affection_snapshots)")])
tot = cur.execute("SELECT COUNT(*) c FROM affection_snapshots").fetchone()["c"]
print(" total rows:", tot)
# 找快照数据列（可能叫 snapshot_json / data / raw）
cols = [c[1] for c in cur.execute("PRAGMA table_info(affection_snapshots)")]
print(" columns:", cols)
con.close()
