# -*- coding: utf-8 -*-
"""
LoveAI v2.0 - OCR 跨页融合自动路由单元测试

覆盖：
  1. detect_vlm_capability：三种检测路径（无 GPU / 显存不足 / 全部就绪）
  2. ocr_cross_page_factory：三种 mode 路由 + 接口一致性
  3. 两个融合器：merge_pages 行为（分页标记、空列表、单页）
"""
from __future__ import annotations

import subprocess
from unittest import mock

import pytest

from services import ocr_auto_router as router
from services.ocr_auto_router import (
    _RuleBasedMerger,
    _SRSWAMerger,
    detect_vlm_capability,
    ocr_cross_page_factory,
)


# ---------------------------------------------------------------------------
# 1. detect_vlm_capability
# ---------------------------------------------------------------------------

class TestDetectVLMCapability:
    """测试 VLM 能力检测。"""

    def test_no_nvidia_smi_returns_rule_based(self):
        """无 nvidia-smi → rule_based。"""
        with mock.patch.object(router.shutil, "which", return_value=None):
            assert detect_vlm_capability() == "rule_based"

    def test_low_vram_returns_rule_based(self):
        """nvidia-smi 存在但显存不足 3500MB → rule_based。"""
        fake_result = mock.Mock()
        fake_result.stdout = "2048\n"  # 2GB
        with mock.patch.object(router.shutil, "which", return_value="/nvidia-smi"), \
             mock.patch.object(router.subprocess, "run", return_value=fake_result):
            assert detect_vlm_capability() == "rule_based"

    def test_nvidia_smi_timeout_returns_rule_based(self):
        """nvidia-smi 查询超时/异常 → 优雅降级 rule_based。"""
        with mock.patch.object(router.shutil, "which", return_value="/nvidia-smi"), \
             mock.patch.object(router.subprocess, "run",
                               side_effect=subprocess.TimeoutExpired("nvidia-smi", 5)):
            assert detect_vlm_capability() == "rule_based"

    def test_no_local_model_returns_rule_based(self):
        """显存够但本地没有模型权重 → rule_based。"""
        fake_result = mock.Mock()
        fake_result.stdout = "8192\n"  # 8GB
        with mock.patch.object(router.shutil, "which", return_value="/nvidia-smi"), \
             mock.patch.object(router.subprocess, "run", return_value=fake_result), \
             mock.patch.object(router, "_has_local_model", return_value=False):
            assert detect_vlm_capability() == "rule_based"

    def test_all_ready_returns_sr_swa(self):
        """GPU + 显存 + 本地模型全部就绪 → sr_swa。"""
        fake_result = mock.Mock()
        fake_result.stdout = "8192\n"
        with mock.patch.object(router.shutil, "which", return_value="/nvidia-smi"), \
             mock.patch.object(router.subprocess, "run", return_value=fake_result), \
             mock.patch.object(router, "_has_local_model", return_value=True):
            assert detect_vlm_capability() == "sr_swa"


# ---------------------------------------------------------------------------
# 2. ocr_cross_page_factory
# ---------------------------------------------------------------------------

