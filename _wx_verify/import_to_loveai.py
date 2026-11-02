# -*- coding: utf-8 -*-
"""把解密+zstd解压后的微信消息真正写入 LoveAI 主库 data/loveai.db。
- 复用 services.wechat_db_reader.WeChatDBReader（已补 zstd 解压）。
- 直接 INSERT 到 chat_messages（与 wechat_importer._batch_import 同构）。
- person_id = talker_id（每个联系人=一个 person）；direction 按 is_sender。
- 去重：wechat_msg_id(server_id) 唯一，INSERT OR IGNORE。
key 不打印。源库只读。
"""
import os, sys, time, sqlite3, datetime
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
os.chdir(ROOT); sys.path.insert(0, ROOT)

from services import wechat_key_extractor as kx
from services.wechat_db_reader import WeChatDBReader

ACCT = r"E:\xwechat_files\wxid_01ahr1ba97o722_90eb"
LOVAI = os.path.join(ROOT, "data", "loveai.db")

# 取 key（不打印）
cached = kx.get_cached_key(os.path.join(ACCT, "db_storage", "message", "message_0.db"))
key = cached["key"] if cached and cached.get("key") else None
if not key:
    g = kx.get_cached_key(os.path.join(kx._CACHE_DIR, "_global.db"))
    key = g["key"] if g else None
print("key loaded:", bool(key), flush=True)

reader = WeChatDBReader(ACCT, key, version="4.x")

# 备份 loveai.db 后再写
import shutil
bkp = LOVAI + ".bak_20261030"
if not os.path.exists(bkp):
    shutil.copy2(LOVAI, bkp)
    print("loveai.db backed up ->", bkp, flush=True)

conn = sqlite3.connect(LOVAI)
conn.execute("PRAGMA journal_mode=WAL")
conn.execute("PRAGMA synchronous=N")

t0 = time.time()
total = 0
inserted = 0
chinese = 0
batch = []
BATCH_N = 2000
contacts = set()
CAP = int(os.environ.get("IMPORT_CAP", "0"))  # 0=不限制

def strip_prefix(txt):
    # WCDB 在正文前带了一行 "wxid_xxx:\n" 或 "num@openim:\n"，去掉
    if "\n" in txt:
        head, rest = txt.split("\n", 1)
        if ((":" in head or "@" in head) and len(head) < 60
                and not head.startswith("<") and not head.startswith("<?xml")):
            return rest.strip()
    return txt

try:
    for m in reader.read_messages():
        total += 1
        if CAP and total > CAP:
            break
        content = (m.get("content") or "").strip()
        if not content:
            continue
        content = strip_prefix(content)
        if not content:
            continue
        has_cn = any('一' <= ch <= '鿿' for ch in content)
        if has_cn:
            chinese += 1
        talker = m.get("talker_id") or "unknown"
        contacts.add(talker)
        direction = "sent" if m.get("is_sender") == 1 else "received"
        ts = m.get("create_time") or 0
        try:
            iso = datetime.datetime.fromtimestamp(int(ts)).strftime("%Y-%m-%d %H:%M:%S")
        except Exception:
            iso = None
        batch.append((
            "wx_" + talker,
            direction,
            content[:4000],
            m.get("type_name") or "text",
            str(m.get("msg_id") or ""),
            iso,
            1 if "revokemsg" in content.lower() else 0,
        ))
        if len(batch) >= BATCH_N:
            cur = conn.executemany(
                "INSERT OR IGNORE INTO chat_messages"
                "(person_id, direction, content, msg_type, wechat_msg_id, created_at, is_withdrawn)"
                " VALUES (?,?,?,?,?,?,?)", batch)
            inserted += cur.rowcount if cur.rowcount and cur.rowcount > 0 else len(batch)
            conn.commit()
            batch.clear()
            if total % 10000 < BATCH_N:
                print(f"  ...scanned={total} chinese={chinese} elapsed={time.time()-t0:.0f}s", flush=True)
    if batch:
        cur = conn.executemany(
            "INSERT OR IGNORE INTO chat_messages"
            "(person_id, direction, content, msg_type, wechat_msg_id, created_at, is_withdrawn)"
            " VALUES (?,?,?,?,?,?,?)", batch)
        inserted += cur.rowcount if cur.rowcount and cur.rowcount > 0 else len(batch)
        conn.commit()
except Exception as e:
    import traceback; traceback.print_exc()
finally:
    conn.commit()
    final = conn.execute(
        "SELECT count(*) FROM chat_messages WHERE person_id LIKE 'wx_%'").fetchone()[0]
    distinct_p = conn.execute(
        "SELECT count(DISTINCT person_id) FROM chat_messages WHERE person_id LIKE 'wx_%'").fetchone()[0]
    print(f"\n=== DONE ===", flush=True)
    print(f"scanned_total={total}  chinese_rows={chinese}", flush=True)
    print(f"wx_ rows now in loveai.chat_messages = {final}", flush=True)
    print(f"distinct wx persons = {distinct_p}", flush=True)
    conn.close()
print("elapsed", round(time.time()-t0,1), "s", flush=True)
