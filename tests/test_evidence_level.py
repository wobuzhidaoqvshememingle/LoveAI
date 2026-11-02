# -*- coding: utf-8 -*-
"""EvidenceLedger 单元测试（纯逻辑，不依赖 GUI/网络）。"""
import os
import sys

import pytest

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from services.evidence_level import (  # noqa: E402
    CONCEPT_VS_REAL,
    INCONCLUSIVE,
    REFUTED,
    VERIFIED,
    EvidenceLedger,
)


def test_add_verified_with_sources():
    led = EvidenceLedger()
    cid = led.add_conclusion(
        "文件X第10行写了Y", VERIFIED,
        [{"kind": "file", "ref": "x.py", "line": 10}],
    )
    assert led.level_of(cid) == VERIFIED
    assert led.get_provenance(cid) == [
        {"kind": "file", "ref": "x.py", "line": 10}
    ]


def test_no_source_cannot_be_verified_downgrades():
    led = EvidenceLedger()
    cid = led.add_conclusion("拍脑袋结论", VERIFIED, [])
    assert led.level_of(cid) == INCONCLUSIVE


def test_none_sources_cannot_be_verified():
    led = EvidenceLedger()
    cid = led.add_conclusion("拍脑袋", VERIFIED, None)
    assert led.level_of(cid) == INCONCLUSIVE


def test_inconclusive_allowed_without_sources():
    led = EvidenceLedger()
    cid = led.add_conclusion("待补", INCONCLUSIVE)
    assert led.level_of(cid) == INCONCLUSIVE
    assert led.get_provenance(cid) == []


def test_refuted_and_concept_levels():
    led = EvidenceLedger()
    r = led.add_conclusion(
        "已被反证", REFUTED,
        [{"kind": "url", "ref": "http://example.com", "line": None}],
    )
    c = led.add_conclusion("只是设想", CONCEPT_VS_REAL)
    assert led.level_of(r) == REFUTED
    assert led.level_of(c) == CONCEPT_VS_REAL


def test_invalid_level_raises():
    led = EvidenceLedger()
    with pytest.raises(ValueError):
        led.add_conclusion("bad", "VERIFY")


def test_invalid_source_kind_raises():
    led = EvidenceLedger()
    with pytest.raises(ValueError):
        led.add_conclusion("bad", VERIFIED, [{"kind": "ghost", "ref": "z"}])


def test_missing_source_ref_raises():
    led = EvidenceLedger()
    with pytest.raises(ValueError):
        led.add_conclusion("bad", VERIFIED, [{"kind": "file", "ref": ""}])


def test_downgrade_if_conflict_from_verified():
    led = EvidenceLedger()
    cid = led.add_conclusion(
        "A=5", VERIFIED,
        [{"kind": "command", "ref": "echo 5", "line": None}],
    )
    assert led.level_of(cid) == VERIFIED
    led.mark_conflict(cid, "原始日志显示 A=7")
    new = led.downgrade_if_conflict(cid)
    assert new == INCONCLUSIVE
    assert led.level_of(cid) == INCONCLUSIVE
    rec = led.get(cid)
    assert rec["downgraded_from"] == VERIFIED
    assert rec["notes"]


def test_downgrade_no_conflict_stays_verified():
    led = EvidenceLedger()
    cid = led.add_conclusion(
        "A=5", VERIFIED, [{"kind": "file", "ref": "a.py", "line": 1}]
    )
    assert led.downgrade_if_conflict(cid) == VERIFIED


def test_downgrade_does_not_touch_refuted():
    led = EvidenceLedger()
    cid = led.add_conclusion("A=5", REFUTED, [])
    led.mark_conflict(cid, "反证")
    assert led.downgrade_if_conflict(cid) == REFUTED


def test_get_unknown_raises():
    led = EvidenceLedger()
    with pytest.raises(KeyError):
        led.get("nope")


def test_conclusion_ids_increment():
    led = EvidenceLedger()
    a = led.add_conclusion("x", INCONCLUSIVE)
    b = led.add_conclusion("y", INCONCLUSIVE)
    assert a != b
