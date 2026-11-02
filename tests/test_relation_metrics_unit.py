# -*- coding: utf-8 -*-
"""relation_metrics 单元测试（P1 无测试模块补测）。

覆盖纯函数核心接口：
  - message_sentiment：分句 PS 求和、极性判定
  - appellation_score：6 级亲密称谓分值
  - pos_neg_ratio：Gottman 5:1 正负比
  - horsemen：末日四骑士粗筛
  - analyze_sequence：序列级聚合
"""
from __future__ import annotations

import os
import sys

_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

import pytest  # noqa: E402

from services.relation_metrics import (  # noqa: E402
    analyze_sequence,
    appellation_score,
    horsemen,
    message_sentiment,
    pos_neg_ratio,
)


class TestMessageSentiment:
    def test_positive_sentence(self):
        r = message_sentiment("你今天真好看")
        assert r["polarity"] == "positive"
        assert r["ps"] > 0

    def test_negative_sentence(self):
        r = message_sentiment("烦死了，别烦我")
        assert r["polarity"] == "negative"
        assert r["ps"] < 0

    def test_neutral_short_reply(self):
        r = message_sentiment("嗯")
        # 单字短回复，无情感词
        assert r["polarity"] == "neutral"
        assert r["ps"] == 0.0

    def test_empty_string(self):
        r = message_sentiment("")
        assert r["ps"] == 0.0
        assert r["polarity"] == "neutral"
        assert r["clauses"] == []

    def test_deterministic(self):
        a = message_sentiment("亲爱的你真好，谢谢你")
        b = message_sentiment("亲爱的你真好，谢谢你")
        assert a["ps"] == b["ps"]
        assert a["clauses"] == b["clauses"]


class TestAppellationScore:
    def test_family_term(self):
        # 亲属类 3.0
        assert appellation_score("老公") == 3.0

    def test_darling_term(self):
        # 亲昵类 2.5
        assert appellation_score("亲爱的") == 2.5

    def test_stranger_term(self):
        # 泛亲密称谓 0.5
        assert appellation_score("美女") == 0.5

    def test_empty(self):
        assert appellation_score("") == 0.0

    def test_non_appellation(self):
        assert appellation_score("吃饭") == 0.0


class TestPosNegRatio:
    def test_stable_couple_ratio(self):
        # 5:1 稳定伴侣
        scores = [1.0] * 5 + [-0.2]
        r = pos_neg_ratio(scores)
        assert r["positive"] == 5
        assert r["negative"] == 1
        assert r["ratio"] == 5.0

    def test_all_positive(self):
        r = pos_neg_ratio([1.0, 2.0, 0.5])
        assert r["ratio"] == float("inf") or r["negative"] == 0

    def test_empty(self):
        r = pos_neg_ratio([])
        assert r["positive"] == 0
        assert r["negative"] == 0

    def test_crisis_ratio(self):
        # 1:1 高危
        scores = [1.0, -1.0]
        r = pos_neg_ratio(scores)
        assert r["ratio"] == 1.0


class TestHorsemen:
    def test_contempt_detected(self):
        r = horsemen("呵呵，你也配说这个")
        assert r["contempt"] >= 1
        assert r["contempt_flag"] is True

    def test_stonewalling_detected(self):
        r = horsemen("随便你吧，我懒得说")
        assert r["stonewalling"] >= 1

    def test_empty_text(self):
        r = horsemen("")
        assert sum(r.get(k, 0) for k in ("criticism", "defensiveness", "contempt", "stonewalling")) == 0

    def test_structure_keys(self):
        r = horsemen("随便你吧")
        for k in ("criticism", "defensiveness", "contempt", "stonewalling"):
            assert k in r


class TestAnalyzeSequence:
    def test_empty_sequence(self):
        r = analyze_sequence([])
        assert r["ratio"]["positive"] == 0
        assert r["ratio"]["negative"] == 0

    def test_basic_sequence(self):
        msgs = [
            {"content": "亲爱的，今天真开心", "direction": "received"},
            {"content": "嗯", "direction": "received"},
        ]
        r = analyze_sequence(msgs)
        assert "ratio" in r
        assert "detail" in r
        assert len(r["detail"]) == 2
        assert r["detail"][0]["ps"] > 0

    def test_deterministic(self):
        msgs = [{"content": "你真好", "direction": "received"}] * 3
        a = analyze_sequence(msgs)
        b = analyze_sequence(msgs)
        assert a == b
