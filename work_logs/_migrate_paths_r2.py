# -*- coding: utf-8 -*-
"""F-R2-12：蛋卷 soul_path/personality_path 绝对路径 -> 相对路径（相对 writable_data_dir）。

短事务 BEGIN IMMEDIATE + busy_timeout。迁移后两列值形如：
  persons\\0d3d74cd\\SOUL.md
  persons\\0d3d74cd\\personality.json
读取点用 os.path.join(writable_data_dir(), rel) 解析回绝对。
"""
import os, sys, sqlite3
sys.path.insert(0, r"F:\LoveAI_Portable\LoveAI-v2")
from services import runtime_paths as _rp

DB = r"F:\LoveAI_Portable\LoveAI-v2\data\loveai.db"
PID = "0d3d74cd"
ROOT = _rp.writable_data_dir()  # = F:\LoveAI_Portable\LoveAI-v2\data
print("writable_data_dir() =", ROOT)

conn = sqlite3.connect(DB, timeout=5.0)
try:
    conn.execute("PRAGMA busy_timeout = 5000")
    conn.execute("BEGIN IMMEDIATE")
    row = conn.execute(
        "SELECT soul_path, personality_path FROM persons WHERE id=?", (PID,)
    ).fetchone()
    if not row:
        print("!! 未找到蛋卷行，回滚")
        conn.rollback(); raise SystemExit(1)
    old_soul, old_pers = row[0] or "", row[1] or ""
    print("BEFORE soul_path      =", repr(old_soul))
    print("BEFORE personality_path=", repr(old_pers))

    def to_rel(abs_path: str) -> str:
        if not abs_path:
            return abs_path
        if os.path.isabs(abs_path):
            prefix = ROOT.rstrip("\\/") + os.sep
            if abs_path.lower().startswith(prefix.lower()):
                return abs_path[len(prefix):]
        return abs_path  # 已经是相对路径或不在本根下，保持原样

    new_soul = to_rel(old_soul)
    new_pers = to_rel(old_pers)
    print("AFTER  soul_path      =", repr(new_soul))
    print("AFTER  personality_path=", repr(new_pers))

    conn.execute(
        "UPDATE persons SET soul_path=?, personality_path=?, updated_at=datetime('now') "
        "WHERE id=?", (new_soul, new_pers, PID),
    )
    conn.commit()
    print("COMMIT OK")

    # 复核
    row2 = conn.execute(
        "SELECT soul_path, personality_path FROM persons WHERE id=?", (PID,)
    ).fetchone()
    print("VERIFY soul_path       =", repr(row2[0]))
    print("VERIFY personality_path=", repr(row2[1]))
finally:
    conn.close()
