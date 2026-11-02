# -*- coding: utf-8 -*-
"""P1#14 回归：_run_analysis 里 NextStepPredictor 必须带 opponent_persona 构造，
predict() 必须按真实签名（observed_history + candidate_script）调用。

背景（审查报告 P1#14）：service_facade.py 原 1863 行 `NextStepPredictor()` 无参
（__init__ 必填 opponent_persona）必抛 TypeError，被 except 吞掉，predicted 恒空。
"""
from unittest.mock import MagicMock

import services.next_step_predictor as nsp_mod
from app.service_facade import ServiceFacade


class _BareFacade(ServiceFacade):
    """绕过 __init__ 的最小 facade：未显式设置的组件一律当 None（跳过）。"""

    def __getattr__(self, name):
        return None


class _FakeDB:
    def fetch_all(self, sql, params=None):
        return []

    def fetch_one(self, sql, params=None):
        return None

    def execute(self, sql, params=None):
        return None


def test_run_analysis_predicts_with_persona(monkeypatch):
    svc = _BareFacade.__new__(_BareFacade)
    svc.services = {"db": _FakeDB()}
    # 测试脚手架：跳过代聊卡片组装（其返回 shape 问题不在本批范围）
    monkeypatch.setattr(
        ServiceFacade, "_chat_assist_to_overlay",
        lambda self, chat_text, person_id: [], raising=False)
    monkeypatch.setattr(
        ServiceFacade, "_load_contact_profile",
        lambda self, pid: {"nickname": "小红"}, raising=False)

    calls = {}

    class FakePredictor:
        def __init__(self, opponent_persona=None, **kw):
            calls["persona"] = opponent_persona

        def predict(self, observed_history=None, candidate_script=None, **kw):
            calls["history"] = observed_history
            calls["script"] = candidate_script
            return {"success_rate": 0.625}

    monkeypatch.setattr(nsp_mod, "NextStepPredictor", FakePredictor)

    result = svc._run_analysis("刚下班好累", "person_1")

    assert calls.get("persona") == {"nickname": "小红"}, \
        f"NextStepPredictor 未拿到 opponent_persona（旧代码无参构造）：{calls}"
    assert calls.get("script", {}).get("message") == "刚下班好累", \
        f"candidate_script 未按本轮消息构造：{calls}"
    data = result.get("data") or {}
    assert data.get("predicted", {}).get("success_rate") == 0.625, \
        f"predicted 恒空（旧 TypeError 被静默吞）：{data.get('predicted')}"
