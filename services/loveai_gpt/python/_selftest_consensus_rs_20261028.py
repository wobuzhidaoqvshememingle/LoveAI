# -*- coding: utf-8 -*-
"""_selftest_consensus_rs_20261028.py — 子系统5：RS共识逻辑 + 里德-所罗门纠错自测。

覆盖：
  A) consensus_signal 投票规则（让步带需求/协作→consensus；顺从点头→compliance；
     放弃口吻→neutral；否定护栏）与 active_ratio 达标线（>=0.5 且 momentum!=down）。
  B) reed_solomon 编解码往返：无错、单错、双错 tamper 后恢复（nsym=4 最多纠 2 符号）。

跑法：.venv\\Scripts\\python.exe services\\loveai_gpt\\python\\_selftest_consensus_rs_20261028.py
"""
from __future__ import annotations

import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(_HERE)))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from services.consensus_signal import classify_one, detect  # noqa: E402
import importlib.util  # noqa: E402

# 直接按文件路径加载 reed_solomon（避免触发 services.loveai_gpt.__init__→torch）
_spec = importlib.util.spec_from_file_location(
    "reed_solomon", os.path.join(_HERE, "reed_solomon.py"))
_rs = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_rs)
rs_encode, rs_decode = _rs.rs_encode, _rs.rs_decode

PASS = 0
FAIL = 0


def check(name: str, cond: bool) -> None:
    global PASS, FAIL
    if cond:
        PASS += 1
        print(f"  PASS  {name}")
    else:
        FAIL += 1
        print(f"  FAIL  {name}")


def main() -> int:
    print("[A] consensus_signal 投票分类：")
    check("让步带需求→consensus", classify_one("可以，但你要早点睡")[0] == "consensus")
    check("协作措辞→consensus", classify_one("我们一起去吃饭吧")[0] == "consensus")
    check("顺从点头 好吧→compliance", classify_one("好吧")[0] == "compliance")
    check("顺从 听你的→compliance", classify_one("听你的")[0] == "compliance")
    check("放弃口吻 就这样吧→neutral", classify_one("就这样吧")[0] == "neutral")
    check("否定护栏 别爱我了→非consensus", classify_one("别爱我了")[0] != "consensus")

    print("[A2] detect 聚合与达标线：")
    msgs = [
        {"direction": "received", "content": "我们一起聊聊吧", "created_at": "2026-10-25 10:00:00"},
        {"direction": "received", "content": "可以，但周末得陪我", "created_at": "2026-10-24 10:00:00"},
        {"direction": "received", "content": "好吧", "created_at": "2026-10-23 10:00:00"},
    ]
    r = detect(msgs)
    check("consensus=2 compliance=1", r["consensus_event_count"] == 2 and r["compliance_event_count"] == 1)
    check("active_ratio=2/3 (round3)", abs(r["consensus_rate"] - 2 / 3) < 1e-3)
    check("达标 active_ratio>=0.5", r["main_signal_reached"] is True)

    print("[B] reed_solomon 编解码往返（nsym=4）：")
    original = b"Hello LoveAI 12345!"
    padded = original + b"\x00" * (20 - len(original))
    enc = rs_encode(padded, 4)
    check("无错往返一致", rs_decode(enc, 4)[:len(original)] == original)

    c1 = bytearray(enc); c1[3] ^= 0xFF
    check("单错(0xFF)恢复", rs_decode(bytes(c1), 4)[:len(original)] == original)

    c2 = bytearray(enc); c2[3] ^= 0xFF; c2[10] ^= 0xAB
    check("双错(0xFF/0xAB)恢复", rs_decode(bytes(c2), 4)[:len(original)] == original)

    print(f"\n==== SELFTEST RESULT: PASS={PASS} FAIL={FAIL} ====")
    return 0 if FAIL == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
