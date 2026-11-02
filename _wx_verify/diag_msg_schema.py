# -*- coding: utf-8 -*-
"""诊断：检查已解密的 message_0.db 明文库 schema，找出真正存中文正文的列。
纪律：不打印密钥。只读打开。"""
import os, sqlite3, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
P = os.path.join(ROOT, "data", "wechat_decrypted", "4.x", "db_storage",
                 "message", "message_0.db")

print("plaintext db:", P, "exists=", os.path.exists(P))
with open(P, "rb") as f:
    head = f.read(16)
print("first16 bytes:", head[:16])
print("looks like SQLite header:", head.startswith(b"SQLite format 3"))

conn = sqlite3.connect(f"file:{P}?mode=ro", uri=True)
conn.row_factory = sqlite3.Row

tabs = [r[0] for r in conn.execute(
    "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name").fetchall()]
print("table count:", len(tabs))
print("--- ALL table names ---")
for t in tabs:
    print("   ", t)
import re as _re
msg_tabs = [t for t in tabs if _re.match(r"(?i)^msg_[0-9a-f]{32}$", t)]
print("Msg_<md5> shard tables:", len(msg_tabs), "| sample:", msg_tabs[:5])

# 挑一张行数最大的分片表
def cnt(t):
    try:
        return conn.execute('SELECT count(*) FROM "%s"' % t).fetchone()[0]
    except Exception:
        return 0
msg_tabs.sort(key=lambda t: -cnt(t))
big = msg_tabs[0]
print("\n=== biggest shard table:", big, "rows=", cnt(big))

# 完整建表 SQL
ddl = conn.execute("SELECT sql FROM sqlite_master WHERE name=?", (big,)).fetchone()[0]
print("\n--- CREATE SQL ---")
print(ddl)

cols = conn.execute('PRAGMA table_info("%s")' % big).fetchall()
print("\n--- columns (cid|name|type) ---")
for c in cols:
    print(f"  {c[0]:>2} {c[1]:<24} {c[2]}")

# 取 3 行，逐列打印类型与截断样本
print("\n--- sample rows: each column value preview ---")
rows = conn.execute('SELECT * FROM "%s" ORDER BY rowid LIMIT 3' % big).fetchall()
colnames = [c[1] for c in cols]
for i, r in enumerate(rows):
    print(f"\n##### ROW {i} #####")
    for cn in colnames:
        v = r[cn]
        t = type(v).__name__
        if isinstance(v, bytes):
            prev = v[:24].hex(" ")
            printable = sum(1 for b in v[:64] if 32 <= b < 127)
            print(f"  {cn:<22} {t:<6} len={len(v):<6} head={prev!r} printable64={printable}")
        elif isinstance(v, str):
            print(f"  {cn:<22} {t:<6} len={len(v):<6} text={v[:80]!r}")
        else:
            print(f"  {cn:<22} {t:<6} val={v!r}")

# 统计：在所有候选文本列里，有多少行能解出中文
print("\n--- scan column text-ness across 2000 rows ---")
sample = conn.execute('SELECT * FROM "%s" ORDER BY rowid LIMIT 2000' % big).fetchall()
for cn in colnames:
    if not any(isinstance(r[cn], str) for r in sample):
        continue
    cn_ok = sum(1 for r in sample if isinstance(r[cn], str) and any('一' <= ch <= '鿿' for ch in r[cn]))
    cn_nonempty = sum(1 for r in sample if isinstance(r[cn], str) and r[cn].strip())
    print(f"  col={cn:<22} nonempty={cn_nonempty:<5} has_chinese={cn_ok}")
conn.close()
