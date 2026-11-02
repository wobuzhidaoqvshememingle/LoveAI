# -*- coding: utf-8 -*-
"""预步骤自动召回器 —— 记忆系统「读出侧」补丁。

背景：审计发现记忆系统「写入侧完整、读出侧断了」—— 记忆落盘了，但每次任务
执行前没有按当前任务自动捞出相关记忆注入 prompt。本模块纯标准库实现、import
时无副作用（不联网、不建 QApplication、不写盘）。

用法::

    recaller = MemoryRecaller()
    result = recaller.recall("帮我挑今晚约会餐厅", memory_store, k=5)
    prompt_block = recaller.render_prompt_block(result)

memory_store 形态容错：
  - 可直接按五类桶组织：``{"user_profile": [...], "episodic": [...], ...}``；
  - 也可给扁平列表：``{"entries": [...]}``，条目自身带 ``bucket``/``category`` 字段。
  - 每条目为 str，或 dict：``{"text"/"content"/"summary": ..., "tags": [...],
    "keywords": [...], "bucket"?}``。
"""
from __future__ import annotations

import re
from typing import Any

# 五类记忆分桶，顺序固定（render 时按此顺序渲染，保证 KV-cache 友好）。
BUCKETS = ("user_profile", "episodic", "semantic", "procedural", "task_state")

_CJK_RE = re.compile(r"[\u4e00-\u9fff]")
_WORD_RE = re.compile(r"[a-z0-9]+")

# P1#3：停用字/虚词单字不算命中（"我/今/上…" 共享一个字不构成相关证据）。
# 内容单字（如"狗"）与 bigram 不受影响——这样"怕狗"对"遇到狗"仍能召回，
# 而噪声记忆只因为共享一个"我"字被过滤掉。
_STOP_CHARS = set(
    "的了我你他她是在不有和就也都要会着没把被让从到上下中个这那"
    "什么怎呢吗啊吧很还能可以之与及等为以于之时里过吗给对"
)


def _tokenize(text: str) -> list:
    """轻量分词：英文按词、中文按单字+相邻字二元组；停用单字剔除。"""
    if not text:
        return []
    text = str(text).lower()
    tokens = _WORD_RE.findall(text)
    cjk = [ch for ch in _CJK_RE.findall(text) if ch not in _STOP_CHARS]
    tokens.extend(cjk)
    tokens.extend(cjk[i] + cjk[i + 1] for i in range(len(cjk) - 1))
    return tokens


class MemoryRecaller:
    """按任务做关键词/标签打分的预步骤召回器。"""

    # P1#3：阈值=1 配合停用字过滤——"至少一个内容字或 bigram 命中"才算相关；
    # 只共享停用字（我/今/上…）的噪声记忆分数 0，直接丢弃不注入 prompt。
    MIN_SCORE = 1

    # 渲染块的固定抬头：每次调用逐字节一致，让大模型 KV-cache 可复用；
    # 可变内容（命中片段）一律追加在各固定小节标题之后。
    _FIXED_HEADER = (
        "# 记忆召回\n"
        "以下为与当前任务相关的历史记忆，按固定类别顺序排列："
    )
    _SECTION_TITLES = {
        "user_profile": "## 用户画像（偏好/禁忌）",
        "episodic": "## 情景事件",
        "semantic": "## 抽象知识",
        "procedural": "## 流程技能",
        "task_state": "## 长任务状态",
    }

    # ------------------------------------------------------------------ API
    def recall(self, task: str, memory_store: dict, k: int = 5) -> dict:
        """召回与 task 相关的记忆片段，按五类桶返回。

        :param task: 当前任务描述。
        :param memory_store: 见模块 docstring，可按桶组织或扁平列表。
        :param k: 每个桶最多返回几条相关片段。
        :return: ``{bucket: [{"text": str, "score": int}, ...]}``，五个桶键恒定。
        """
        buckets: dict = {b: [] for b in BUCKETS}
        if not task or not isinstance(memory_store, dict):
            return buckets
        q_tokens = set(_tokenize(task))
        if not q_tokens:
            return buckets

        for entry in self._collect_entries(memory_store):
            bucket = entry.get("_bucket") or "semantic"
            if bucket not in buckets:
                bucket = "semantic"
            text = (
                entry.get("text")
                or entry.get("content")
                or entry.get("summary")
                or ""
            )
            score = self._score(q_tokens, text, entry.get("tags") or [], entry.get("keywords") or [])
            if score < self.MIN_SCORE:
                continue  # 证据相关性自检：不相关条目直接丢弃，不注入 prompt
            buckets[bucket].append({"text": text, "score": score})

        limit = max(1, int(k))
        for bucket in buckets:
            buckets[bucket].sort(key=lambda item: (-item["score"], item["text"]))
            buckets[bucket] = buckets[bucket][:limit]
        return buckets

    def render_prompt_block(self, result: dict) -> str:
        """把 recall 结果渲染成可直接注入 prompt 的前缀块。

        抬头与小节标题逐字节固定，仅命中片段内容变化，位置/顺序恒定，
        对 KV-cache 友好。
        """
        lines = [self._FIXED_HEADER]
        for bucket in BUCKETS:
            lines.append(self._SECTION_TITLES[bucket])
            items = result.get(bucket) or []
            if not items:
                lines.append("- （无相关记忆）")
                continue
            for item in items:
                text = item.get("text") if isinstance(item, dict) else str(item)
                lines.append(f"- {text}")
        return "\n".join(lines) + "\n"

    # ------------------------------------------------------------- internal
    def _collect_entries(self, memory_store: dict) -> list:
        out = []
        # 1) 按桶组织的存储
        for bucket in BUCKETS:
            for item in memory_store.get(bucket, []) or []:
                out.append(self._normalize(item, bucket))
        # 2) 扁平列表兜底
        for flat_key in ("entries", "items", "memories", "all"):
            for item in memory_store.get(flat_key, []) or []:
                out.append(self._normalize(item, None))
        return out

    def _normalize(self, item: Any, bucket):
        if isinstance(item, str):
            return {"text": item, "_bucket": bucket or "semantic", "tags": [], "keywords": []}
        if isinstance(item, dict):
            norm = dict(item)
            norm.setdefault("_bucket", bucket or item.get("bucket") or item.get("category") or "semantic")
            norm.setdefault("tags", [])
            norm.setdefault("keywords", [])
            return norm
        return {"text": str(item), "_bucket": bucket or "semantic", "tags": [], "keywords": []}

    @staticmethod
    def _score(q_tokens: set, text: str, tags, keywords) -> int:
        score = len(q_tokens & set(_tokenize(text)))
        for tag in tags:
            score += 3 * len(q_tokens & set(_tokenize(str(tag))))
        for kw in keywords:
            score += 3 * len(q_tokens & set(_tokenize(str(kw))))
        return score
