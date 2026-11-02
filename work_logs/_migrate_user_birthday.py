# -*- coding: utf-8 -*-
"""一次性迁移：persons 加 user_birthday 列 + 回填蛋卷 user_birthday='10月5号'。
短事务 + busy_timeout。备份已在 data/loveai.db.bak_20261103_r2_user_birthday。"""
import sqlite3, os
ROOT = r"F:\LoveAI_Portable\LoveAI-v2"
DB = os.path.join(ROOT, "data", "loveai.db")

c = sqlite3.connect(DB, timeout=10)
c.execute("PRAGMA busy_timeout=10000")
cur = c.cursor()

# 1. 列是否已存在
cols = [r[1] for r in cur.execute("PRAGMA table_info(persers)".replace("persers","persons"))]
print("before cols:", cols)
if "user_birthday" not in cols:
    cur.execute("ALTER TABLE persons ADD COLUMN user_birthday TEXT")
    print("ALTER: added user_birthday TEXT")
else:
    print("column user_birthday already exists")

# 2. 回填蛋卷（仅当为空）
cur.execute("SELECT id, nickname, birthday, occupation, user_birthday FROM persons WHERE id='0d3d74cd'")
row = cur.fetchone()
print("before row:", row)
cur.execute(
    "UPDATE persons SET user_birthday='10月5号', updated_at=datetime('now') "
    "WHERE id='0d3d74cd' AND (user_birthday IS NULL OR user_birthday='')")
print("backfill rows affected:", cur.rowcount)

c.commit()

# 3. 验证
cur.execute("SELECT id, nickname, birthday, occupation, user_birthday FROM persons WHERE id='0d3d74cd'")
print("after row:", cur.fetchone())
cols2 = [r[1] for r in cur.execute("PRAGMA table_info(persons)")]
print("after cols has user_birthday:", "user_birthday" in cols2)

# 确认 11608 红线未动
n = cur.execute("SELECT COUNT(*) FROM chat_messages WHERE person_id='0d3d74cd'").fetchone()[0]
print("chat_messages 0d3d74cd count (must be 11608):", n)
c.close()
print("MIGRATION_OK")
