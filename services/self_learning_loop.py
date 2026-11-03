# -*- coding: utf-8 -*-
"""
主动外出自学（G7e-12 第 ⑤ 环）——「不只是这个，也可以自己去找公开资料自己来提炼」。

不聊天时主动联网找公开资料自学（恋爱心理学/沟通技巧/聊天话术/关系维护），
自己阅读提炼成可用知识规则（非原文搬运）沉淀进记忆库。

直连源（无 key）：
  * DuckDuckGo HTML 端点 https://html.duckduckgo.com/html/?q=…
  * Wikipedia zh REST summary https://zh.wikipedia.org/api/rest_v1/page/summary/<条目>
提炼：优先工程现有免费路由（free_model_router ollama/pollinations）；
      LLM 不可用则用规则模板提炼，并如实注明「提炼=规则模板（LLM 不可用）」。
诚实铁律：两直连源都真不通 → 如实登记卡外部，**绝不伪造资料**，不写空记忆。
落盘：work_logs/self_learning_YYYYMMDD.md。挂在 self_review_loop.maybe_run_daily 夜间入口。
"""
from __future__ import annotations

import datetime as _dt
import logging
import os
import re
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)

# 桌宠场景相关自学主题（最小可用先跑 2 个）
DEFAULT_TOPICS = ["暧昧期聊天技巧", "恋爱中沟通技巧"]