class TestOCRCrossPageFactory:
    """测试工厂路由。"""

    def test_mode_rule_based_returns_rule_merger(self):
        """mode='rule_based' → _RuleBasedMerger。"""
        merger = ocr_cross_page_factory("rule_based")
        assert isinstance(merger, _RuleBasedMerger)

    def test_mode_sr_swa_returns_sr_swa_merger(self):
        """mode='sr_swa' → _SRSWAMerger。"""
        merger = ocr_cross_page_factory("sr_swa")
        assert isinstance(merger, _SRSWAMerger)

    def test_mode_auto_routes_by_detection(self):
        """mode='auto' → 根据检测结果返回对应融合器。"""
        with mock.patch.object(router, "detect_vlm_capability",
                               return_value="rule_based"):
            merger = ocr_cross_page_factory("auto")
            assert isinstance(merger, _RuleBasedMerger)

        with mock.patch.object(router, "detect_vlm_capability",
                               return_value="sr_swa"):
            merger = ocr_cross_page_factory("auto")
            assert isinstance(merger, _SRSWAMerger)

    def test_detection_exception_falls_back_to_rule(self):
        """自动检测抛异常 → 降级 rule_based。"""
        with mock.patch.object(router, "detect_vlm_capability",
                               side_effect=RuntimeError("boom")):
            merger = ocr_cross_page_factory("auto")
            assert isinstance(merger, _RuleBasedMerger)

    def test_sr_swa_init_failure_falls_back_to_rule(self):
        """显式指定 sr_swa 但初始化失败 → 降级 rule_based。"""
        with mock.patch("services.ocr_cross_page_sr_swa.OCRCrossPageSRSWA",
                        side_effect=ImportError("no numpy")):
            merger = ocr_cross_page_factory("sr_swa")
            assert isinstance(merger, _RuleBasedMerger)

    def test_both_mergers_have_merge_pages_method(self):
        """两个融合器都暴露 merge_pages 方法（接口一致）。"""
        rule_m = ocr_cross_page_factory("rule_based")
        sr_m = ocr_cross_page_factory("sr_swa")
        assert callable(getattr(rule_m, "merge_pages", None))
        assert callable(getattr(sr_m, "merge_pages", None))


# ---------------------------------------------------------------------------
# 3. 两个融合器的行为
# ---------------------------------------------------------------------------

class TestRuleBasedMerger:
    """规则后处理融合器行为。"""

    def test_two_pages_contains_page_separator(self):
        """两页融合结果：分页边界处包含 --- 分隔符。

        用例设计：页1以句号结尾（完整句），页2以日期词"明天"开头 → 判分页。
        """
        merger = _RuleBasedMerger()
        out = merger.merge_pages(["今天吃饭了吗。", "明天我们去公园吧"])
        assert "---" in out
        assert "今天吃饭了吗" in out
        assert "明天我们去公园吧" in out

    def test_two_continuous_pages_concatenated(self):
        """连续对话场景（页1半截话+页2语气词开头）→ 直接拼接，无分页符。"""
        merger = _RuleBasedMerger()
        out = merger.merge_pages(["我先睡", "嗯嗯好的"])
        assert "---" not in out
        assert "我先睡" in out
        assert "嗯嗯好的" in out

    def test_empty_list_returns_empty(self):
        """空列表 → 空串。"""
        assert _RuleBasedMerger().merge_pages([]) == ""

    def test_single_page_returns_itself(self):
        """单页 → 原样返回。"""
        assert _RuleBasedMerger().merge_pages(["只有一页"]) == "只有一页"

    def test_none_entries_ignored(self):
        """None 条目被过滤。"""
        out = _RuleBasedMerger().merge_pages(["页一", None, ""])
        assert "页一" in out


class TestSRSWAMerger:
    """SR-SWA 融合器行为。"""

    def test_two_pages_contains_page_break_marker(self):
        """两页融合结果包含 === PAGE BREAK ===。"""
        merger = _SRSWAMerger()
        out = merger.merge_pages(["页一 你好", "页二 在的"])
        assert "PAGE BREAK" in out
        assert "页一" in out
        assert "页二" in out

    def test_empty_list_returns_empty(self):
        assert _SRSWAMerger().merge_pages([]) == ""

    def test_single_page_returns_itself(self):
        out = _SRSWAMerger().merge_pages(["单页内容"])
        assert out == "单页内容"

    def test_lazy_init(self):
        """_SRSWAMerger 惰性初始化：构造时不传实例也能 merge。"""
        merger = _SRSWAMerger()
        assert merger._sr_swa is None
        out = merger.merge_pages(["A", "B"])
        assert "A" in out and "B" in out
        assert merger._sr_swa is not None
