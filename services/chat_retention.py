"""chat_retention.py — chat_messages 保留策略模块（P1-7）。

策略：
  A. 每会话（person_id）保留最近 keep_per_person 条消息，更老的删除。
  B. 超过 max_age_days 天没说话的 person（MAX(created_at) < now - max_age_days），
     整个 person 的 chat_messages 全部删除（persons 表不动）。

用法：
  from services.chat_retention import run_chat_retention
  report = run_chat_retention(dry_run=True)   # 只 SELECT 计数，不删
  report = run_chat_retention()               # 真删

设计原则：
  - 默认参数保守：keep_per_person=500、max_age_days=180，宁可少删不能误删。
  - dry_run=True 时只跑 SELECT 计数，方便先评估影响面。
  - 分批 DELETE（每批 2000 行），避免大事务锁库。
  - 所有异常 try/except 包住，errors list 记录，绝不让主程序崩。
  - vacuum 只在 dry_run=False 且 DELETE 全部完成后跑。
"""
from __future__ import annotations

import logging
import os
import sqlite3
from datetime import datetime, timedelta
from typing import Optional

logger = logging.getLogger(__name__)

# 模块内默认配置（也可由 config.json 的 chat_retention.* 覆盖）
DEFAULT_KEEP_PER_PERSON = 500
DEFAULT_MAX_AGE_DAYS = 180
DEFAULT_INTERVAL_HOURS = 6
DEFAULT_BATCH_SIZE = 2000


def _resolve_db_path(db_path: Optional[str]) -> str:
    """未显式传 db_path 时，走 runtime_paths 找生产库路径。"""
    if db_path:
        return db_path
    try:
        from services import runtime_paths as _rp
        candidate = os.path.join(_rp.writable_data_dir(), "loveai.db")
        if os.path.exists(candidate):
            return candidate
    except Exception:
        pass
    # 兜底：相对项目根
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(here, "data", "loveai.db")


def _db_size_mb(conn: sqlite3.Connection) -> float:
    try:
        cur = conn.execute("PRAGMA page_count")
        pc = cur.fetchone()[0] or 0
        cur = conn.execute("PRAGMA page_size")
        ps = cur.fetchone()[0] or 0
        return round((pc * ps) / 1024 / 1024, 2)
    except Exception:
        return 0.0


def _threshold_str(max_age_days: int) -> str:
    """生成 'YYYY-MM-DD HH:MM:SS' 格式的时间阈值（与 created_at 列格式一致）。"""
    return (datetime.now() - timedelta(days=max_age_days)).strftime("%Y-%m-%d %H:%M:%S")