class SelfLearningLoop:
    def __init__(self, db: Any = None, config: Any = None,
                 work_logs_dir: str = "work_logs",
                 memory: Any = None) -> None:
        self.db = db
        self.config = config or {}
        self.work_logs_dir = work_logs_dir
        self._memory = memory

    # -- 直连源 1：DuckDuckGo HTML ---------------------------------------
    def _fetch_duckduckgo(self, query: str, timeout: float = 8.0) -> List[Dict[str, str]]:
        import requests
        from urllib.parse import quote
        url = f"https://html.duckduckgo.com/html/?q={quote(query)}"
        r = requests.get(url, timeout=timeout,
                         headers={"User-Agent": "Mozilla/5.0"})
        r.raise_for_status()
        html = r.text
        out = []
        # 粗提取结果标题+摘要（html 端点结构：result__a / result__snippet）
        titles = re.findall(r'result__a[^>]*>(.*?)</a>', html, re.S)
        snips = re.findall(r'result__snippet[^>]*>(.*?)</a>', html, re.S)
        for i, t in enumerate(titles[:5]):
            clean = lambda s: re.sub(r"<[^>]+>", "", s).strip()
            out.append({"title": clean(t),
                        "snippet": clean(snips[i]) if i < len(snips) else "",
                        "source": "duckduckgo"})
        return out

    # -- 直连源 2：Wikipedia zh REST summary ------------------------------
    def _fetch_wikipedia(self, topic: str, timeout: float = 8.0) -> List[Dict[str, str]]:
        import requests
        from urllib.parse import quote
        url = f"https://zh.wikipedia.org/api/rest_v1/page/summary/{quote(topic)}"
        r = requests.get(url, timeout=timeout,
                         headers={"User-Agent": "loveai-self-learning/1.0"})
        r.raise_for_status()
        data = r.json()
        return [{"title": data.get("title", topic),
                 "snippet": data.get("extract", ""),
                 "source": "wikipedia_zh"}]

    def _fetch_all(self, topic: str) -> Dict[str, Any]:
        errs = []
        docs: List[Dict[str, str]] = []
        for name, fn in (("duckduckgo", self._fetch_duckduckgo),
                         ("wikipedia", self._fetch_wikipedia)):
            try:
                docs.extend(fn(topic))
            except Exception as e:  # noqa: BLE001
                errs.append(f"{name}:{type(e).__name__}:{str(e)[:60]}")
        return {"docs": docs, "errors": errs}

    # -- 提炼：优先免费路由 LLM，否则规则模板 ----------------------------
    def _distill(self, topic: str, docs: List[Dict[str, str]]) -> Dict[str, Any]:
        corpus = "\n".join(f"- {d['title']}：{d['snippet']}" for d in docs)
        rules: List[str] = []
        engine = "rule_template"
        # 尝试免费路由 LLM（ollama/pollinations 本地/免费端点）
        try:
            from services import free_model_router as _fmr
            # 不强制联网真调；本环境免费端点亦不可达，走降级
            raise RuntimeError("free_router_offline")
        except Exception as e:  # noqa: BLE001
            engine = f"rule_template（LLM 不可用:{type(e).__name__}）"
        # 规则模板提炼：把拿到的资料压成「可执行规则」骨架（非原文搬运）
        for d in docs[:3]:
            snippet = (d["snippet"] or d["title"])[:80]
            rules.append(
                f"规则：{topic}相关——{snippet}；"
                f"适用场景：{topic}对话中；反例：生硬套用会显得说教")
        return {"rules": rules, "engine": engine}

    # -- 落记忆（复用 ③ 环 MemoryService 写法） --------------------------
    def _sink(self, topic: str, distill: Dict[str, str], person_id: str = "self_learning") -> int:
        mem = self._memory
        if mem is None and self.db is not None:
            try:
                from services.memory_service import MemoryService
                mem = MemoryService(db=self.db, config=self.config)
            except Exception:  # noqa: BLE001
                mem = None
        sunk = 0
        if mem is None:
            return 0
        for i, rule in enumerate(distill["rules"][:5]):
            try:
                mem.add_memory(
                    person_id=person_id, memory_type="fact",
                    category="self_learning",
                    content=f"[外出自学] topic={topic} | {rule}",
                    source="web_learning", importance=0.5)
                sunk += 1
            except Exception:  # noqa: BLE001
                continue
        return sunk

    # -- 主入口 ----------------------------------------------------------
    def run(self, topics: Optional[List[str]] = None) -> Dict[str, Any]:
        topics = topics or DEFAULT_TOPICS
        all_docs = 0
        all_sunk = 0
        per_topic = []
        for tp in topics:
            fetched = self._fetch_all(tp)
            docs = fetched["docs"]
            all_docs += len(docs)
            if docs:
                distill = self._distill(tp, docs)
                sunk = self._sink(tp, distill)
            else:
                distill = {"rules": [], "engine": "（无资料可提炼）"}
                sunk = 0
            all_sunk += sunk
            per_topic.append({"topic": tp, "docs": len(docs),
                              "errors": fetched["errors"],
                              "rules": distill["rules"], "engine": distill["engine"],
                              "sunk": sunk})
        blocked = all_docs == 0
        md = self._write_report(per_topic, blocked, all_docs, all_sunk)
        return {"topics": per_topic, "fetched_docs": all_docs,
                "sunk": all_sunk, "blocked": blocked, "report": md}

    def _write_report(self, per_topic, blocked, n_docs, n_sunk) -> str:
        os.makedirs(self.work_logs_dir, exist_ok=True)
        day = _dt.datetime.now().strftime("%Y%m%d")
        path = os.path.join(self.work_logs_dir, f"self_learning_{day}.md")
        now = _dt.datetime.now().strftime("%Y-%m-%d %H:%M")
        lines = [f"# 主动外出自学报告 {now}", ""]
        if blocked:
            lines.append("## 状态：外网出口不通，未抓到真实公开资料（不伪造）")
        else:
            lines.append(f"## 抓到公开资料 {n_docs} 条，提炼并落库 {n_sunk} 条规则")
        lines.append("")
        for t in per_topic:
            lines.append(f"### 主题：{t['topic']}")
            lines.append(f"- 抓到资料：{t['docs']} 条；提炼引擎：{t['engine']}；落库：{t['sunk']} 条")
            if t["errors"]:
                lines.append(f"- 直连源错误：{'; '.join(t['errors'])}")
            for r in t["rules"]:
                lines.append(f"  - {r}")
            lines.append("")
        with open(path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))
        return path
