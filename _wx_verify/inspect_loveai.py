# -*- coding: utf-8 -*-
import sqlite3
c = sqlite3.connect(r'F:\LoveAI_Portable\LoveAI-v2\data\loveai.db')
tabs = [r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")]
print("tables with chat/message/wechat:")
for t in tabs:
    if any(k in t.lower() for k in ("chat","message","wechat","person")):
        print("  ", t)
print("\n--- chat_messages schema ---")
try:
    for r in c.execute("PRAGMA table_info(chat_messages)"):
        print("  ", tuple(r))
    print("rows:", c.execute("SELECT count(*) FROM chat_messages").fetchone()[0])
    print("distinct person_id:", c.execute("SELECT person_id, count(*) FROM chat_messages GROUP BY person_id").fetchall()[:10])
except Exception as e:
    print("chat_messages err:", e)
c.close()
