# -*- coding: utf-8 -*-
"""重解全部消息族库到自洽明文（sqlcipher_export 绑定路径），校验头部自洽。
key 不打印。源库只读。"""
import os, sys, sqlite3, struct, time
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
os.chdir(ROOT); sys.path.insert(0, ROOT)
from services import wechat_key_extractor as kx
from services import wechat_db_decryptor as dec

ACCT = r"E:\xwechat_files\wxid_01ahr1ba97o722_90eb"
MSG_DIR = os.path.join(ACCT, "db_storage", "message")
WORK = os.path.join(ROOT, "data", "wechat_decrypted", "4.x", "db_storage", "message")

# 取 key
cached = kx.get_cached_key(os.path.join(MSG_DIR, "message_0.db"))
key = cached["key"] if cached and cached.get("key") else None
if not key:
    g = kx.get_cached_key(os.path.join(kx._CACHE_DIR, "_global.db"))
    key = g["key"] if g else None
print("key loaded:", bool(key), flush=True)

dbs = sorted(f for f in os.listdir(MSG_DIR) if f.endswith(".db"))
print("to re-decrypt:", dbs, flush=True)

for fn in dbs:
    src = os.path.join(MSG_DIR, fn)
    out = os.path.join(WORK, fn)
    t0 = time.time()
    # 清除旧副本与 sidecar
    for p in (out, out+"-wal", out+"-shm"):
        if os.path.exists(p):
            try: os.remove(p)
            except Exception: pass
    try:
        dec.decrypt_db(src, key, out, encryption_type="sqlcipher4")
        # 校验
        size = os.path.getsize(out)
        with open(out, "rb") as f: head = f.read(32)
        ps = struct.unpack(">H", head[16:18])[0]
        if ps == 1: ps = 65536
        pages = struct.unpack(">I", head[28:32])[0]
        ok = (ps*pages == size)
        con = sqlite3.connect(f"file:{out}?mode=ro", uri=True)
        ntab = con.execute("SELECT count(*) FROM sqlite_master WHERE type='table'").fetchone()[0]
        nshard = con.execute("SELECT count(*) FROM sqlite_master WHERE type='table' AND upper(name) LIKE 'MSG_%'").fetchone()[0]
        con.close()
        print(f"[OK] {fn:<24} size={size:<9} pages={pages:<7} selfconsistent={ok} tables={ntab} shards={nshard} ({time.time()-t0:.1f}s)", flush=True)
    except Exception as e:
        print(f"[FAIL] {fn}: {type(e).__name__}: {e}", flush=True)
print("DONE", flush=True)
