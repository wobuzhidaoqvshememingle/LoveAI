# -*- coding: utf-8 -*-
"""R3.3-77 桥：LLM 网关 ↔ 桥网（网关路由结果可观测 / 桌宠状态）。

补齐桥接层缺口之一：此前桥网里有 任务/好感/记忆/罗盘/画像/NPC/家庭/忠诚度 十桥，
唯独「网关侧一次 LLM 路由结果」没有回流到桥网——无法在桌宠/可观测层感知
"这次回答走了哪个免费云端通道、是否失败兜底"。本桥把它接上：

  - 订阅 [GATEWAY_ROUTED]（载荷由 llm_gateway 路由成功/兜底后 publish）；
  - translate_in 清洗出 {person_id, provider, model, ok, latency_ms, routed_via}；
  - handle 投到桌宠表现出口（metric="gateway"，低强度，纯状态提示，不强制亲昵/顺从），
    并经仲裁登记一条可观测软写（PRI_EXPRESSION，与其它表现桥同档，不抢主线）。

设计口径与 loyalty_pet_bridge 对齐：
  - 事件类型常量登记在 events.py（本文件 re-export 兼容）；
  - headless 下用 InMemoryPetSink 捕获，生产态由 mount 时注入真实 sink；
  - 单桥异常被基类隔离，不炸总线与其他桥。

挂载：并入 services/bridges/__init__.py 的 build_bridge_network（R3.3-77 完成态）。
"""
from __future__ import annotations

import logging

from services.bridges.base import Bridge
from services.bridges.arbiter import PRI_EXPRESSION

logger = logging.getLogger(__name__)

from services.bridges.events import GATEWAY_ROUTED  # noqa: F401


class GatewayRouteBridge(Bridge):
    """LLM 网关一次路由结果 → 桥网可观测/桌宠状态（cosmetic 层，仲裁最低优先级）。"""

    name = "gateway_route"

    def __init__(self, bus, pet_sink, metrics=None, arbiter=None) -> None:
        super().__init__(bus, metrics, arbiter)
        self.sink = pet_sink  # callable(event_dict)
        self.last_routed_via: str | None = None
        self.last_ok: bool = False

    def subscribe_events(self) -> list[str]:
        return [GATEWAY_ROUTED]

    def translate_in(self, data: dict):
        pid = data.get("person_id")
        if not pid:
            return None  # 去噪：没有对象身份不联动
        routed_via = data.get("routed_via") or ""
        ok = bool(data.get("ok", True))
        return {
            "person_id": pid,
            "provider": data.get("provider") or "",
            "model": data.get("model") or "",
            "routed_via": routed_via,
            "ok": ok,
            "latency_ms": data.get("latency_ms"),
        }

    def constrain(self, translated: dict) -> dict:
        lat = translated.get("latency_ms")
        if isinstance(lat, (int, float)):
            translated["latency_ms"] = max(0.0, float(lat))
        return translated

    def handle(self, t: dict, raw: dict) -> bool:
        self.last_routed_via = t["routed_via"] or None
        self.last_ok = t["ok"]

        # 可观测软写走仲裁（最低优先级，不抢主线）
        self.claim("gateway", "last_routed_via", t["routed_via"],
                   PRI_EXPRESSION,
                   meta={"ok": t["ok"], "provider": t["provider"],
                         "latency_ms": t.get("latency_ms")})

        # 投到桌宠表现出口：metric="gateway" 纯状态提示，不触发亲昵/顺从情绪
        emotion = "idle" if t["ok"] else "concern"
        event = {
            "event": "emotion",
            "data": {
                "affection": None,
                "loyalty": None,
                "metric": "gateway",
                "emotion": emotion,
                "feedback": t["routed_via"] or ("在线" if t["ok"] else "降级"),
                "routed_via": t["routed_via"],
                "latency_ms": t.get("latency_ms"),
            },
        }
        self.sink(event)
        if self.metrics:
            self.metrics.record_event_out(self.name)
        return True


def mount_gateway_route_bridge(net: dict) -> dict:
    """把 GatewayRouteBridge 挂进既有桥网（build_bridge_network 返回的 net dict）。"""
    bus = net["bus"]
    sink = net.get("pet_sink")
    if sink is None:
        from services.bridges.pet_sink import make_default_sink
        sink = make_default_sink()
    bridge = GatewayRouteBridge(bus, sink,
                                metrics=net.get("metrics"),
                                arbiter=net.get("arbiter"))
    bridge.setup()
    net.setdefault("bridges", {})[bridge.name] = bridge
    return net
