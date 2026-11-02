# -*- coding: utf-8 -*-
"""R5 W6-1 迁移：清洗 financial_reports 存量脏数据（短事务 + busy_timeout）。
- consumption_level 中文/无/unknown -> 标准枚举 {low,mid,mid_high,high}
- suggested_amount_limit<=0 -> 按 _estimate_from_signals(raw_signals) 重算（无信号=6765）
- 同步 report_json 内同名键（get_latest_report 会用 report_json 覆盖列值）
仅写 financial_reports；不动 chat_messages 等其它表。"""
import sqlite3, json, sys, os
sys.path.insert(0, r"F:\LoveAI_Portable\LoveAI-v2")
from services.financial_analyzer import FinancialAnalyzer  # noqa: E402

DB = r"F:\LoveAI_Portable\LoveAI-v2\data\loveai.db"
STD = {"low", "mid", "mid_high", "high"}
LEVEL_MAP = {"中": "mid", "中高": "mid_high", "低": "low", "高": "high",
             "无": "mid", "unknown": "mid"}

fa = object.__new__(FinancialAnalyzer)  # 纯函数，跳过 __init__/建表

con = sqlite3.connect(DB, timeout=30)
con.execute("PRAGMA busy_timeout=5000")
con.row_factory = sqlite3.Row
cur = con.cursor()

cur.execute("BEGIN")
try:
    rows = cur.execute("""
        SELECT id, consumption_level, suggested_amount_limit, raw_signals, report_json
        FROM financial_reports
        WHERE suggested_amount_limit <= 0
           OR consumption_level NOT IN ('low','mid','mid_high','high')
    """).fetchall()
    n_level = n_limit = 0
    for r in rows:
        rid = r["id"]
        old_level = r["consumption_level"]
        old_limit = r["suggested_amount_limit"] or 0

        # 1) 枚举映射
        new_level = LEVEL_MAP.get(old_level, old_level)
        if new_level not in STD:
            raise RuntimeError(f"id={rid} 映射后仍非法: {new_level!r}")
        level_changed = (new_level != old_level)

        # 2) limit<=0 重算
        new_limit = old_limit
        limit_changed = False
        if old_limit <= 0:
            try:
                sigs = json.loads(r["raw_signals"]) if r["raw_signals"] else []
            except Exception:
                sigs = []
            new_limit = float(fa._estimate_from_signals(sigs)["suggested_amount_limit"])
            limit_changed = True

        # 3) 重建 report_json
        try:
            rj = json.loads(r["report_json"]) if r["report_json"] else {}
            if not isinstance(rj, dict):
                rj = {}
        except Exception:
            rj = {}
        rj["consumption_level"] = new_level
        rj["suggested_amount_limit"] = new_limit
        new_rj = json.dumps(rj, ensure_ascii=False)

        cur.execute(
            "UPDATE financial_reports SET consumption_level=?, suggested_amount_limit=?, report_json=? WHERE id=?",
            (new_level, new_limit, new_rj, rid),
        )
        if level_changed: n_level += 1
        if limit_changed: n_limit += 1

    con.commit()
    print(f"MIGRATION_OK rows_touched={len(rows)} level_fixed={n_level} limit_fixed={n_limit}")
except Exception as e:
    con.rollback()
    print("MIGRATION_ROLLBACK:", e)
    raise
finally:
    con.close()
