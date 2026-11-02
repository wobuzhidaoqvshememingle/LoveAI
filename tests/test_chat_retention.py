"""tests/test_chat_retention.py — P1-7 chat_retention 模块单元测试。

用 tmp_path 建一个临时 sqlite db：
  - 3 个活跃 person 各 600 条消息
  - 1 个 person 的消息全是 200 天前的
跑 run_chat_retention(keep_per_person=500, max_age_days=180)，断言：
  - 每个活跃 person 剩 500 条
  - 200 天前的 person 剩 0 条
  - 返回 dict 里 deleted_* 计数正确
  - dry_run=True 时一行不删
"""
from __future__ import annotations

import os
import sqlite3
from datetime import datetime, timedelta

import pytest

from services.chat_retention import run_chat_retention


def _build_fixture_db(db_path: str) -> None:
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute(
        "CREATE TABLE chat_messages ("
        " id INTEGER PRIMARY KEY AUTOINCREMENT,"
        " person_id TEXT,"
        " direction TEXT,"
        " content TEXT,"
        " msg_type TEXT DEFAULT 'text',"
        " emotion TEXT,"
        " emotion_score REAL,"
        " wechat_msg_id TEXT,"
        " created_at TEXT DEFAULT (datetime('now')),"
        " is_withdrawn INTEGER NOT NULL DEFAULT 0)"
    )
    cur.execute("CREATE TABLE persons (id TEXT PRIMARY KEY)")
    conn.commit()

    now = datetime.now()
    # 3 个活跃 person，各 600 条消息，时间从 now-599 小时 到 now
    for pid in ("p_active_1", "p_active_2", "p_active_3"):
        cur.execute("INSERT INTO persons (id) VALUES (?)", (pid,))
        for i in range(600):
            ts = (now - timedelta(hours=599 - i)).strftime("%Y-%m-%d %H:%M:%S")
            cur.execute(
                "INSERT INTO chat_messages (person_id, direction, content, created_at) "
                "VALUES (?, 'in', 'm', ?)",
                (pid, ts),
            )
    # 1 个沉寂 person，300 条消息全是 200 天前
    old_pid = "p_long_ago"
    cur.execute("INSERT INTO persons (id) VALUES (?)", (old_pid,))
    old_ts = (now - timedelta(days=200)).strftime("%Y-%m-%d %H:%M:%S")
    for i in range(300):
        cur.execute(
            "INSERT INTO chat_messages (person_id, direction, content, created_at) "
            "VALUES (?, 'in', 'old', ?)",
            (old_pid, old_ts),
        )
    conn.commit()
    conn.close()


def test_dry_run_does_not_delete(tmp_path):
    db = tmp_path / "test_dry.db"
    _build_fixture_db(str(db))
    rep = run_chat_retention(
        db_path=str(db), keep_per_person=500, max_age_days=180,
        vacuum=False, dry_run=True,
    )
    # dry_run 不真删
    conn = sqlite3.connect(str(db))
    cnt = conn.execute("SELECT COUNT(*) FROM chat_messages").fetchone()[0]
    conn.close()
    assert cnt == 3 * 600 + 300, f"dry_run 不应删行，实际剩 {cnt}"
    # 但报告里要预估会删多少
    assert rep["deleted_per_person_rows"] == 0  # dry_run 时这个字段是 0
    # per_person_top 应该有 3 个 person（每 person 删 100）
    will_delete_sum = sum(x["will_delete"] for x in rep["per_person_top"])
    assert will_delete_sum >= 300  # 3*100
    assert rep["affected_old_sessions"] == 1  # 命中 1 个沉寂 person


def test_real_run_trims_active_and_purges_old(tmp_path):
    db = tmp_path / "test_real.db"
    _build_fixture_db(str(db))
    rep = run_chat_retention(
        db_path=str(db), keep_per_person=500, max_age_days=180,
        vacuum=False, dry_run=False,
    )
    # 验证结果
    conn = sqlite3.connect(str(db))
    try:
        for pid in ("p_active_1", "p_active_2", "p_active_3"):
            cnt = conn.execute(
                "SELECT COUNT(*) FROM chat_messages WHERE person_id=?", (pid,)
            ).fetchone()[0]
            assert cnt == 500, f"{pid} 应剩 500 条，实际 {cnt}"
        old_cnt = conn.execute(
            "SELECT COUNT(*) FROM chat_messages WHERE person_id='p_long_ago'"
        ).fetchone()[0]
        assert old_cnt == 0, f"p_long_ago 应被整组删除，实际剩 {old_cnt}"
        # persons 表本身不动
        persons_cnt = conn.execute("SELECT COUNT(*) FROM persons").fetchone()[0]
        assert persons_cnt == 4
    finally:
        conn.close()

    # 验证计数：A 策略删了 3*(600-500)=300 行；B 策略删了 300 行
    assert rep["deleted_per_person_rows"] == 300, \
        f"A 策略应删 300，实际 {rep['deleted_per_person_rows']}"
    assert rep["deleted_old_sessions"] == 300, \
        f"B 策略应删 300，实际 {rep['deleted_old_sessions']}"
    assert rep["affected_old_sessions"] == 1
    assert rep["errors"] == [], f"不应有错误: {rep['errors']}"


def test_missing_db_returns_errors(tmp_path):
    db = tmp_path / "nope.db"
    rep = run_chat_retention(db_path=str(db), dry_run=True)
    assert len(rep["errors"]) >= 1
    assert rep["deleted_per_person_rows"] == 0
    assert rep["deleted_old_sessions"] == 0
