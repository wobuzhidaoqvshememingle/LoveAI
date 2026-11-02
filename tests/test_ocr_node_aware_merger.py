# -*- coding: utf-8 -*-
"""节点感知跨页融合器单元测试。"""
from typing import List

import pytest

from services.ocr_node_aware_merger import (
    NODE_BREAK,
    NodeAwareCrossPageMerger,
)


# ---------------------------------------------------------------------------
# 测试文本构造（基于 detect_page_break 的打分规则反推）
# ---------------------------------------------------------------------------

#: 连续对话：page A 结尾半截话 → page B 语气词/续写开头 → 不切节点。
PAGE_INCOMPLETE_END: str = "今天聊得挺开心\n我先睡"
PAGE_CONTINUATION: str = "了啊，你也早点休息"
PAGE_FILLER_CONTINUE: str = "嗯，好的，明天再说"

#: 时间跳变：curr 开头带日期词 + HH:MM → 切节点。
PAGE_TIME_JUMP_WEEKDAY: str = "周一 09:00 项目会议"
PAGE_TIME_JUMP_TOMORROW: str = "明天 08:30 出发去机场"

#: 节点内承接：时间戳页之后，普通陈述句接着写 → 不切节点。
PAGE_FOLLOWUP_LINE: str = "会议讨论了下周的排期。\n大家都没意见。"


def _build_3_continuous_pages() -> List[str]:
    """3 页连续对话（无时间跳变）→ 应归 1 个节点。"""
    return [PAGE_INCOMPLETE_END, PAGE_CONTINUATION, PAGE_FILLER_CONTINUE]


def _build_3_pages_one_jump() -> List[str]:
    """3 页，第 2→3 之间时间跳变（晚上闲聊 → 周一早会）→ 应归 2 个节点。"""
    return [PAGE_INCOMPLETE_END, PAGE_CONTINUATION, PAGE_TIME_JUMP_WEEKDAY]


def _build_5_pages_two_jumps() -> List[str]:
    """5 页，2 个时间跳变 → 应归 3 个节点。

    节点1: [p1, p2]  晚上闲聊续写
    节点2: [p3, p4]  周一早会 + 会议纪要承接
    节点3: [p5]      明天出差
    """
    return [
        PAGE_INCOMPLETE_END,
        PAGE_CONTINUATION,
        PAGE_TIME_JUMP_WEEKDAY,
        PAGE_FOLLOWUP_LINE,
        PAGE_TIME_JUMP_TOMORROW,
    ]


# ---------------------------------------------------------------------------
# split_into_nodes
# ---------------------------------------------------------------------------

class TestSplitIntoNodes:
    """测试按事情节点切分。"""

    def test_three_continuous_pages_one_node(self):
        """场景1：3 页连续对话（无时间跳变）→ 1 个节点。"""
        merger = NodeAwareCrossPageMerger(sr_swa_enabled=False)
        nodes = merger.split_into_nodes(_build_3_continuous_pages())
        assert len(nodes) == 1
        assert len(nodes[0]) == 3

    def test_three_pages_one_time_jump_two_nodes(self):
        """场景2：3 页中间有时间跳变（晚上→周一早会）→ 2 个节点。"""
        merger = NodeAwareCrossPageMerger(sr_swa_enabled=False)
        nodes = merger.split_into_nodes(_build_3_pages_one_jump())
        assert len(nodes) == 2
        assert len(nodes[0]) == 2   # [p1, p2] 连续
        assert len(nodes[1]) == 1   # [p3] 时间跳变新开

    def test_five_pages_two_jumps_three_nodes(self):
        """场景3：5 页有 2 个时间跳变 → 3 个节点。"""
        merger = NodeAwareCrossPageMerger(sr_swa_enabled=False)
        nodes = merger.split_into_nodes(_build_5_pages_two_jumps())
        assert len(nodes) == 3
        assert [len(n) for n in nodes] == [2, 2, 1]

    def test_empty_list_returns_empty(self):
        """场景4：空列表 → 空。"""
        merger = NodeAwareCrossPageMerger(sr_swa_enabled=False)
        assert merger.split_into_nodes([]) == []

    def test_single_page_one_node(self):
        """场景5：单页 → 1 个节点。"""
        merger = NodeAwareCrossPageMerger(sr_swa_enabled=False)
        nodes = merger.split_into_nodes(["只有一页内容。"])
        assert len(nodes) == 1
        assert nodes[0] == ["只有一页内容。"]

    def test_blank_pages_filtered(self):
        """None / 空白页被过滤，不产生空节点。"""
        merger = NodeAwareCrossPageMerger(sr_swa_enabled=False)
        pages = ["", None, "   ", PAGE_INCOMPLETE_END, "", PAGE_CONTINUATION]
        nodes = merger.split_into_nodes(pages)
        # 只剩两页连续内容 → 1 个节点
        assert len(nodes) == 1
        assert len(nodes[0]) == 2

    def test_all_blank_returns_empty(self):
        """全部空白/None → 空。"""
        merger = NodeAwareCrossPageMerger(sr_swa_enabled=False)
        assert merger.split_into_nodes(["", None, "  \n  "]) == []


# ---------------------------------------------------------------------------
# merge_pages（节点感知融合）
# ---------------------------------------------------------------------------

