# -*- coding: utf-8 -*-
"""节点感知跨页融合：不按页数切，按"事情节点"切。

对标百度 Unlimited OCR 2 的"无限上下文"思路：
  - 不做"每 N 页切一刀"的硬分片；
  - 用 :func:`services.ocr_cross_page.detect_page_break` 检测对话的"断点"
    （时间戳跳变、日期词切换、半截话续写、语气词承接等）；
  - 检测到断点 → SR-SWA 滑动窗口重置，开新的参考集；
  - 没检测到断点 → 即使几十页也在同一个节点里融合，上下文不丢。

节点内：
  - SR-SWA 模式 → :meth:`OCRCrossPageSRSWA.merge_pages_with_attention`，
    页间插 ``\\n\\n=== PAGE BREAK ===\\n\\n``；
  - 规则模式 → :func:`services.ocr_cross_page.merge_pages`，
    连续页直接拼接，分页处插 ``\\n\\n---\\n\\n``。

节点间：统一插强分隔符 ``\\n\\n=== NODE BREAK ===\\n\\n``，
让下游 decoder / 复盘逻辑知道这里上下文必须重置。
"""
from __future__ import annotations

import logging
from typing import Callable, List, Optional

from services.ocr_cross_page import detect_page_break

logger = logging.getLogger(__name__)

#: 节点之间的强分隔符（上下文必须重置）。
NODE_BREAK: str = "\n\n=== NODE BREAK ===\n\n"


class NodeAwareCrossPageMerger:
    """节点感知跨页融合器。

    把多页 OCR 文本按"事情节点"分组：
      - 节点内：全程跨页融合，上下文不丢；
      - 节点间：参考集重置，新节点重新开始。

    Parameters
    ----------
    sr_swa_enabled:
        True=用 SR-SWA 注意力融合；False=用规则后处理融合。
    """

    def __init__(self, sr_swa_enabled: bool = True) -> None:
        self.sr_swa_enabled: bool = bool(sr_swa_enabled)
        self._merge_fn: Callable[[List[str]], str]
        if self.sr_swa_enabled:
            from services.ocr_cross_page_sr_swa import OCRCrossPageSRSWA
            self._merge_fn = OCRCrossPageSRSWA().merge_pages_with_attention
            logger.info(
                "NodeAwareCrossPageMerger 初始化: 模式=SR-SWA 注意力融合"
            )
        else:
            from services.ocr_cross_page import merge_pages
            self._merge_fn = merge_pages
            logger.info(
                "NodeAwareCrossPageMerger 初始化: 模式=规则后处理融合"
            )

    # ------------------------------------------------------------------
    # 节点切分
    # ------------------------------------------------------------------
    @staticmethod
    def _clean_pages(pages: List[str]) -> List[str]:
        """过滤 None / 空白页，与 :func:`merge_pages` 口径一致。"""
        cleaned: List[str] = []
        for p in pages:
            if p is None:
                continue
            s = str(p).strip()
            if s:
                cleaned.append(s)
        return cleaned

    def split_into_nodes(self, pages: List[str]) -> List[List[str]]:
        """把多页文本按"事情节点"分组。

        步骤：
          1. 过滤空页；
          2. 逐页扫描，对相邻两页调 :func:`detect_page_break`；
          3. 返回 True（分页边界）→ 开新节点；
          4. 返回 False → 继续当前节点。

        Parameters
        ----------
        pages:
            ``[page1, page2, ...]``，允许 None / 空白串。

        Returns
        -------
        list of list of str
            ``[[p1, p2], [p3, p4, p5], [p6], ...]``；空输入返回 ``[]``。
        """
        if not pages:
            return []

        cleaned = self._clean_pages(pages)
        if not cleaned:
            return []

        nodes: List[List[str]] = [[cleaned[0]]]
        for i in range(1, len(cleaned)):
            if detect_page_break(cleaned[i - 1], cleaned[i]):
                nodes.append([cleaned[i]])
                logger.debug(
                    "split_into_nodes: 第 %d 页判为节点边界，开新节点 "
                    "(当前节点数=%d)", i, len(nodes)
                )
            else:
                nodes[-1].append(cleaned[i])

        logger.info(
            "split_into_nodes: 输入 %d 页（清洗后 %d 页）→ %d 个节点；"
            "节点大小=%s",
            len(pages), len(cleaned), len(nodes),
            [len(n) for n in nodes],
        )
        return nodes

    # ------------------------------------------------------------------
    # 节点内融合 + 节点间拼接
    # ------------------------------------------------------------------
    def merge_pages(self, pages: List[str]) -> str:
        """节点感知跨页融合。

        步骤：
          1. :meth:`split_into_nodes` 把 pages 分成若干节点；
          2. 对每个节点内部调 SR-SWA（或规则后处理）融合；
          3. 节点之间用强分隔符 :data:`NODE_BREAK` 隔开。

        Parameters
        ----------
        pages:
            ``[page1, page2, ...]``。

        Returns
        -------
        str
            融合后的文本；空输入返回空串。
        """
        nodes = self.split_into_nodes(pages)
        if not nodes:
            return ""

        logger.info("merge_pages: 检测到 %d 个节点，开始逐节点融合", len(nodes))

        merged_parts: List[str] = []
        for idx, node_pages in enumerate(nodes):
            node_text = self._merge_fn(node_pages)
            merged_parts.append(node_text)
            logger.debug(
                "merge_pages: 节点 %d/%d 大小=%d 融合后字符数=%d",
                idx + 1, len(nodes), len(node_pages), len(node_text),
            )

        return NODE_BREAK.join(merged_parts)


__all__ = ["NodeAwareCrossPageMerger", "NODE_BREAK"]
