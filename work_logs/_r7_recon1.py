# -*- coding: utf-8 -*-
import sqlite3, json
DB = r"F:\LoveAI_Portable\LoveAI-v2\data\loveai.db"
con = sqlite3.connect("file:"+DB.replace("\\","/")+"?mode=ro", uri=True)
con.row_factory = sqlite3.Row
cur = con.cursor()

def cols(t):
    return [tuple(r) for r in cur.execute(f"PRAGMA table_info({t})")]

print("== nontext_annotations schema ==")
for c in cols("nontext_annotations"): print("  ", c)
tot = cur.execute("SELECT COUNT(*) c FROM nontext_annotations").fetchone()["c"]
print("  total rows:", tot)

# 孤儿判定：chat_message_id 在 chat_messages 中不存在
orphan = cur.execute("""
  SELECT COUNT(*) c FROM nontext_annotations n
  LEFT JOIN chat_messages m ON n.chat_message_id = m.id
  WHERE m.id IS NULL
""").fetchone()["c"]
print("  orphan rows (chat_message_id not in chat_messages):", orphan)

# chat_messages 主键
print("== chat_messages schema ==")
for c in cols("chat_messages"): print("  ", c)

# 孤儿 chat_message_id 分布样例
print("== orphan chat_message_id 样例（前20）==")
for r in cur.execute("""
  SELECT n.id ann_id, n.chat_message_id, n.person_id, n.created_at
  FROM nontext_annotations n LEFT JOIN chat_messages m ON n.chat_message_id=m.id
  WHERE m.id IS NULL ORDER BY n.id LIMIT 20
"""):
    print("  ", dict(r))

# 孤儿 chat_message_id 是否落在 chat_messages.id 范围外
rng = cur.execute("SELECT MIN(id) mn, MAX(id) mx FROM chat_messages").fetchone()
print("  chat_messages id range:", dict(rng))
# 孤儿 id 的分布：是否集中在某段
print("== orphan chat_message_id 值分布(前10) ==")
for r in cur.execute("""
  SELECT n.chat_message_id, COUNT(*) c FROM nontext_annotations n
  LEFT JOIN chat_messages m ON n.chat_message_id=m.id WHERE m.id IS NULL
  GROUP BY n.chat_message_id ORDER BY c DESC LIMIT 10
"""):
    print("  ", dict(r))

# 看一条有效行 vs 孤儿行的完整内容
print("== 有效行样例 ==")
for r in cur.execute("""
  SELECT n.* FROM nontext_annotations n JOIN chat_messages m ON n.chat_message_id=m.id LIMIT 2
"""):
    print("  ", dict(r))

print("\n== affection_snapshots schema ==")
for c in cols("affection_snapshots"): print("  ", c)
con.close()
