# -*- coding: utf-8 -*-
import sqlite3, os, glob

ROOT = r"F:\LoveAI_Portable\LoveAI-v2"

print("==[1] loveai.db chat_messages ==")
db = os.path.join(ROOT, "data", "loveai.db")
con = sqlite3.connect(db)
cur = con.cursor()
cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='chat_messages'")
print("table exists:", bool(cur.fetchone()))
cur.execute("SELECT COUNT(*) FROM chat_messages")
print("total rows:", cur.fetchone()[0])
cur.execute("SELECT COUNT(*) FROM chat_messages WHERE wechat_msg_id IS NOT NULL OR person_id LIKE 'wx_%'")
print("wx-origin rows:", cur.fetchone()[0])
print("-- 3 sample Chinese rows --")
cur.execute("SELECT person_id, direction, msg_type, substr(content,1,60) FROM chat_messages WHERE length(content)>4 ORDER BY rowid DESC LIMIT 3")
for r in cur.fetchall():
    print("  ", r)
con.close()

print("==[2] decrypted message dbs open with plain sqlite3 ==")
mdir = os.path.join(ROOT, "data", "wechat_decrypted", "4.x", "db_storage", "message")
for f in ["message_0.db","message_1.db","biz_message_0.db","media_0.db","message_fts.db","message_resource.db"]:
    p = os.path.join(mdir, f)
    if not os.path.exists(p):
        print("  MISSING", f); continue
    sz = os.path.getsize(p)
    try:
        c2 = sqlite3.connect(p)
        head = open(p,"rb").read(16)
        tbls = [r[0] for r in c2.execute("SELECT name FROM sqlite_master WHERE type='table' LIMIT 3")]
        print(f"  OK {f:24s} size={sz:>10} header={head[:13]} tables~={tbls}")
        c2.close()
    except Exception as e:
        print("  FAIL", f, e)
print("==[DONE]==")
