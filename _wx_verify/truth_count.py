# -*- coding: utf-8 -*-
"""独立对账：统计所有消息族明文库里 Msg% 表的总行数（不含 reader 自述）。"""
import os, sqlite3, glob
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
MD = os.path.join(ROOT, "data", "wechat_decrypted", "4.x", "db_storage", "message")
total = 0
per_db = {}
for db in sorted(glob.glob(os.path.join(MD, "*.db"))):
    base = os.path.basename(db)
    if not (base.startswith("message") or base.startswith("biz_message")):
        continue
    try:
        con = sqlite3.connect("file:%s?mode=ro" % db.replace("\\","/"), uri=True)
        tabs = [r[0] for r in con.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND upper(name) LIKE 'MSG%'")]
        s = 0
        for t in tabs:
            try:
                s += con.execute('SELECT count(*) FROM "%s"' % t).fetchone()[0]
            except Exception:
                pass
        per_db[base] = (len(tabs), s)
        total += s
        con.close()
    except Exception as e:
        per_db[base] = ("ERR", str(e))
for k,v in per_db.items():
    print(f"  {k:<24} shards={v[0]:<5} rows={v[1]}")
print("TRUTH total Msg% rows =", total)
