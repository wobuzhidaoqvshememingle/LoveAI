"""R4 survey: check 蛋卷 baseline and zombie registration source."""
import sqlite3, json

DB = r"F:\LoveAI_Portable\LoveAI-v2\data\loveai.db"
conn = sqlite3.connect(DB)
conn.row_factory = sqlite3.Row
cur = conn.cursor()

# 蛋卷 baseline
print("=== active persons (is_active=1) ===")
rows = cur.execute("SELECT id, nickname, wechat_nickname, wxid FROM persons WHERE is_active=1").fetchall()
for r in rows:
    print(json.dumps(dict(r), ensure_ascii=False))
    # message count
    cnt = cur.execute("SELECT COUNT(*) as n FROM chat_messages WHERE person_id=?", (r["id"],)).fetchone()
    print(f"   messages: {cnt['n']}")

# check if 11608 baseline exists
print("\n=== top 10 persons by message count ===")
rows2 = cur.execute("""
    SELECT p.id, p.nickname, p.wechat_nickname, p.is_active, COUNT(c.id) as msg_cnt
    FROM persons p LEFT JOIN chat_messages c ON p.id = c.person_id
    GROUP BY p.id ORDER BY msg_cnt DESC LIMIT 10
""").fetchall()
for r in rows2:
    print(json.dumps(dict(r), ensure_ascii=False))

conn.close()
