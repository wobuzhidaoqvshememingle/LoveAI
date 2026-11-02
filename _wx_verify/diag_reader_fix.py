# -*- coding: utf-8 -*-
"""验证 reader 补丁：对 message_0.db 的几张表抽样，content 应为可读中文/XML。"""
import os, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
os.chdir(ROOT); sys.path.insert(0, ROOT)
from services.wechat_db_reader import _decode_wcdb_content
import sqlite3, re

P = os.path.join(ROOT, "data", "wechat_decrypted", "4.x", "db_storage",
                "message", "message_0.db")
con = sqlite3.connect(f"file:{P}?mode=ro", uri=True)
tabs = [r[0] for r in con.execute(
    "SELECT name FROM sqlite_master WHERE type='table' AND name LIKE 'Msg_%'").fetchall()]
print("shards:", len(tabs))

shown_text = 0
shown_app = 0
total_rows = 0
chinese_rows = 0
for t in tabs:
    try:
        rows = con.execute(
            f'SELECT local_type, create_time, message_content, WCDB_CT_message_content '
            f'FROM "{t}" WHERE WCDB_CT_message_content IS NOT NULL '
            f'LIMIT 40').fetchall()
    except Exception:
        continue
    for lt, ct, mc, wct in rows:
        total_rows += 1
        txt = _decode_wcdb_content(mc)
        has_cn = any('一' <= ch <= '鿿' for ch in txt)
        if has_cn:
            chinese_rows += 1
        # 文字消息 type=1 (低32位)
        real_type = lt & 0xFFFFFFFF
        if real_type == 1 and shown_text < 5 and txt.strip():
            print(f"\n[TEXT type=1 ct={wct}] {txt[:120]}")
            shown_text += 1
        elif real_type != 1 and shown_app < 3 and txt.strip():
            print(f"\n[APP/other type={real_type} ct={wct}] {txt[:160]}")
            shown_app += 1
    if shown_text >= 5 and shown_app >= 3:
        break

print(f"\n=== sampled rows={total_rows}, rows_with_chinese={chinese_rows}, "
      f"pct={round(100*chinese_rows/max(total_rows,1),1)}% ===")
con.close()
