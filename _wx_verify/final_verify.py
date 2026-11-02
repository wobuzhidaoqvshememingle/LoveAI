# -*- coding: utf-8 -*-
import sqlite3
c = sqlite3.connect(r'F:\LoveAI_Portable\LoveAI-v2\data\loveai.db')
print("chat_messages total:", c.execute("SELECT count(*) FROM chat_messages").fetchone()[0])
print("wx_ imported rows:", c.execute("SELECT count(*) FROM chat_messages WHERE person_id LIKE 'wx_%'").fetchone()[0])
print("distinct wx persons:", c.execute("SELECT count(DISTINCT person_id) FROM chat_messages WHERE person_id LIKE 'wx_%'").fetchone()[0])
print("wx_ with chinese:", c.execute("SELECT count(*) FROM chat_messages WHERE person_id LIKE 'wx_%' AND content GLOB '*[一-龥]*'").fetchone()[0])
print("by direction:", c.execute("SELECT direction, count(*) FROM chat_messages WHERE person_id LIKE 'wx_%' GROUP BY direction").fetchall())
print("\n--- 3 real Chinese text samples (privacy-masked) ---")
rows = c.execute(
    "SELECT person_id, direction, created_at, substr(content,1,50) FROM chat_messages "
    "WHERE person_id LIKE 'wx_%' AND msg_type='text' AND content NOT LIKE '<%' "
    "AND content GLOB '*[一-龥]*' AND length(content) BETWEEN 3 AND 40 "
    "ORDER BY RANDOM() LIMIT 5").fetchall()
for r in rows:
    pid = r[0]
    masked = pid[:6] + "***" + pid[-4:] if len(pid) > 12 else pid
    print(f"  [{masked}|{r[1]}|{r[2]}] {r[3]}")
c.close()
