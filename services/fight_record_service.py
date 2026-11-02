# -*- coding: utf-8 -*-
"""
LoveAI v2.1 - 吵架记录与防翻旧账服务（P2 缺口补建）

需求出处：docs/需求日志.md
  - 第35条：吵架模块——记录每次吵架原因与解决方案，下次吵架自动提醒别翻旧账，
    目标是共同解决问题、培养默契，不是争谁对谁错比输赢。
  - 第540/592条对账缺口：record_fight / prevent_old_account_next_time
    「记录每次吵架原因和解决方案，下次吵架自动提醒别翻旧账」——既有代码只有
    冲突场景识别（analysis_orchestrator）与修复策略（combination_playbook），
    无吵架历史落库与防翻旧账提醒，本模块补齐该最小闭环。

设计约束（与项目既有服务层一致）：
  - 纯 Python 服务层，不 import PySide6；
  - 本地 JSON 文件持久化（data/fight_records.json），全部本地不上云；
  - 可选注入 db（预留接线口，当前不依赖）；
  - 所有方法防御性处理，异常返回空默认值，绝不抛栈给 UI 层。

防翻旧账判定口径（简单确定性，不调 LLM）：
  - 抽取原因文本的 2 字词组（滑窗，去停用词）；
  - 重合度 = 历史原因与新原因的共同 2 字词数 / 新原因 2 字词总数；
  - 双条件视为「同一症结复发」：①共同词 >= 2 个（至少两个主题词命中，防单字巧合）；
    ②重合度 >= 0.25（短文本下同主题通常 1/4 以上词组重合）。
  - 命中后提醒优先指向「就事论事 + 上次解法是否兑现」，明确禁止把旧账当弹药。
"""
from __future__ import annotations

import json
import logging
import os
import re
import time
from datetime import datetime, timedelta
from typing import Any, Optional, TYPE_CHECKING

if TYPE_CHECKING:
    pass

logger = logging.getLogger(__name__)

_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_DEFAULT_DATA_DIR = os.path.join(_PROJECT_ROOT, "data")
_DEFAULT_STORE = os.path.join(_DEFAULT_DATA_DIR, "fight_records.json")

# 停用词（不参与症结重合度计算）
_STOP_TOKENS = {
    "我们", "你们", "他们", "就是", "那个", "这个", "因为", "所以", "但是",
    "怎么", "什么", "为什么", "总是", "一直", "每次", "时候", "一下", "自己",
    "对方", "觉得", "感觉", "真的", "还是", "已经", "没有", "不是", "不想",
}


def _extract_keywords(text: str) -> set[str]:
    """从原因文本提取 2 字词组集合（滑窗，去停用词/标点/数字）。

    口径说明：只取 2 字滑窗——3/4 字滑窗会引入大量跨词噪声碎片（如"次又"/
    "到还"/"又迟"），既稀释分母、又造成"必须有长词组重合"的误判门槛；中文吵架
    原因通常很短（5-12字），共同语义信号恰恰落在 2 字词（迟到/不接/电话/爽约）。
    """
    if not text:
        return set()
    cleaned = re.sub(r"[^\u4e00-\u9fa5a-zA-Z]", "", str(text))
    tokens: set[str] = set()
    for i in range(len(cleaned) - 1):
        tok = cleaned[i:i + 2]
        if tok in _STOP_TOKENS:
            continue
        tokens.add(tok)
    return tokens


def _overlap(a: set[str], b: set[str]) -> float:
    """简化 Jaccard：b 中被 a 覆盖的比例（历史症结被新原因命中多少）。"""
    if not a or not b:
        return 0.0
    hit = len(a & b)
    return hit / max(len(b), 1)


