# -*- coding: utf-8 -*-
"""calibration_runner 单元测试（P1 无测试模块补测）。

只测纯函数，不启动 TwinSimPipeline 重流程：
  - multiclass_brier：多类 Brier 分数
  - filter_sent_records：过滤已决记录
  - ece_from_records：等宽 10 桶 ECE
  - ece_status：ECE 评级
  - murphy_decomposition：Murphy 分解
"""
from __future__ import annotations

import os
import sys

_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

import pytest  # noqa: E402

from services.calibration_runner import (  # noqa: E402
    ece_from_records,
    ece_status,
    filter_sent_records,
    multiclass_brier,
    murphy_decomposition,
)


class TestMulticlassBrier:
    def test_perfect_prediction(self):
        # 100% 预测正确 -> brier = 0
        probs = {"Y1": 1.0, "Y2": 0.0, "Y3": 0.0}
        assert multiclass_brier(probs, "Y1") == pytest.approx(0.0)

    def test_worst_prediction(self):
        # 预测 100% 是 A，实际是 B -> brier = 2.0（两类时 (1-0)^2 + (0-1)^2）
        probs = {"Y1": 1.0, "Y2": 0.0}
        assert multiclass_brier(probs, "Y2") == pytest.approx(2.0)

    def test_uniform_prediction(self):
        # 均匀分布在两类上 -> brier = 0.5
        probs = {"Y1": 0.5, "Y2": 0.5}
        assert multiclass_brier(probs, "Y1") == pytest.approx(0.5)

    def test_empty_probs(self):
        # 无有效概率时返回最坏值 1.0
        assert multiclass_brier({}, "Y1") == 1.0


class TestFilterSentRecords:
    def test_filters_out_unresolved(self):
        records = [
            {"actually_sent": True, "y_true": "Y1"},
            {"actually_sent": False, "y_true": "Y1"},
            {"actually_sent": True, "y_true": "Y2"},
            {"y_true": "Y3"},  # 缺省视为未发送
        ]
        out = filter_sent_records(records)
        assert len(out) == 2

    def test_empty_input(self):
        assert filter_sent_records([]) == []


class TestEce:
    def test_perfect_calibration(self):
        # 全是 1.0 置信且全对 -> ECE = 0
        records = [
            {"conf": 1.0, "hit": 1},
            {"conf": 1.0, "hit": 1},
        ]
        ece = ece_from_records(records, n_bins=10)
        assert ece == pytest.approx(0.0)

    def test_worst_calibration(self):
        # 全是 1.0 置信但全错 -> ECE = 1.0
        records = [
            {"conf": 1.0, "hit": 0},
            {"conf": 1.0, "hit": 0},
        ]
        ece = ece_from_records(records, n_bins=10)
        assert ece == pytest.approx(1.0)

    def test_ece_status_labels(self):
        assert isinstance(ece_status(0.05), str)
        assert isinstance(ece_status(0.5), str)
        assert isinstance(ece_status(0.9), str)


class TestMurphy:
    def test_perfect_case(self):
        records = [{"conf": 1.0, "hit": 1}] * 5
        out = murphy_decomposition(records, n_bins=10)
        assert isinstance(out, dict)

    def test_empty_input(self):
        out = murphy_decomposition([], n_bins=10)
        assert isinstance(out, dict)
