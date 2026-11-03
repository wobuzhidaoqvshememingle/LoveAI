# -*- coding: utf-8 -*-
"""R6 验证：A 策略 ROW_NUMBER 的 created_at REPLACE('T',' ') 归一化。

构造一个临时库：person P 有 2 条消息，墙钟时间完全相同（同日同时同分同秒），
唯一区别是 created_at 分隔符：一条 'T'、一条空格。
- 修复前：ORDER BY created_at DESC 字典串比较 'T'(84)>' '(32)，
  会把带 T 的那条判为"更新"而保留，空格那条被删。
- 修复后：REPLACE 归一化后两条时间相等，tie-break 落到 id DESC，
  保留 id 较大那条（即后写入的），不依赖分隔符。

同时验证 B 策略旧会话删除在 T/空格混存下不误判。
不碰生产库（db_path 指向临时副本）。
"""
import os
import sqlite3
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from services.chat_retention import run_chat_retention  # noqa: E402


def build_tmp_db() -> str:
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    c = sqlite3.connect(path)
    c.execute(
        """CREATE TABLE chat_messages (
               id INTEGER PRIMARY KEY AUTOINCREMENT,
               person_id TEXT,
               created_at TEXT
           )"""
    )
    # person P: 两条墙钟相同（2026-11-03 10:00:00），分隔符不同。
    # id=1 用 T，id=2 用空格。归一化后时间相等 -> tie-break id DESC -> 保留 id=2。
    c.execute("INSERT INTO chat_messages(person_id, created_at) VALUES('P', '2026-11-03T10:00:00')")
    c.execute("INSERT INTO chat_messages(person_id, created_at) VALUES('P', '2026-11-03 10:00:00')")
    # person Q: 老会话（2020-01-01），带 T 分隔；max_age=180 天应整组删。
    c.execute("INSERT INTO chat_messages(person_id, created_at) VALUES('Q', '2020-01-01T09:00:00')")
    c.execute("INSERT INTO chat_messages(person_id, created_at) VALUES('Q', '2020-01-02 09:00:00')")
    c.commit()
    c.close()
    return path


def main() -> int:
    path = build_tmp_db()
    try:
        # dry_run 先看 will_delete
        rep_dry = run_chat_retention(
            db_path=path, keep_per_person=1, max_age_days=180,
            vacuum=False, dry_run=True,
        )
        print("[dry] A will_delete rows:", rep_dry["per_person_top"])
        print("[dry] B affected_old_sessions:", rep_dry["affected_old_sessions"],
              "old_sessions_top:", rep_dry["old_sessions_top"])

        # 真跑（不 vacuum，副本库无所谓）
        rep = run_chat_retention(
            db_path=path, keep_per_person=1, max_age_days=180,
            vacuum=False, dry_run=False,
        )
        print("[apply] A deleted:", rep["deleted_per_person_rows"],
              "B deleted:", rep["deleted_old_sessions"])

        c = sqlite3.connect(path)
        p_rows = c.execute(
            "SELECT id, created_at FROM chat_messages WHERE person_id='P' ORDER BY id"
        ).fetchall()
        q_rows = c.execute(
            "SELECT id, created_at FROM chat_messages WHERE person_id='Q' ORDER BY id"
        ).fetchall()
        c.close()
        print("[after] P remaining:", p_rows)
        print("[after] Q remaining (should be empty):", q_rows)

        ok = True
        # P：keep=1 应只剩 1 条；归一化后 tie-break id DESC -> id=2（空格那条）
        if len(p_rows) != 1:
            print("FAIL: P should keep exactly 1 row, got", len(p_rows))
            ok = False
        else:
            kept_id, kept_ts = p_rows[0]
            if kept_id != 2:
                print(f"FAIL: P should keep id=2 (normalized tie-break id DESC), kept id={kept_id} ts={kept_ts}")
                ok = False
            else:
                print("PASS: A strategy kept id=2 (later write) regardless of T/space separator")
        # Q：老会话整组删空
        if len(q_rows) != 0:
            print("FAIL: Q old session should be fully deleted, got", q_rows)
            ok = False
        else:
            print("PASS: B strategy deleted old session Q (T/space mixed)")
        print("OVERALL:", "PASS" if ok else "FAIL")
        return 0 if ok else 1
    finally:
        try:
            os.remove(path)
        except OSError:
            pass


if __name__ == "__main__":
    sys.exit(main())
