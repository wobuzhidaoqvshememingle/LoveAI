# -*- coding: utf-8 -*-
import sqlite3
c = sqlite3.connect(r'F:\LoveAI_Portable\LoveAI-v2\data\loveai.db')
print("total wx_ rows:", c.execute("SELECT count(*) FROM chat_messages WHERE person_id LIKE 'wx_%'").fetchone()[0])
print("\n--- 3 real Chinese samples (text msgs, content not XML) ---")
rows = c.execute(
    "SELECT person_id, direction, msg_type, created_at, substr(content,1,60) "
    "FROM chat_messages WHERE person_id LIKE 'wx_%' AND msg_type='text' "
    "AND content NOT LIKE '<%' AND length(content) BETWEEN 2 AND 40 "
    "ORDER BY created_at DESC LIMIT 8").fetchall()
for r in rows:
    print("  ", r)
c.close()
