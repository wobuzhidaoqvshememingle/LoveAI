"""R4 survey: query zombie account wx_brandprivatemsg (READ ONLY)."""
import sqlite3, json

DB = r"F:\LoveAI_Portable\LoveAI-v2\data\loveai.db"
conn = sqlite3.connect(DB)
conn.row_factory = sqlite3.Row
cur = conn.cursor()

# 1) find zombie account row
print("=== persons matching brandprivate ===")
rows = cur.execute(
    "SELECT id, nickname, wechat_nickname, wxid, wxids, aliases, gender, "
    "occupation, is_active, created_at, updated_at "
    "FROM persons "
    "WHERE id LIKE '%brandprivate%' OR nickname LIKE '%brandprivate%' "
    "   OR wechat_nickname LIKE '%brandprivate%' OR wxid LIKE '%brandprivate%'"
).fetchall()
for r in rows:
    print(json.dumps(dict(r), ensure_ascii=False, indent=2))

if not rows:
    # broader: search all persons
    print("=== no direct match, dumping all person ids ===")
    allp = cur.execute("SELECT id, nickname, wechat_nickname, wxid, is_active FROM persons").fetchall()
    for r in allp:
        print(json.dumps(dict(r), ensure_ascii=False))

# 2) message count for those person ids
if rows:
    pids = [r["id"] for r in rows]
    print("\n=== chat_messages distribution ===")
    for pid in pids:
        cnt = cur.execute(
            "SELECT direction, COUNT(*) as n FROM chat_messages WHERE person_id=? GROUP BY direction",
            (pid,),
        ).fetchall()
        total = cur.execute("SELECT COUNT(*) as n FROM chat_messages WHERE person_id=?", (pid,)).fetchone()
        print(f"person_id={pid}  total={total['n']}")
        for r in cnt:
            print(f"   {dict(r)}")
        # sample 3 messages
        samples = cur.execute(
            "SELECT direction, substr(content,1,80) as c, created_at FROM chat_messages WHERE person_id=? ORDER BY created_at LIMIT 3",
            (pid,),
        ).fetchall()
        for s in samples:
            print(f"   sample: {dict(s)}")

# 3) total messages baseline (11608 蛋卷 baseline check)
print("\n=== overall baseline ===")
tot = cur.execute("SELECT COUNT(*) as n FROM chat_messages").fetchone()
print(f"total chat_messages = {tot['n']}")
persons_cnt = cur.execute("SELECT COUNT(*) as n FROM persons").fetchone()
print(f"total persons = {persons_cnt['n']}")
active = cur.execute("SELECT COUNT(*) as n FROM persons WHERE is_active=1").fetchone()
print(f"active persons = {active['n']}")

conn.close()
