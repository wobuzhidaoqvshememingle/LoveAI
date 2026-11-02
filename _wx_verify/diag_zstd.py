# -*- coding: utf-8 -*-
"""验证：WCDB_CT_message_content 非0 时 message_content 是 zstd 压缩。"""
import os, sqlite3, zlib
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
P = os.path.join(ROOT, "data", "wechat_decrypted", "4.x", "db_storage",
                 "message", "message_0.db")
conn = sqlite3.connect(f"file:{P}?mode=ro", uri=True)
conn.row_factory = sqlite3.Row

# 找几张表，统计 WCDB_CT_message_content 分布
tabs = [r[0] for r in conn.execute(
    "SELECT name FROM sqlite_master WHERE type='table' AND name LIKE 'Msg_%'").fetchall()]
print("shard tables:", len(tabs))

try:
    import zstandard as zstd
    print("zstandard available:", zstd.__version__)
    dctx = zstd.ZstdDecompressor()
except Exception as e:
    print("NO zstandard:", e); zstd = None

def try_zstd(b):
    if zstd is None:
        return None
    try:
        return dctx.decompress(b, max_output_size=16*1024*1024)
    except Exception as e:
        return f"[zstd fail: {e}]"

# 抽样：跨表找 WCDB_CT_message_content=4 的行，解压看中文
shown = 0
total_compressed = 0
total_plain = 0
for t in tabs[:40]:
    try:
        rows = conn.execute(
            f'SELECT local_type, create_time, message_content, WCDB_CT_message_content '
            f'FROM "{t}" WHERE WCDB_CT_message_content IS NOT NULL AND WCDB_CT_message_content<>0 '
            f'LIMIT 5').fetchall()
    except Exception:
        continue
    for r in rows:
        total_compressed += 1
        mc = r["message_content"]
        if isinstance(mc, bytes):
            out = try_zstd(mc)
        else:
            out = mc.encode() if isinstance(mc, str) else mc
        if shown < 8 and isinstance(out, bytes):
            txt = out.decode("utf-8", "replace")
            print(f"\n--- table={t[:20]}.. type={r['local_type']} ct={r['WCDB_CT_message_content']} ---")
            print("  decompressed len:", len(out))
            print("  text:", txt[:300])
            shown += 1

# 统计 ct=0 的明文行
for t in tabs[:5]:
    try:
        n = conn.execute(
            f'SELECT count(*) FROM "{t}" WHERE WCDB_CT_message_content=0').fetchone()[0]
        total_plain += n
    except Exception:
        pass
print(f"\nSUMMARY: sampled compressed rows={total_compressed}, plain(ct=0) rows in 5 tables={total_plain}")
conn.close()
