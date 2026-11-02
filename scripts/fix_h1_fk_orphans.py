#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
fix_h1_fk_orphans.py — H1 外键悬空修复迁移脚本

背景：
  chat_messages.person_id 大量指向 persons 表中不存在的 id（实际 FK 是 persons.id，
  不是 persons.wxid）。本脚本不删除任何 chat_messages 行，只向 persons 表批量补
  齐缺失的 person 占位记录，使外键重新闭合。

特性：
  - 幂等：使用 INSERT OR IGNORE（persons.id 为 PK），可重复执行
  - 自动备份由外部完成（跑本脚本前应已有 .bak_* 文件）
  - 打印迁移前后 persons 行数、外键违例计数
"""
import os
import sys
import sqlite3
from datetime import datetime

DB_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'data', 'loveai.db'))


def fetch_orphan_person_ids(con):
    """
    收集所有指向 persons 但不存在的 person_id。
    主集合来自 chat_messages（任务要求）；补充集合来自其他同样 FK -> persons 的表
    （current_affection / tasks / affection_events），以确保最终 foreign_key_check
    真正接近 0。
    """
    cur = con.cursor()
    orphans = set()

    # 1) 主来源：chat_messages
    rows = cur.execute(
        """
        SELECT DISTINCT person_id
        FROM chat_messages
        WHERE person_id IS NOT NULL
          AND person_id NOT IN (SELECT id FROM persons)
        """
    ).fetchall()
    orphans.update(r[0] for r in rows)

    # 2) 补充来源：通过 PRAGMA foreign_key_list 自动发现所有 FK -> persons 的表
    fk_tables = []
    for tbl_row in cur.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall():
        tbl = tbl_row[0]
        try:
            fklist = cur.execute(f'PRAGMA foreign_key_list("{tbl}")').fetchall()
        except sqlite3.Error:
            continue
        for fk in fklist:
            # fk: (id, seq, table, from, to, on_update, on_delete, match)
            if fk[2] == 'persons':
                fk_tables.append((tbl, fk[3]))
                break

    seen_tables = set()
    for tbl, col in fk_tables:
        if tbl == 'chat_messages':
            continue
        if tbl in seen_tables:
            continue
        seen_tables.add(tbl)
        try:
            q = f'SELECT DISTINCT "{col}" FROM "{tbl}" WHERE "{col}" IS NOT NULL'
            existing_ids = set(r[0] for r in cur.execute('SELECT id FROM persons').fetchall())
            for (val,) in cur.execute(q).fetchall():
                if val not in existing_ids:
                    orphans.add(val)
        except sqlite3.Error as e:
            print(f'[warn] skip {tbl}.{col}: {e}', file=sys.stderr)

    return sorted(orphans)


def upsert_person(con, pid):
    """
    以 pid 作为 persons.id 插入占位行。
    - nickname 兜底使用 pid 本身（任务要求）
    - wxid 列同步写入 pid（这些值本来就是 wxid 形态）
    - 其余字段使用 schema 默认值/合理空值
    """
    cur = con.cursor()
    cur.execute(
        """
        INSERT OR IGNORE INTO persons
            (id, nickname, wechat_nickname, gender, birthday, occupation,
             relationship_stage, soul_path, portrait_path, user_perspective_gender,
             created_at, updated_at, is_active, wxid, aliases, wxids, personality_path)
        VALUES
            (?, ?, ?, '', NULL, NULL,
             0, NULL, NULL, NULL,
             datetime('now'), datetime('now'), 1, ?, '[]', '[]', NULL)
        """,
        (pid, pid, '', pid),
    )
    return cur.rowcount


def fk_violation_count(con):
    return len(con.execute('PRAGMA foreign_key_check').fetchall())


def main():
    if not os.path.exists(DB_PATH):
        print(f'[error] db not found: {DB_PATH}', file=sys.stderr)
        sys.exit(1)

    print(f'[info] db = {DB_PATH}')
    con = sqlite3.connect(DB_PATH)
    con.execute('PRAGMA foreign_keys=ON')

    persons_before = con.execute('SELECT COUNT(*) FROM persons').fetchone()[0]
    fk_before = fk_violation_count(con)
    print(f'[before] persons rows = {persons_before}, fk violations = {fk_before}')

    orphans = fetch_orphan_person_ids(con)
    print(f'[info] distinct orphan person_id to upsert = {len(orphans)}')
    if orphans[:5]:
        print(f'[info] sample: {orphans[:5]}')

    inserted = 0
    con.execute('BEGIN')
    try:
        for pid in orphans:
            inserted += upsert_person(con, pid)
        con.commit()
    except Exception as e:
        con.rollback()
        print(f'[error] rollback due to: {e}', file=sys.stderr)
        raise

    persons_after = con.execute('SELECT COUNT(*) FROM persons').fetchone()[0]
    fk_after = fk_violation_count(con)
    print(f'[after ] persons rows = {persons_after} (inserted {inserted} new), fk violations = {fk_after}')

    # 如果还有残余违例，打印出来便于排查
    if fk_after > 0:
        print('[warn] remaining fk violations:')
        for r in con.execute('PRAGMA foreign_key_check').fetchall()[:50]:
            print('  ', r)

    con.close()
    print(f'[done] {datetime.now().isoformat(timespec="seconds")}')


if __name__ == '__main__':
    main()
