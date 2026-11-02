# -*- coding: utf-8 -*-
"""
_selftest_rs_20261028.py — reed_solomon.py 最小往返自测（基线验证产物）
流程：encode -> 注入 1~2 个符号错误 -> decode 恢复 -> 与原文逐字节比对。
2026-10-28 由基线子代理编写，不改动 reed_solomon.py 业务代码。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from reed_solomon import rs_encode, rs_decode  # noqa: E402

NSYM = 4
DATA_LEN = 20


def make_case(original: bytes) -> bytes:
    assert len(original) <= DATA_LEN
    return original + b"\x00" * (DATA_LEN - len(original))


def main() -> int:
    original = make_case(b"RS selftest 01234567")  # 20 字节整
    encoded = rs_encode(original, NSYM)
    assert len(encoded) == DATA_LEN + NSYM, f"编码长度异常: {len(encoded)}"

    failures = []

    # 0) 无错往返
    try:
        out0 = rs_decode(encoded, NSYM)
        assert out0 == original, "无错解码不一致"
        print("[PASS] rs_selftest_0: 无错往返 decode==encode")
    except Exception as e:  # noqa: BLE001
        failures.append(("无错往返", repr(e)))

    # 1) 注入 1 个符号错误
    c1 = bytearray(encoded)
    c1[5] ^= 0xA5
    try:
        out1 = rs_decode(bytes(c1), NSYM)
        assert out1 == original, "单错恢复不一致"
        print("[PASS] rs_selftest_1: 注入1错(0xA5@5) decode 恢复原文")
    except Exception as e:  # noqa: BLE001
        failures.append(("单错", repr(e)))

    # 2) 注入 2 个符号错误
    c2 = bytearray(encoded)
    c2[5] ^= 0xA5
    c2[17] ^= 0x3C
    try:
        out2 = rs_decode(bytes(c2), NSYM)
        assert out2 == original, "双错恢复不一致"
        print("[PASS] rs_selftest_2: 注入2错(0xA5@5,0x3C@17) decode 恢复原文")
    except Exception as e:  # noqa: BLE001
        failures.append(("双错", repr(e)))

    if failures:
        print("[FAIL] rs_selftest: " + repr(failures))
        return 1
    print("RESULT: RS SELFTEST ALL PASS (0错/1错/2错 三档往返一致)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
