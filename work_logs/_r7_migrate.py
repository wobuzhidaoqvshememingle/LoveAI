# -*- coding: utf-8 -*-
"""R7 迁移（短事务 + busy_timeout）：
D-P1: DELETE nontext_annotations 孤儿（chat_message_id 无对应 chat_messages.id）
D-P2: affection_snapshots 缺 health 的旧 18 键行补 health=50.0（对齐 id=29 新形状）
不动 chat_messages；不改 total_score；蛋卷行(id=29)不碰。"""
import sqlite3, json
DB = r"F:\LoveAI_Portable\LoveAI-v2\data\loveai.db"
con = sqlite3.connect(DB, timeout=30)
con.execute("PRAGMA busy_timeout=5000")
con.row_factory = sqlite3.Row
cur = con.cursor()
cur.execute("BEGIN")
try:
    # D-P1
    before = cur.execute("SELECT COUNT(*) c FROM nontext_annotations").fetchone()["c"]
    cur.execute("""
        DELETE FROM nontext_annotations
        WHERE chat_message_id NOT IN (SELECT id FROM chat_messages)
    """)
    deleted = cur.rowcount
    after = cur.execute("SELECT COUNT(*) c FROM nontext_annotations").fetchone()["c"]
    remain_orphan = cur.execute("""
        SELECT COUNT(*) c FROM nontext_annotations n
        LEFT JOIN chat_messages m ON n.chat_message_id=m.id WHERE m.id IS NULL
    """).fetchone()["c"]

    # D-P2
    rows = cur.execute("SELECT id, scores_json FROM affection_snapshots").fetchall()
    fixed = []
    for r in rows:
        p = json.loads(r["scores_json"])
        if "health" not in p:
            p["health"] = 50.0  # 中性补值（对齐 id=29 新形状的 50.0）
            cur.execute("UPDATE affection_snapshots SET scores_json=? WHERE id=?",
                        (json.dumps(p, ensure_ascii=False), r["id"]))
            fixed.append(r["id"])
    con.commit()
    print("R7_MIGRATION_OK")
    print(f"  D-P1 nontext_annotations: before={before} deleted={deleted} after={after} remain_orphan={remain_orphan}")
    print(f"  D-P2 affection_snapshots health added to ids={fixed} (n={len(fixed)})")
except Exception as e:
    con.rollback()
    print("R7_ROLLBACK:", e); raise
finally:
    con.close()
