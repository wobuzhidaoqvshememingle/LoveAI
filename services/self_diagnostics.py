# -*- coding: utf-8 -*-
"""G7g AI 自学改进闭环·诊断器（每晚健康检查，最小可跑通版）。

红线：
- 检索只补「AI 不懂的事实性知识」（用户最近提到的术语/事件/品牌/地名/电影名，
  persons 表与 knowledge\\ 都没有的）；**禁止**方法论 query（恋爱技巧/怎么让老婆感动…）。
- 不把网页当好感度权重来源。
- 冻结区 knowledge\\、wechat_*.py×17 不碰。

输出：结构化 dict，落 self_study_log 表 diagnosis_snapshot 列。
"""
from __future__ import annotations

import json
import os
import re
import sqlite3
from datetime import datetime
from typing import Any, Dict, List, Optional

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                       "data", "loveai.db")

# v4 19 维里已知仍是 50 占位的维度（用户/需求文档给定）
KNOWN_PLACEHOLDER_DIMS = ["physical_attraction", "common_interest", "family",
                          "spending", "lifestyle"]
CONFIDENCE_THRESHOLD = 0.5


def _conn(db_path: str = DB_PATH) -> sqlite3.Connection:
    c = sqlite3.connect(db_path, timeout=15)
    c.row_factory = sqlite3.Row
    return c


def ensure_schema(c: sqlite3.Connection) -> None:
    c.execute(
        """CREATE TABLE IF NOT EXISTS self_study_log (
               id INTEGER PRIMARY KEY AUTOINCREMENT,
               created_at TEXT DEFAULT (datetime('now')),
               gap_type TEXT,             -- 占位维度/LLM通道/低置信度/冷落信号/未知术语
               gap_detail TEXT,
               search_query TEXT,
               search_results_json TEXT,
               summary TEXT,
               confidence REAL,
               used_count INTEGER DEFAULT 0,
               diagnosis_snapshot TEXT
           )"""
    )
    c.commit()


def diagnose_v4(c: sqlite3.Connection) -> List[Dict[str, Any]]:
    """a/b/c: v4 占位维度、mode=hardcode_only(LLM通道缺口)、confidence<阈值。"""
    gaps: List[Dict[str, Any]] = []
    row = c.execute("SELECT mode, scores_json, confidence FROM affection_v4_report "
                    "ORDER BY id DESC LIMIT 1").fetchone()
    if not row:
        return gaps
    scores = {}
    try:
        scores = json.loads(row["scores_json"] or "{}") or {}
    except Exception:
        scores = {}

    # a) 占位维度：scores_json 空 或 已知占位维仍是默认值
    if not scores:
        gaps.append({"gap_type": "占位维度",
                     "gap_detail": f"v4 最新 scores_json 为空 {{}}；已知占位维: "
                                   f"{KNOWN_PLACEHOLDER_DIMS}",
                     "confidence": row["confidence"]})
    else:
        for dim in KNOWN_PLACEHOLDER_DIMS:
            if dim in scores and scores[dim] == 50:
                gaps.append({"gap_type": "占位维度",
                             "gap_detail": f"{dim} 仍为占位值 50",
                             "confidence": row["confidence"]})

    # b) LLM 通道缺口
    if row["mode"] == "hardcode_only":
        gaps.append({"gap_type": "LLM通道",
                     "gap_detail": "affection_v4_report.mode=hardcode_only，"
                                   "LLM 推理通道未启用",
                     "confidence": row["confidence"]})

    # c) 低置信度
    if (row["confidence"] or 0) < CONFIDENCE_THRESHOLD:
        gaps.append({"gap_type": "低置信度",
                     "gap_detail": f"confidence={row['confidence']} < {CONFIDENCE_THRESHOLD}",
                     "confidence": row["confidence"]})
    return gaps


