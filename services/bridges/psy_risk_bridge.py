# -*- coding: utf-8 -*-
"""R3.3-77 桥：U_psy（心理/欺骗检出）↔ 桥网（杀猪盘风险 → 桌宠警示/提示）。

补齐桥接层缺口之二：心理侧（deception_detector / U_psy）检出的杀猪盘/高风险
此前不回流桥网——桌宠/任务层无法对"快速情感推进 + 经济索取"这类高危信号
给出统一警示。本桥把它接上：

  - 订阅 [PSY_DECEPTION_RISK]（载荷由心理侧 analyze 后 publish）；
  - translate_in 清洗出 {person_id, risk_level, scam_mode, score, advice}；
  - constrain 把 score 钳到 0~100、risk_level 归一到 low/medium/high；
  - handle：仅当 risk_level 为 high/medium 才投桌宠警示（concern/alert 情绪），
    low 级静默（去噪，不打扰日常）；可观测软写走仲裁（最低优先级）。

设计口径与 loyalty_pet_bridge / gateway_route_bridge 对齐：
  - 事件类型常量登记在 events.py；
  - headless 下用 InMemoryPetSink；
  - 单桥异常被基类隔离。

挂载：并入 services/bridges/__init__.py 的 build_bridge_network（R3.3-77 完成态）。
"""
from __future__ import annotations

import logging

from services.bridges.base import Bridge
from services.bridges.arbiter import PRI_EXPRESSION

logger = logging.getLogger(__name__)

from services.bridges.events import PSY_DECEPTION_RISK  # noqa: F401

_RISK_ORDER = {"low": 0, "medium": 1, "high": 2}


class PsyRiskBridge(Bridge):
    """U_psy 杀猪盘/欺骗风险 → 桥网桌宠警示（cosmetic 层，仲裁最低优先级）。"""

    name = "psy_risk"

    def __init__(self, bus, pet_sink, metrics=None, arbiter=None) -> None:
        super().__init__(bus, metrics, arbiter)
        self.sink = pet_sink  # callable(event_dict)
        self.last_risk: str = "low"
        self.last_mode: str | None = None

    def subscribe_events(self) -> list[str]:
        return [PSY_DECEPTION_RISK]

    def translate_in(self, data: dict):
        pid = data.get("person_id")
        if not pid:
            return None  # 去噪：没有对象身份不联动
        level = str(data.get("risk_level") or "low").strip().lower()
        if level not in _RISK_ORDER:
            level = "low"
        return {
            "person_id": pid,
            "risk_level": level,
            "scam_mode": data.get("scam_mode") or "",
            "score": data.get("score"),
            "advice": data.get("advice") or "",
            "evidence": data.get("evidence") or [],
        }

    def constrain(self, translated: dict) -> dict:
        score = translated.get("score")
        if isinstance(score, (int, float)):
            translated["score"] = max(0.0, min(100.0, float(score)))
        return translated

    def handle(self, t: dict, raw: dict) -> bool:
        level = t["risk_level"]
        self.last_risk = level
        self.last_mode = t["scam_mode"] or None

        # 低风险静默：只登记可观测软写，不打扰日常
        self.claim("psy", "last_risk", level, PRI_EXPRESSION,
                   meta={"scam_mode": t["scam_mode"], "score": t.get("score")})

        if _RISK_ORDER[level] < _RISK_ORDER["medium"]:
            if self.metrics:
                self.metrics.record_event_out(self.name)
            return True

        emotion = "alert" if level == "high" else "concern"
        event = {
            "event": "emotion",
            "data": {
                "affection": None,
                "loyalty": None,
                "metric": "psy_risk",
                "emotion": emotion,
                "feedback": t["advice"] or ("请留意对方异常索求" if level == "high"
                                           else "建议观察关系节奏"),
                "scam_mode": t["scam_mode"],
                "risk_level": level,
            },
        }
        self.sink(event)
        if self.metrics:
            self.metrics.record_event_out(self.name)
        return True


def mount_psy_risk_bridge(net: dict) -> dict:
    """把 PsyRiskBridge 挂进既有桥网（build_bridge_network 返回的 net dict）。"""
    bus = net["bus"]
    sink = net.get("pet_sink")
    if sink is None:
        from services.bridges.pet_sink import make_default_sink
        sink = make_default_sink()
    bridge = PsyRiskBridge(bus, sink,
                           metrics=net.get("metrics"),
                           arbiter=net.get("arbiter"))
    bridge.setup()
    net.setdefault("bridges", {})[bridge.name] = bridge
    return net
