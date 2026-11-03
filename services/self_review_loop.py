# -*- coding: utf-8 -*-
"""
离线自我复盘回路（G7e-12 第 4 件）——「不聊天时自己总结哪里犯错/不准，再制定计划补足」。

触发时机：空闲/夜间低峰（每日一次，默认凌晨 3 点），聊天进行中不打扰。
数据源（诚实登记可用性）：
  * chat_messages 相邻轮/跨轮「相似问题重复出现」= 答错/答不准信号（已接，可用）；
  * user_corrections 表：**未找到该表（登记缺失数据源，暂不接）**；
  * AI 自评低 confidence 字段：analysis_orchestrator 无统一低置信标记字段（登记缺失，暂不接）。
产出：
  ① 本周错处清单（按类归类）；
  ② 每条错处自动生成「补足计划」（去联网搜什么 / 补什么进记忆库）；
  ③ 至少执行一条补足（调 WebSearchService + 沉淀进 long_term_memory，复用第 3 件回路）。
落盘：work_logs/self_review_YYYYMMDD.md（用户可翻看）。
频率：每日一次夜间低峰；active 默认开但低优先（config self_review.enabled / self_review.hour）。
最小可用版：复盘清单落盘 + 错处归类 + 一条补足计划真实执行通。
"""
from __future__ import annotations

import datetime as _dt
import logging
import os
import re
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)

_QUESTION_WORDS = (
    "什么", "为什么", "为何", "如何", "怎么", "怎样", "是否", "是不是",
    "多少", "吗", "啥", "咋", "为啥", "哪些", "有没有", "能不能", "?", "？",
)


def _is_question(text: str) -> bool:
    t = (text or "").strip()
    return len(t) >= 4 and any(w in t for w in _QUESTION_WORDS)


def _tokens(text: str) -> set:
    """轻量分词：按非汉字/字母数字切，取长度>=2 的片段做相似度。"""
    parts = re.findall(r"[一-鿿]{2,}|[A-Za-z0-9]{2,}", text or "")
    return set(parts)


def _sim(a: str, b: str) -> float:
    ta, tb = _tokens(a), _tokens(b)
    if not ta or not tb:
        return 0.0
    inter = ta & tb
    return len(inter) / min(len(ta), len(tb))


