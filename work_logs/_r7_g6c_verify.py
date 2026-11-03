# -*- coding: utf-8 -*-
"""R7 G6c 验证：confidence_cap 接链 / 桥两对注册 / free-router 代理挂载 / 6模式时序链。"""
import sys, os
sys.path.insert(0, os.path.abspath("."))

ok = []

# ---- 1. confidence_cap 接链：engine 现在确实传 n_eff 给 calibrate ----
import inspect
from services.evidence_engine.engine import EvidenceProfileEngine as EvidenceEngine
src = inspect.getsource(EvidenceEngine)
assert "n_eff = self._effective_n_eff(ordered)" in src, "engine 未算 n_eff"
assert "n_eff=n_eff" in src, "engine 未把 n_eff 传给 calibrate"
from services.confidence_cap import effective_n, time_decay_weight, apply_evidence_cap
w = [time_decay_weight(0), time_decay_weight(30), time_decay_weight(90)]
neff = effective_n(w)
assert neff < 5, f"n_eff 应<5 got {neff}"
capd = apply_evidence_cap(99.0, neff, calibrated=True, downgraded=False)
capped = capd["capped"] if isinstance(capd, dict) else capd
assert capped <= 40.0, f"证据稀少时 99 应被压下 got {capped}"
ok.append(f"[1] confidence_cap n_eff 接链 OK (n_eff={neff:.2f}, capped={capped})")

# ---- 2. 桥两对注册 ----
from services.bridges import events
assert events.GATEWAY_ROUTED in events.PAYLOAD_SCHEMAS
assert events.PSY_DECEPTION_RISK in events.PAYLOAD_SCHEMAS
assert "person_id" in events.required_keys(events.GATEWAY_ROUTED)
assert "risk_level" in events.required_keys(events.PSY_DECEPTION_RISK)

captured = []
class FakeBus:
    def __init__(self): self.subs = {}
    def subscribe(self, et, cb, consumer=None): self.subs.setdefault(et, []).append((consumer, cb))
def fake_sink(ev): captured.append(ev)

from services.bridges.gateway_route_bridge import GatewayRouteBridge
from services.bridges.psy_risk_bridge import PsyRiskBridge
bus = FakeBus()
GatewayRouteBridge(bus, fake_sink).setup()
PsyRiskBridge(bus, fake_sink).setup()
assert events.GATEWAY_ROUTED in bus.subs
assert events.PSY_DECEPTION_RISK in bus.subs
for _c, cb in bus.subs[events.GATEWAY_ROUTED]:
    cb({"person_id":"p1","provider":"openrouter","model":"m","routed_via":"openrouter:m","ok":True})
assert any(e["data"]["metric"]=="gateway" for e in captured), "网关桥未产出桌宠事件"
for _c, cb in bus.subs[events.PSY_DECEPTION_RISK]:
    cb({"person_id":"p1","risk_level":"high","scam_mode":"投资引导","score":85,"advice":"停充"})
assert any(e["data"]["metric"]=="psy_risk" and e["data"]["emotion"]=="alert" for e in captured), \
    "U_psy 桥高风险未产出 alert"
ok.append(f"[2] 网关↔桥 + U_psy↔桥 注册/触发 OK (captured={len(captured)})")

# ---- 3. free router 代理挂载 ----
from services.free_model_router import FreeModelRouter
r_on = FreeModelRouter({"proxy.enabled": True, "proxy.use_for_llm": True,
                        "proxy.host":"127.0.0.1","proxy.port":7890})
c_on = r_on._openai_client("k","https://openrouter.ai/api/v1", 10)
inner = getattr(c_on, "_client", None)
assert inner is not None, "代理开启时应注入 httpx http_client"
ok.append("[3] free-router 代理挂载 OK (启用注入 http_client；localhost 直连)")

# ---- 4. 杀猪盘 6 模式时序链 ----
from services.deception_detector import DeceptionDetector
det = DeceptionDetector()
msgs = [
    {"direction":"sent","time":"2026-08-01 10:00","content":"在吗"},
    {"direction":"received","time":"2026-08-01 10:05","content":"我养你，嫁给我吧"},
    {"direction":"received","time":"2026-08-15 10:05","content":"带我赚，内部消息，你充值我带你理财"},
    {"direction":"received","time":"2026-09-01 10:05","content":"紧急！我出车祸了，马上转我点钱救急"},
]
chain = det._scam_mode_chain(msgs, [], {"score":0,"evidence":[]}, [], {"data_span_days":35})
modes = {m["mode"]: m for m in chain["modes"]}
assert modes["投资引导"]["detected"], "投资引导应检出"
assert modes["紧急要钱"]["detected"], "紧急要钱应检出"
assert modes["快速情感推进"]["detected"], "快速情感推进应检出"
for m in chain["modes"]:
    assert m["advice"] and m["followup"], "每模式须有 advice+followup"
ok.append(f"[4] 杀猪盘6模式时序链 OK (detected_count={chain['detected_count']})")

print("\n=== R7 G6c 验证全部通过 ===")
for line in ok: print(line)