class FightRecordService:
    """吵架记录 + 防翻旧账提醒。

    Usage:
        svc = FightRecordService()
        svc.record_fight("p_001", cause="他又忘了我们约定的时间")
        svc.mark_resolved(fight_id, solution="约定手机日历双提醒")
        tip = svc.prevent_old_account("p_001", new_cause="这次又迟到半小时")
    """

    def __init__(self, store_path: Optional[str] = None, db: Any = None) -> None:
        self.store_path = store_path or _DEFAULT_STORE
        self.db = db  # 预留接线口：未来可替换为 DB 表
        os.makedirs(os.path.dirname(self.store_path), exist_ok=True)
        self._ensure_file()

    # ------------------------------------------------------------------ #
    # 持久化
    # ------------------------------------------------------------------ #
    def _ensure_file(self) -> None:
        if not os.path.exists(self.store_path):
            try:
                with open(self.store_path, "w", encoding="utf-8") as f:
                    json.dump({"fights": []}, f, ensure_ascii=False, indent=2)
            except OSError as e:
                logger.warning("fight_records 文件初始化失败: %s", e)

    def _load(self) -> dict:
        try:
            with open(self.store_path, "r", encoding="utf-8") as f:
                return json.load(f)
        except (OSError, json.JSONDecodeError) as e:
            logger.warning("fight_records 读取失败，返回空库: %s", e)
            return {"fights": []}

    def _save(self, data: dict) -> None:
        try:
            tmp = self.store_path + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            os.replace(tmp, self.store_path)
        except OSError as e:
            logger.exception("fight_records 写入失败: %s", e)

    # ------------------------------------------------------------------ #
    # 对外接口
    # ------------------------------------------------------------------ #
    def record_fight(self, person_id: str, cause: str,
                     context: Optional[str] = None) -> dict:
        """记录一次吵架。

        :param person_id: 对象 ID
        :param cause: 吵架原因（一句话，客观描述事件，不写评判）
        :param context: 可选补充背景
        :return: 落库后的吵架记录 dict
        """
        data = self._load()
        fight_id = f"fight_{int(time.time())}_{len(data.get('fights', [])) + 1:04d}"
        record = {
            "id": fight_id,
            "person_id": person_id,
            "cause": (cause or "").strip(),
            "context": (context or "").strip(),
            "solution": None,
            "resolved": False,
            "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "resolved_at": None,
        }
        data.setdefault("fights", []).append(record)
        self._save(data)
        logger.info("吵架已记录 id=%s person=%s cause=%s", fight_id, person_id, cause)
        return record

    def mark_resolved(self, fight_id: str, solution: str) -> bool:
        """吵架和解：记录当时约定的解决方案。"""
        data = self._load()
        for rec in data.get("fights", []):
            if rec.get("id") == fight_id:
                rec["resolved"] = True
                rec["solution"] = (solution or "").strip()
                rec["resolved_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                self._save(data)
                logger.info("吵架已和解 id=%s solution=%s", fight_id, solution)
                return True
        return False

    def list_fights(self, person_id: Optional[str] = None,
                    limit: int = 20) -> list[dict]:
        """列出吵架记录（默认按时间倒序）。"""
        data = self._load()
        fights = data.get("fights", [])
        if person_id:
            fights = [r for r in fights if r.get("person_id") == person_id]
        return sorted(fights, key=lambda r: r.get("created_at", ""), reverse=True)[:limit]

    def prevent_old_account(self, person_id: str,
                            new_cause: Optional[str] = None,
                            lookback_days: int = 180) -> dict:
        """下次吵架时调用：自动提醒别翻旧账。

        :param person_id: 对象 ID
        :param new_cause: 本次吵架原因（用于识别「同一症结复发」）
        :param lookback_days: 回看窗口
        :return: {"should_warn": bool, "reminder": str, "related_fights": [...]}
        """
        cutoff = datetime.now() - timedelta(days=lookback_days)
        fights = [
            r for r in self.list_fights(person_id=person_id, limit=100)
            if r.get("created_at", "") and
            datetime.strptime(r["created_at"], "%Y-%m-%d %H:%M:%S") >= cutoff
        ]
        if not fights:
            return {
                "should_warn": False,
                "reminder": "",
                "related_fights": [],
                "tip": "这是关系里第一次有记录的摩擦，就事论事解决即可。",
            }

        new_tokens = _extract_keywords(new_cause or "")
        related: list[dict] = []
        for rec in fights:
            old_tokens = _extract_keywords(rec.get("cause", ""))
            score = _overlap(new_tokens, old_tokens)
            common = new_tokens & old_tokens
            if new_cause and len(common) >= 2 and score >= 0.25:
                related.append({**rec, "match_score": round(score, 2)})

        # 未和解的历史未决问题（即使不重合也要提示）
        unresolved = [r for r in fights if not r.get("resolved")][:3]

        lines: list[str] = []
        if related:
            top = sorted(related, key=lambda r: -r["match_score"])[0]
            lines.append(
                f"注意：本次原因「{new_cause}」与 {top['created_at']} 那次"
                f"「{top['cause']}」是同一症结（重合度{top['match_score']:.0%}）。"
            )
            if top.get("solution"):
                lines.append(f"  当时约定的解法是「{top['solution']}」——先确认它有没有兑现，"
                             "而不是重提这件事本身。")
            else:
                lines.append("  那次当时没定下解法，这次正好把「以后同类情况怎么办」谈清楚。")
        if unresolved:
            lines.append(f"另有 {len(unresolved)} 次未和解的旧摩擦："
                         + "；".join(r["cause"] for r in unresolved[:3])
                         + "。这次别把它们当弹药一起翻出来。")

        if not lines:
            reminder = ("目标是共同解决这次的问题、培养默契，"
                        "不是争谁对谁错。先谈这次的感受，不翻旧账。")
        else:
            reminder = ("｜".join(lines)
                        + "。全程目标：解决本次问题 + 定下下次同类情况的处理方式，"
                          "不翻旧账、不人身攻击、不说分手狠话。")

        return {
            "should_warn": bool(lines),
            "reminder": reminder,
            "related_fights": related,
            "unresolved_count": len(unresolved),
        }