class SelfReviewLoop:
    """离线复盘：聚类重复问题 → 归类错处 → 生成补足计划 → 执行一条。"""

    def __init__(self, db: Any, config: Any = None,
                 work_logs_dir: str = "work_logs",
                 web_searcher: Any = None,
                 memory: Any = None) -> None:
        self.db = db
        self.config = config or {}
        self.work_logs_dir = work_logs_dir
        self._web_searcher = web_searcher  # 可注入假搜索器做离线验证
        self._memory = memory

    # -- config 读取 ------------------------------------------------------
    def _cfg(self, key: str, default):
        try:
            g = getattr(self.config, "get", None)
            if callable(g):
                v = g(key, None)
                if v is not None:
                    return v
        except Exception:  # noqa: BLE001
            pass
        return default

    # -- 数据源 1：chat_messages 重复相似问题 -----------------------------
    def _gather_repeated_questions(self, days: int = 7) -> List[Dict[str, Any]]:
        """取近 N 天对方(other)发来的问题消息，按相似度聚类，重复>=2 次=答不准信号。"""
        try:
            rows = self.db.fetch_all(
                "SELECT person_id, content, created_at FROM chat_messages "
                "WHERE direction='other' AND is_withdrawn=0 "
                "AND created_at >= datetime('now', :days) "
                "ORDER BY created_at DESC LIMIT 500",
                {"days": f"-{int(days)} day"})
        except Exception as e:  # noqa: BLE001
            logger.debug("复盘读取 chat_messages 失败: %s", e)
            return []
        qs = [r for r in rows if _is_question(str(r.get("content") or ""))]
        clusters: List[Dict[str, Any]] = []
        for q in qs:
            c = str(q.get("content") or "")
            placed = False
            for cl in clusters:
                if _sim(c, cl["representative"]) >= 0.5:
                    cl["items"].append(c)
                    placed = True
                    break
            if not placed:
                clusters.append({"representative": c, "items": [c]})
        repeated = [cl for cl in clusters if len(cl["items"]) >= 2]
        repeated.sort(key=lambda x: len(x["items"]), reverse=True)
        return repeated

    # -- 错处归类 ---------------------------------------------------------
    @staticmethod
    def _categorize(rep: str) -> str:
        if any(w in rep for w in ("怎么", "如何", "步骤", "教程")):
            return "方法/操作类答不准"
        if any(w in rep for w in ("为什么", "原因", "心理", "意思", "说明")):
            return "归因/心理类答不准"
        if any(w in rep for w in ("吗", "是否", "能不能", "该不该")):
            return "判断/建议类答不准"
        return "事实/信息类答不准"

    # G7e-13 A2 复盘错处→修复路径路由表（最小可用：报告里人工可读建议行，不自动执行）
    REPAIR_PATH = {
        "好感度算不准/权重": "算法层调权（affection/权重参数）",
        "画像字段空/OCR没出文字": "采集提取链（画像采集/OCR 提取）",
        "模块写了没接线": "接线链（把模块挂进主链路）",
        "语气话术差": "prompt 层（话术/回复生成润色）",
        "记忆存了召回不到": "召回/索引层（索引/LIKE/向量召回）",
    }

    @classmethod
    def _repair_path(cls, category: str) -> str:
        """按错处类别给一条人工可读的修复路径建议（不自动执行）。"""
        if "归因" in category or "心理" in category:
            return cls.REPAIR_PATH["好感度算不准/权重"]
        if "事实" in category or "信息" in category:
            return cls.REPAIR_PATH["记忆存了召回不到"] + " + web 补足链"
        return cls.REPAIR_PATH["语气话术差"]

    # -- 生成补足计划 -----------------------------------------------------
    def _plan(self, rep: str) -> Dict[str, str]:
        cat = self._categorize(rep)
        # 补足动作 = 联网搜该问题 + 沉淀进记忆
        search_query = rep.strip()
        return {
            "question": rep,
            "category": cat,
            "search_query": search_query,
            "action": f"联网检索「{search_query}」并把结论沉淀进 long_term_memory(source=web_search)",
            "repair_path": self._repair_path(cat),
        }

    # -- 执行一条补足（复用第 3 件：web_search + 落记忆） -----------------
    def _execute_one(self, plan: Dict[str, str], person_id: str = "self_review") -> Dict[str, Any]:
        sunk = 0
        used_web = False
        try:
            from services.web_search_service import WebSearchService
            svc = WebSearchService(config={"web.autofill.enabled": True,
                                           "web.autofill.threshold": 2})
            if self._web_searcher is not None:
                svc._web = self._web_searcher  # 注入
            outcome = svc.retrieve_or_autofill(plan["search_query"])
            used_web = bool(outcome.used_web)
        except Exception as e:  # noqa: BLE001
            return {"used_web": False, "sunk": 0, "error": f"web:{type(e).__name__}:{e}"}

        mem = self._memory
        if mem is None and self.db is not None:
            try:
                from services.memory_service import MemoryService
                mem = MemoryService(db=self.db, config=self.config)
            except Exception:  # noqa: BLE001
                mem = None
        if mem is not None:
            for r in outcome.results:
                if r.retrieved_via != "web_ai":
                    continue
                try:
                    mem.add_memory(
                        person_id=person_id, memory_type="fact",
                        category="self_review_gap",
                        content=f"[复盘补足] Q={plan['search_query']} | {r.title}：{(r.content or '')[:200]}",
                        source="web_search", importance=0.5)
                    sunk += 1
                except Exception:  # noqa: BLE001
                    continue
        return {"used_web": used_web, "sunk": sunk,
                "sources": list(outcome.sources),
                "reason": "" if used_web or sunk else "web_degraded_卡外部"}

    # -- 主入口 -----------------------------------------------------------
    def run(self, days: int = 7) -> Dict[str, Any]:
        repeated = self._gather_repeated_questions(days)
        plans = [self._plan(cl["representative"]) for cl in repeated[:5]]
        executed = []
        if plans:
            executed.append(self._execute_one(plans[0]))  # 至少执行一条
        md_path = self._write_report(days, repeated, plans, executed)
        return {
            "repeated_count": len(repeated),
            "plans": plans,
            "executed": executed,
            "report": md_path,
            "data_sources": {
                "chat_messages_repeat": "connected",
                "user_corrections_table": "NOT_FOUND(登记缺失,未接)",
                "low_confidence_field": "NOT_FOUND(登记缺失,未接)",
            },
        }

    # -- 落盘 -------------------------------------------------------------
    def _write_report(self, days, repeated, plans, executed) -> str:
        os.makedirs(self.work_logs_dir, exist_ok=True)
        day = _dt.datetime.now().strftime("%Y%m%d")
        path = os.path.join(self.work_logs_dir, f"self_review_{day}.md")
        now = _dt.datetime.now().strftime("%Y-%m-%d %H:%M")
        lines = [f"# 离线自我复盘报告 {now}", ""]
        lines.append(f"## 一、本周错处清单（近 {days} 天，重复出现>=2 次的问题=答不准信号）")
        if not repeated:
            lines.append("- （近 N 天无重复问题聚类，暂未发现明显答不准处）")
        for cl in repeated[:5]:
            lines.append(f"- 【{self._categorize(cl['representative'])}】"
                         f"「{cl['representative'][:60]}」（重复 {len(cl['items'])} 次）")
        lines.append("")
        lines.append("## 二、补足计划（每条=联网搜什么+补什么进记忆）")
        if not plans:
            lines.append("- 无")
        for p in plans:
            lines.append(f"- [{p['category']}] {p['action']}")
            lines.append(f"  - 建议修复路径：{p['repair_path']}（人工确认后执行，本步不自动改）")
        lines.append("")
        lines.append("## 三、已执行补足（至少一条）")
        if not executed:
            lines.append("- 无可执行计划")
        for ex in executed:
            lines.append(f"- used_web={ex.get('used_web')} sunk={ex.get('sunk')} "
                         f"reason={ex.get('reason','')} sources={ex.get('sources')}")
        lines.append("")
        lines.append("## 四、数据源可用性（诚实登记）")
        lines.append("- chat_messages 重复聚类：connected")
        lines.append("- user_corrections 表：NOT_FOUND（缺失数据源，未接）")
        lines.append("- AI 低 confidence 自评字段：NOT_FOUND（缺失数据源，未接）")
        with open(path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))
        return path


