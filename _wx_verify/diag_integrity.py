# -*- coding: utf-8 -*-
"""复算 oneclick 完整性判据：对6个消息库明文副本检查头部自洽。"""
import os, struct, sqlite3
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
D = os.path.join(ROOT, "data", "wechat_decrypted", "4.x", "db_storage")
src_base = r"E:\xwechat_files\wxid_01ahr1ba97o722_90eb\db_storage"

targets = [
    ("message/message_0.db", "message/message_0.db"),
    ("message/message_1.db", "message/message_1.db"),
    ("message/biz_message_0.db", "message/biz_message_0.db"),
    ("message/media_0.db", "message/media_0.db"),
    ("message/message_fts.db", "message/message_fts.db"),
    ("message/message_resource.db", "message/message_resource.db"),
]
for rel, srel in targets:
    p = os.path.join(D, rel)
    print("="*70)
    print(rel)
    if not os.path.exists(p):
        print("  MISSING decrypted file"); continue
    size = os.path.getsize(p)
    with open(p, "rb") as f:
        head = f.read(100)
    magic = head[:16]
    ps = struct.unpack(">H", head[16:18])[0]
    if ps == 1: ps = 65536
    pages = struct.unpack(">I", head[28:32])[0]
    srcp = os.path.join(src_base, srel)
    src_size = os.path.getsize(srcp) if os.path.exists(srcp) else -1
    src_mt = os.path.getmtime(srcp) if os.path.exists(srcp) else 0
    out_mt = os.path.getmtime(p)
    print(f"  magic_ok={magic==b'SQLite format 3'+bytes([0])}  file_size={size}")
    print(f"  hdr_page_size={ps}  hdr_page_count={pages}  declared={ps*pages}  match={ps*pages==size if pages>0 else 'n/a(pages=0)'}")
    print(f"  src_size={src_size} ratio={round(size/src_size,3) if src_size>0 else 'n/a'}")
    print(f"  out_mtime<src_mtime? {out_mt<src_mt} (freshness)")
    # 实测 page_count
    try:
        con = sqlite3.connect(f"file:{p}?mode=ro", uri=True)
        pc = con.execute("PRAGMA page_count").fetchone()[0]
        fw = con.execute("PRAGMA freelist_count").fetchone()[0]
        print(f"  PRAGMA page_count={pc} freelist={fw}  ps*pc={ps*pc} match={ps*pc==size}")
        ntab = con.execute("SELECT count(*) FROM sqlite_master WHERE type='table'").fetchone()[0]
        print(f"  tables={ntab}")
        con.close()
    except Exception as e:
        print("  open err:", e)