def run_chat_retention(
    db_path: Optional[str] = None,
    keep_per_person: int = DEFAULT_KEEP_PER_PERSON,
    max_age_days: int = DEFAULT_MAX_AGE_DAYS,
    vacuum: bool = True,
    dry_run: bool = False,
    batch_size: int = DEFAULT_BATCH_SIZE,
) -> dict:
    """跑一次 chat_messages 保留策略。

    Args:
        db_path: sqlite 库路径；None 则自动解析生产库。
        keep_per_person: 每个 person 保留最近 N 条消息（默认 500）。
        max_age_days: person 最近一条消息早于 now-N 天，则整组删除（默认 180）。
        vacuum: DELETE 完成后是否 VACUUM（dry_run=True 时强制 False）。
        dry_run: True 时只 SELECT 计数，不 DELETE，不 VACUUM。
        batch_size: 每批 DELETE 行数（默认 2000）。

    Returns:
        {
          "db_path": str,
          "dry_run": bool,
          "keep_per_person": int,
          "max_age_days": int,
          "threshold": str,
          "deleted_per_person_rows": int,   # A 策略累计删除行数
          "deleted_old_sessions": int,      # B 策略累计删除行数
          "affected_old_sessions": int,     # B 策略命中的 person 数
          "per_person_top": [...],          # A 策略下删除量最大的前 10 个 person
          "old_sessions_top": [...],        # B 策略下将被删的前 10 个 person
          "vacuum_before_mb": float,
          "vacuum_after_mb": float,
          "errors": [str, ...],
        }
    """
    errors: list = []
    resolved = _resolve_db_path(db_path)
    threshold = _threshold_str(max_age_days)
    report = {
        "db_path": resolved,
        "dry_run": dry_run,
        "keep_per_person": keep_per_person,
        "max_age_days": max_age_days,
        "threshold": threshold,
        "deleted_per_person_rows": 0,
        "deleted_old_sessions": 0,
        "affected_old_sessions": 0,
        "per_person_top": [],
        "old_sessions_top": [],
        "vacuum_before_mb": 0.0,
        "vacuum_after_mb": 0.0,
        "errors": errors,
    }

    # F-R2-11: keep_per_person<=0 / max_age_days<=0 视为「禁用该策略」而非「全删」。
    # 修复前 keep=0 会使 MAX(0,cnt-0)=cnt 全删；max_age=0 会使 threshold=now 命中全部。
    # 两个策略独立短路：任一 <=0 即不删任何行，日志说明「策略已禁用」。
    keep_enabled = keep_per_person > 0
    max_age_enabled = max_age_days > 0

    if not os.path.exists(resolved):
        errors.append(f"db 文件不存在: {resolved}")
        logger.error("[chat_retention] db 文件不存在: %s", resolved)
        return report

    conn: Optional[sqlite3.Connection] = None
    try:
        # sqlite 用只读 WAL 友好的方式打开；写时设 busy_timeout
        conn = sqlite3.connect(resolved, timeout=30.0, isolation_level=None)
        conn.execute("PRAGMA busy_timeout=30000")
        report["vacuum_before_mb"] = _db_size_mb(conn)

        # ---------- B 策略：超过 max_age_days 的旧会话整组删除 ----------
        # F-R2-11: max_age_days<=0 短路为「禁用 B 策略」（threshold=now 会命中全部 person）
        old_persons = []
        if max_age_enabled:
            # 先找出命中的 person_id 列表
            # F-R3(#5): created_at 可能是 'YYYY-MM-DD HH:MM:SS'(空格) 或 isoformat 的
            # 'YYYY-MM-DDTHH:MM:SS'(带 T)。字典串比较时 'T'(84)>' '(32)，会让同日更早的
            # T 分隔消息漏删（保守方向）。这里对 created_at 做 REPLACE('T',' ') 归一化后再比。
            old_persons_sql = (
                "SELECT person_id, MAX(REPLACE(created_at, 'T', ' ')) AS last_ts, COUNT(*) AS cnt "
                "FROM chat_messages GROUP BY person_id "
                "HAVING last_ts < ? ORDER BY cnt DESC"
            )
            try:
                cur = conn.execute(old_persons_sql, (threshold,))
                old_persons = cur.fetchall() or []
            except Exception as e:
                errors.append(f"查询旧会话失败: {e!r}")
                logger.exception("[chat_retention] 查询旧会话失败")
        else:
            logger.info(
                "[chat_retention] B策略已禁用：max_age_days=%d <= 0（不删除任何旧会话）",
                max_age_days,
            )

        report["affected_old_sessions"] = len(old_persons)
        report["old_sessions_top"] = [
            {"person_id": r[0], "last_ts": r[1], "rows": r[2]} for r in old_persons[:10]
        ]
        old_total_rows = sum((r[2] or 0) for r in old_persons)
        logger.info(
            "[chat_retention] B策略命中 %d 个旧会话（<%s），共 %d 行（dry_run=%s）",
            len(old_persons), threshold, old_total_rows, dry_run,
        )

        if not dry_run and old_persons:
            # 分批删除这些 person 的所有消息
            for (pid, _last_ts, _cnt) in old_persons:
                while True:
                    try:
                        cur = conn.execute(
                            "DELETE FROM chat_messages WHERE id IN "
                            "(SELECT id FROM chat_messages WHERE person_id=? LIMIT ?)",
                            (pid, batch_size),
                        )
                        deleted = cur.rowcount or 0
                        report["deleted_old_sessions"] += deleted
                        if deleted < batch_size:
                            break
                    except Exception as e:
                        errors.append(f"删除旧会话 person={pid!r} 失败: {e!r}")
                        logger.exception("[chat_retention] 删除旧会话 person=%r 失败", pid)
                        break

        # ---------- A 策略：每个 person 保留最近 N 条 ----------
        # F-R2-11: keep_per_person<=0 短路为「禁用 A 策略」（MAX(0,cnt-0)=cnt 会全删每会话行）
        per_person_rows = []
        if keep_enabled:
            # 先算一下会删多少行（dry_run 也用这个数）
            per_person_sql = (
                "SELECT person_id, cnt, MAX(0, cnt - ?) AS will_delete FROM ("
                "  SELECT person_id, COUNT(*) AS cnt FROM chat_messages GROUP BY person_id"
                ") ORDER BY will_delete DESC"
            )
            try:
                cur = conn.execute(per_person_sql, (keep_per_person,))
                per_person_rows = cur.fetchall() or []
            except Exception as e:
                errors.append(f"查询每 person 保留量失败: {e!r}")
                logger.exception("[chat_retention] 查询每 person 保留量失败")
        else:
            logger.info(
                "[chat_retention] A策略已禁用：keep_per_person=%d <= 0（不删除任何每会话消息）",
                keep_per_person,
            )

        per_person_top = [
            {"person_id": r[0], "total": r[1], "will_delete": r[2]}
            for r in per_person_rows if (r[2] or 0) > 0
        ]
        report["per_person_top"] = per_person_top[:10]
        per_person_total = sum((r[2] or 0) for r in per_person_rows)
        logger.info(
            "[chat_retention] A策略将删除 %d 行（每 person 保留 %d，dry_run=%s）",
            per_person_total, keep_per_person, dry_run,
        )

        if not dry_run:
            # 真删：用 ROW_NUMBER CTE 找出每个 person 超过 keep_per_person 的 id，分批删
            # 因为 person 数量可能很多，我们按 person 逐个跑分批 DELETE
            # 只有 will_delete > 0 的 person 才需要删
            targets = [r[0] for r in per_person_rows if (r[2] or 0) > 0]
            for pid in targets:
                # 该 person 下，保留最新 N 条；删剩余的旧行
                # 用子查询选 id：按 created_at DESC 排序，跳过前 N，剩下的 id 拿出来分批删
                # F-R6: ORDER BY 同样对 created_at 做 REPLACE('T',' ') 归一化（与 B 策略一致）。
                # 否则同日 'T'(84)>' '(32) 会让带 T 分隔的消息在 ROW_NUMBER 里被错判为"更新"，
                # 可能误删本应保留的空格分隔最新消息 / 误留本应删除的 T 分隔旧消息。
                while True:
                    try:
                        cur = conn.execute(
                            "DELETE FROM chat_messages WHERE id IN ("
                            "  SELECT id FROM ("
                            "    SELECT id, ROW_NUMBER() OVER "
                            "      (PARTITION BY person_id ORDER BY REPLACE(created_at, 'T', ' ') DESC, id DESC) AS rn"
                            "    FROM chat_messages WHERE person_id=?"
                            "  ) WHERE rn > ? LIMIT ?"
                            ")",
                            (pid, keep_per_person, batch_size),
                        )
                        deleted = cur.rowcount or 0
                        report["deleted_per_person_rows"] += deleted
                        if deleted < batch_size:
                            break
                    except Exception as e:
                        errors.append(f"删除每 person 保留 person={pid!r} 失败: {e!r}")
                        logger.exception(
                            "[chat_retention] 删除每 person 保留 person=%r 失败", pid
                        )
                        break

        # ---------- VACUUM ----------
        if vacuum and not dry_run:
            try:
                conn.execute("VACUUM")
                report["vacuum_after_mb"] = _db_size_mb(conn)
                logger.info(
                    "[chat_retention] VACUUM 完成: %.2f MB -> %.2f MB",
                    report["vacuum_before_mb"], report["vacuum_after_mb"],
                )
            except Exception as e:
                errors.append(f"VACUUM 失败: {e!r}")
                logger.exception("[chat_retention] VACUUM 失败")
        else:
            report["vacuum_after_mb"] = report["vacuum_before_mb"]

        logger.info(
            "[chat_retention] 完成 dry_run=%s A删=%d B删=%d B命中person=%d 错误=%d",
            dry_run, report["deleted_per_person_rows"],
            report["deleted_old_sessions"], report["affected_old_sessions"],
            len(errors),
        )
        return report

    except Exception as e:
        errors.append(f"run_chat_retention 顶层异常: {e!r}")
        logger.exception("[chat_retention] 顶层异常")
        return report
    finally:
        if conn is not None:
            try:
                conn.close()
            except Exception:
                pass


if __name__ == "__main__":
    # CLI 入口：python -m services.chat_retention [--apply]
    import json
    import sys
    do_apply = "--apply" in sys.argv
    rep = run_chat_retention(dry_run=not do_apply)
    print(json.dumps(rep, ensure_ascii=False, indent=2, default=str))