class TestMergePagesNodeAware:
    """测试节点感知融合主入口。"""

    # ---- 节点内融合 ----
    def test_two_continuous_pages_rule_mode_contains_both(self):
        """节点内 2 页连续对话（规则模式）→ 两页内容都在输出里。"""
        merger = NodeAwareCrossPageMerger(sr_swa_enabled=False)
        result = merger.merge_pages([PAGE_INCOMPLETE_END, PAGE_CONTINUATION])
        assert "我先睡" in result
        assert "你也早点休息" in result
        # 单节点 → 不应出现 NODE_BREAK
        assert NODE_BREAK not in result

    def test_two_continuous_pages_sr_swa_mode_contains_both(self):
        """节点内 2 页连续对话（SR-SWA 模式）→ 两页内容都在输出里。"""
        merger = NodeAwareCrossPageMerger(sr_swa_enabled=True)
        result = merger.merge_pages([PAGE_INCOMPLETE_END, PAGE_CONTINUATION])
        assert "我先睡" in result
        assert "你也早点休息" in result
        # 单节点 → 不应出现 NODE_BREAK
        assert NODE_BREAK not in result

    # ---- 节点间强分隔符 ----
    def test_node_break_separator_present(self):
        """节点间必须插强分隔符 === NODE BREAK ===。"""
        merger = NodeAwareCrossPageMerger(sr_swa_enabled=False)
        result = merger.merge_pages(_build_3_pages_one_jump())
        assert "=== NODE BREAK ===" in result
        assert result.count("=== NODE BREAK ===") == 1

    def test_three_pages_two_nodes_one_break(self):
        """3 页 2 节点 → 输出含 1 个 NODE BREAK。"""
        merger = NodeAwareCrossPageMerger(sr_swa_enabled=False)
        result = merger.merge_pages(_build_3_pages_one_jump())
        assert result.count("=== NODE BREAK ===") == 1
        # NODE_BREAK 把输出切成 2 段
        parts = result.split(NODE_BREAK)
        assert len(parts) == 2
        # 第一段含连续对话两页
        assert "我先睡" in parts[0]
        assert "你也早点休息" in parts[0]
        # 第二段含时间跳变那页
        assert "周一 09:00" in parts[1]

    def test_five_pages_three_nodes_two_breaks(self):
        """5 页 3 节点 → 输出含 2 个 NODE BREAK。"""
        merger = NodeAwareCrossPageMerger(sr_swa_enabled=False)
        result = merger.merge_pages(_build_5_pages_two_jumps())
        assert result.count("=== NODE BREAK ===") == 2
        parts = result.split(NODE_BREAK)
        assert len(parts) == 3

    # ---- 空 / 单页边界 ----
    def test_empty_list_returns_empty_string(self):
        merger = NodeAwareCrossPageMerger(sr_swa_enabled=False)
        assert merger.merge_pages([]) == ""

    def test_single_page_no_break(self):
        merger = NodeAwareCrossPageMerger(sr_swa_enabled=False)
        result = merger.merge_pages(["只有一页内容。"])
        assert result == "只有一页内容。"
        assert NODE_BREAK not in result

    # ---- SR-SWA 与规则模式接口一致性 ----
    def test_both_modes_return_str(self):
        """两种模式都返回 str。"""
        pages = _build_3_pages_one_jump()
        m_rule = NodeAwareCrossPageMerger(sr_swa_enabled=False)
        m_swa = NodeAwareCrossPageMerger(sr_swa_enabled=True)
        r_rule = m_rule.merge_pages(pages)
        r_swa = m_swa.merge_pages(pages)
        assert isinstance(r_rule, str)
        assert isinstance(r_swa, str)

    def test_both_modes_same_node_structure(self):
        """两种模式切出的节点结构一致（融合器内部差异不影响切分）。"""
        pages = _build_5_pages_two_jumps()
        m_rule = NodeAwareCrossPageMerger(sr_swa_enabled=False)
        m_swa = NodeAwareCrossPageMerger(sr_swa_enabled=True)
        n_rule = m_rule.split_into_nodes(pages)
        n_swa = m_swa.split_into_nodes(pages)
        assert [len(n) for n in n_rule] == [2, 2, 1]
        assert [len(n) for n in n_swa] == [2, 2, 1]

    def test_both_modes_insert_same_node_break_count(self):
        """两种模式在节点间都插同样数量的 NODE_BREAK。"""
        pages = _build_5_pages_two_jumps()
        m_rule = NodeAwareCrossPageMerger(sr_swa_enabled=False)
        m_swa = NodeAwareCrossPageMerger(sr_swa_enabled=True)
        r_rule = m_rule.merge_pages(pages)
        r_swa = m_swa.merge_pages(pages)
        assert r_rule.count("=== NODE BREAK ===") == 2
        assert r_swa.count("=== NODE BREAK ===") == 2

    def test_sr_swa_mode_internal_page_break_present(self):
        """SR-SWA 模式下，节点内多页之间应保留 PAGE BREAK（来自 SR-SWA 融合器）。"""
        merger = NodeAwareCrossPageMerger(sr_swa_enabled=True)
        # 节点1 有 2 页连续对话
        result = merger.merge_pages([PAGE_INCOMPLETE_END, PAGE_CONTINUATION])
        assert "=== PAGE BREAK ===" in result
