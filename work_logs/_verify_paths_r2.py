# -*- coding: utf-8 -*-
"""F-R2-12 最小验证：写入为相对、读取可解析回绝对并打开成功。"""
import os, sys, sqlite3
sys.path.insert(0, r"F:\LoveAI_Portable\LoveAI-v2")
from services import runtime_paths as _rp

DB = r"F:\LoveAI_Portable\LoveAI-v2\data\loveai.db"
PID = "0d3d74cd"
ROOT = _rp.writable_data_dir()

conn = sqlite3.connect("file:%s?mode=ro" % DB, uri=True)
row = conn.execute("SELECT soul_path, personality_path FROM persons WHERE id=?", (PID,)).fetchone()
db_soul, db_pers = row[0], row[1]
conn.close()
print("DB soul_path        =", repr(db_soul))
print("DB personality_path =", repr(db_pers))

# 模拟读取点解析逻辑（与 service_facade:1453 / main_window:1747 一致）
def resolve(p):
    if p and not os.path.isabs(p):
        p = os.path.join(ROOT, p)
    return p

abs_soul = resolve(db_soul)
abs_pers = resolve(db_pers)
print("\nresolved soul abs =", abs_soul)
print("resolved pers abs =", abs_pers)
print("soul exists:", os.path.exists(abs_soul), "| pers exists:", os.path.exists(abs_pers))

with open(abs_soul, "r", encoding="utf-8") as f:
    txt = f.read()
print("SOUL.md opened OK, len =", len(txt), "| head:", txt[:30].replace(chr(10), " "))

# 模拟写入点构造的相对值
pid = PID
soul_rel = os.path.join("persons", pid, "SOUL.md")
print("\nwrite-point relative =", repr(soul_rel), "| matches DB:", soul_rel == db_soul)

ok = (not os.path.isabs(db_soul)) and os.path.exists(abs_soul) and (soul_rel == db_soul)
print("\nVERDICT:", "PASS" if ok else "FAIL")