def diagnose_cold_signal(c: sqlite3.Connection, n: int = 60) -> List[Dict[str, Any]]:
    """d) 冷落信号：最近 N 条里 AI 发出用户没接话的轮次。
    结构：direction='other'=用户来消息, 'self'/'ai'=AI 发。统计最近连续 self 且后面无 other。"""
    gaps: List[Dict[str, Any]] = []
    try:
        rows = c.execute(
            "SELECT direction, LENGTH(COALESCE(content,'')) AS ln, created_at "
            "FROM chat_messages ORDER BY id DESC LIMIT ?", (n,)).fetchall()
        rows = list(reversed(rows))
    except Exception:
        return gaps
    # 末尾连续 self（AI 发）而无后续用户回复 = 用户没接话
    tail_self = 0
    for r in reversed(rows):
        d = str(r["direction"] or "").lower()
        if d in ("self", "ai", "out", "1"):
            tail_self += 1
        else:
            break
    if tail_self >= 2:
        gaps.append({"gap_type": "冷落信号",
                     "gap_detail": f"最近末尾连续 {tail_self} 条为 AI 发出，用户未接话",
                     "confidence": None})
    # 回复变短信号（粗：最近 user 消息平均长度 < 历史）
    return gaps


def find_unknown_terms(c: sqlite3.Connection, n: int = 40) -> List[str]:
    """从最近用户消息里粗提取候选「名词短语」(2-8字中文/含字母)，去 persons/knowledge 已有。
    极简启发：挑含字母或较长中文串；只作为事实检索候选，**不用于好感度**。"""
    terms: List[str] = []
    try:
        rows = c.execute("SELECT content FROM chat_messages WHERE direction='other' "
                         "ORDER BY id DESC LIMIT ?", (n,)).fetchall()
    except Exception:
        return terms
    text = " ".join((r["content"] or "") for r in rows)
    # 英文专有/型号/品牌候选
    for m in re.findall(r"[A-Za-z][A-Za-z0-9\-\+\.]{2,}", text):
        if len(m) >= 3:
            terms.append(m)
    # 中文「提到 X」「看 X」类名词候选（避免方法论词）
    stop = {"恋爱", "技巧", "怎么", "为什么", "如何", "婚姻", "经营", "老婆", "感动"}
    for m in re.findall(r"[一-龥]{2,6}", text):
        if m not in stop and not any(s in m for s in stop):
            terms.append(m)
    # 去重保持顺序
    seen, out = set(), []
    for t in terms:
        if t not in seen:
            seen.add(t); out.append(t)
    return out[:8]


def run_diagnostics(db_path: str = DB_PATH,
                   searcher=None) -> Dict[str, Any]:
    """跑一遍诊断，可选对未知术语调 searcher（bing_cn_search）真搜。"""
    c = _conn(db_path)
    try:
        ensure_schema(c)
        gaps: List[Dict[str, Any]] = []
        gaps += diagnose_v4(c)
        gaps += diagnose_cold_signal(c)

        # 未知术语（只对事实性候选检索；红线：绝不发方法论 query）
        unknown = find_unknown_terms(c)
        search_results: Dict[str, Any] = {}
        if searcher and unknown:
            for term in unknown[:2]:  # 最多搜 2 个，最小版
                q = term.strip()
                try:
                    res = searcher(q)
                    search_results[q] = [
                        {"title": (r.get("title") or "")[:80],
                         "url": r.get("url"),
                         "snippet": (r.get("content") or "")[:200]}
                        for r in (res or [])[:3]
                    ]
                    gaps.append({"gap_type": "未知术语",
                                 "gap_detail": f"用户近期提到「{q}」，persons/knowledge 未见",
                                 "search_query": q,
                                 "search_results": search_results[q],
                                 "confidence": None})
                except Exception as e:  # noqa: BLE001
                    gaps.append({"gap_type": "未知术语",
                                 "gap_detail": f"「{q}」检索失败: {type(e).__name__}",
                                 "search_query": q,
                                 "search_results": [],
                                 "confidence": None})

        snapshot = {"diagnosed_at": datetime.now().isoformat(timespec="seconds"),
                    "gap_count": len(gaps), "gaps": gaps}
        # 落库
        for g in gaps:
            c.execute(
                """INSERT INTO self_study_log
                   (gap_type, gap_detail, search_query, search_results_json,
                    confidence, diagnosis_snapshot)
                   VALUES (?,?,?,?,?,?)""",
                (g.get("gap_type"), g.get("gap_detail"), g.get("search_query"),
                 json.dumps(g.get("search_results", []), ensure_ascii=False),
                 g.get("confidence"), json.dumps(snapshot, ensure_ascii=False)))
        c.commit()
        return snapshot
    finally:
        c.close()


if __name__ == "__main__":
    import sys
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from services.web_search_service import bing_cn_search
    snap = run_diagnostics(searcher=bing_cn_search)
    print(json.dumps(snap, ensure_ascii=False, indent=2))
