# -*- coding: utf-8 -*-
"""MemoryDistiller 单元测试：触发条件、只提议不写入、JSON 持久化。"""
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from services.memory_distiller import MemoryDistiller


def test_below_min_count_no_trigger():
    d = MemoryDistiller()
    d.record_operation("reply_girl", "回复女生消息要看表情包")
    d.record_operation("reply_girl", "回复女生消息要看表情包")
    assert d.check_trigger() == []


def test_trigger_when_repeated_similar_contexts():
    d = MemoryDistiller()
    for ctx in [
        "每次回复女生消息都要先看她的表情包再组织语言",
        "回复女生消息之前先看对方发表情包再组织回复",
        "给女生回消息先观察表情包再组织措辞",
    ]:
        d.record_operation("reply_girl", ctx)
    candidates = d.check_trigger()
    assert len(candidates) == 1
    c = candidates[0]
    assert c["op_key"] == "reply_girl"
    assert c["count"] == 3
    assert c["suggested_skill_name"].startswith("skill_")
    assert len(c["evidence_contexts"]) == 3


def test_dissimilar_contexts_do_not_trigger():
    d = MemoryDistiller()
    for ctx in ["整理本月账单", "下载系统更新包", "预约下周六牙医"]:
        d.record_operation("random_task", ctx)
    assert d.check_trigger() == []


def test_propose_skill_does_not_write_state():
    d = MemoryDistiller()
    d.record_operation("reply_girl", "回复女生消息先看表情包再组织语言")
    d.record_operation("reply_girl", "回复女生消息前看对方表情包再组织回复")
    d.record_operation("reply_girl", "给女生回消息观察表情包再组织措辞")
    candidate = d.check_trigger()[0]
    proposal = d.propose_skill(candidate)
    assert proposal["skill_name"] == candidate["suggested_skill_name"]
    assert "trigger_condition" in proposal
    assert isinstance(proposal["steps"], list) and len(proposal["steps"]) >= 2
    assert "verification" in proposal
    assert proposal["requires_human_confirmation"] is True
    # 提议后计数状态不变（只提议，不固化）
    assert d._ops["reply_girl"] == [
        "回复女生消息先看表情包再组织语言",
        "回复女生消息前看对方表情包再组织回复",
        "给女生回消息观察表情包再组织措辞",
    ]


def test_save_and_load_roundtrip(tmp_path):
    d = MemoryDistiller()
    for ctx in ["相似上下文甲", "相似上下文甲", "相似上下文甲"]:
        d.record_operation("op_a", ctx)
    path = str(tmp_path / "distiller_state.json")
    d.save_state(path)

    d2 = MemoryDistiller()
    d2.load_state(path)
    assert len(d2._ops["op_a"]) == 3
    # 恢复后仍可正常触发
    candidates = d2.check_trigger()
    assert any(c["op_key"] == "op_a" for c in candidates)


def test_empty_op_key_ignored():
    d = MemoryDistiller()
    d.record_operation("", "whatever")
    assert d.check_trigger() == []
