# -*- coding: utf-8 -*-
"""实测：用现有 decryptor 全新导出 message_0.db，看产物尺寸 vs 源尺寸。
再对产物 VACUUM 一次，看是否收敛到 page_count*page_size。key 不打印。"""
import os, sys, sqlite3, struct
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
os.chdir(ROOT); sys.path.insert(0, ROOT)
from services import wechat_key_extractor as kx
from services.collectors import env
from services import wechat_db_decryptor as dec

ACCT = r"E:\xwechat_files\wxid_01ahr1ba97o722_90eb"
src = os.path.join(ACCT, "db_storage", "message", "message_0.db")
out = os.path.join(ROOT, "data", "_fresh_msg0.db")

# 取 key
cached = kx.get_cached_key(src)
key = cached["key"] if cached and cached.get("key") else None
if not key:
    g = kx.get_cached_key(os.path.join(kx._CACHE_DIR, "_global.db"))
    key = g["key"] if g else None
print("key loaded:", bool(key), "mask", (key[:4]+"..."+key[-4:]) if key else None)

for suf in ("", "-wal", "-shm"):
    if os.path.exists(out+suf): os.remove(out+suf)

print("src size:", os.path.getsize(src))
dec.decrypt_db(src, key, out, encryption_type="sqlcipher4")
print("fresh out size:", os.path.getsize(out))

with open(out,"rb") as f: head=f.read(32)
ps = struct.unpack(">H", head[16:18])[0]; pages = struct.unpack(">I", head[28:32])[0]
print(f"after export: page_size={ps} hdr_pages={pages} declared={ps*pages} filesize={os.path.getsize(out)}")

# VACUUM 重整
con = sqlite3.connect(out)
con.execute("PRAGMA wal_checkpoint(TRUNCATE)")
con.close()
con = sqlite3.connect(out)
con.execute("VACUUM")
con.close()
print("after vacuum size:", os.path.getsize(out))
with open(out,"rb") as f: head=f.read(32)
ps = struct.unpack(">H", head[16:18])[0]; pages = struct.unpack(">I", head[28:32])[0]
print(f"after vacuum: page_size={ps} hdr_pages={pages} declared={ps*pages} match={ps*pages==os.path.getsize(out)}")
# 验证中文
con = sqlite3.connect(f"file:{out}?mode=ro", uri=True)
n = con.execute("SELECT count(*) FROM sqlite_master WHERE type='table' AND name LIKE 'Msg_%'").fetchone()[0]
print("Msg_ shards:", n)
con.close()