def maybe_run_daily(db: Any, config: Any = None,
                    work_logs_dir: str = "work_logs",
                    now: Optional[_dt.datetime.datetime] = None) -> Optional[Dict[str, Any]]:
    """夜间低峰每日一次入口（聊天进行中不打扰）。默认开，默认凌晨 3 点。
    可挂到 background_scheduler；当前为独立可调用入口。"""
    cfg = config or {}
    enabled = True
    try:
        g = getattr(cfg, "get", None)
        if callable(g):
            enabled = bool(g("self_review.enabled", True))
    except Exception:  # noqa: BLE001
        pass
    if not enabled:
        return None
    hour = 3
    try:
        g = getattr(cfg, "get", None)
        if callable(g):
            hour = int(g("self_review.hour", 3))
    except Exception:  # noqa: BLE001
        pass
    now = now or _dt.datetime.now()
    if now.hour != hour:
        return None  # 非夜间低峰，不跑（聊天进行中不打扰）
    result = SelfReviewLoop(db, config, work_logs_dir).run()
    # G7e-12 第⑤环：复盘后紧随主动外出自学（低优先，失败不阻断复盘结果）
    try:
        from services.self_learning_loop import SelfLearningLoop
        result["self_learning"] = SelfLearningLoop(
            db=db, config=config, work_logs_dir=work_logs_dir).run()
    except Exception as e:  # noqa: BLE001
        result["self_learning"] = {"error": f"{type(e).__name__}: {e}"}
    return result
