# -*- coding: utf-8 -*-
"""R6 对照：用修复前的 .bak 模块跑同一个边界用例，证明 bug 存在。"""
import importlib.util
import importlib.machinery
import os
import sqlite3
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

BAK = os.path.join(ROOT, "services", "chat_retention.py.bak_20261103_r6_retention")

loader = importlib.machinery.SourceFileLoader("chat_retention_old", BAK)
spec = importlib.util.spec_from_loader("chat_retention_old", loader)
old_mod = importlib.util.module_from_spec(spec)
loader.exec_module(old_mod)


def build_tmp_db() -> str:
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    c = sqlite3.connect(path)
    c.execute("CREATE TABLE chat_messages (id INTEGER PRIMARY KEY AUTOINCREMENT, person_id TEXT, created_at TEXT)")
    c.execute("INSERT INTO chat_messages(person_id, created_at) VALUES('P', '2026-11-03T10:00:00')")
    c.execute("INSERT INTO chat_messages(person_id, created_at) VALUES('P', '2026-11-03 10:00:00')")
    c.commit()
    c.close()
    return path


path = build_tmp_db()
try:
    old_mod.run_chat_retention(db_path=path, keep_per_person=1, max_age_days=180, vacuum=False, dry_run=False)
    c = sqlite3.connect(path)
    p_rows = c.execute("SELECT id, created_at FROM chat_messages WHERE person_id='P' ORDER BY id").fetchall()
    c.close()
    print("[OLD/bak] P remaining:", p_rows)
    kept = p_rows[0]
    if kept[0] == 1:
        print("CONFIRMED BUG: old code kept id=1 (T-separator row) due to 'T'(84)>' '(32) string sort,")
        print("  i.e. it arbitrarily preferred the T-separator message over the later-written space-separator one.")
    else:
        print("Note: old code kept id=", kept[0])
finally:
    os.remove(path)
