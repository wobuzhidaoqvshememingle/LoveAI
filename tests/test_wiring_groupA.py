# -*- coding: utf-8 -*-
"""Group A 接线测试：5 个新模块是否真的被主流程触达。

覆盖：
  ① MemoryRecaller 真被调用，记忆块拼进了 system_prompt
  ② distortion_diagnosis / first_principles / evidence_level / eight_disciplines
     各自被主流程触达（冒烟）
无 LLM、无网、无 GUI，全部用 mock。
"""
from __future__ import annotations

import os
import sys
from unittest.mock import MagicMock, patch

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.service_facade import ServiceFacade


def _make_facade(memories=None, llm_system_prompt_out=None):
    """构造最小 ServiceFacade，mock 掉所有重依赖。

    :param memories: 传给 mock_memory.get_memories 的返回值
    :param llm_system_prompt_out: 用于捕获 llm.chat() 收到的 system_prompt 列表
    """
    # --- mock LLM ---
    mock_llm = MagicMock()
    mock_llm.load_prompt.return_value = "BASE_SYSTEM_PROMPT"
    all_sps = []

    def _fake_chat(*args, **kwargs):
        if args:
            all_sps.append(args[0])
        return ""  # 返回空串 → llm_analysis 为 falsy，跳过 JSON 解析

    mock_llm.chat.side_effect = _fake_chat

    # --- mock config ---
    mock_config = MagicMock()
    def _cfg_get(key, default=None):
        if key == "llm.api_key":
            return "test-api-key"
        if key == "llm.pipeline.enabled":
            return False
        return default
    mock_config.get.side_effect = _cfg_get

    # --- mock memory service ---
    mock_memory = MagicMock()
    mock_memory.get_memories.return_value = memories or []
    mock_memory.extract_from_chat.return_value = []

    services = {
        "llm": mock_llm,
        "config": mock_config,
        "memory": mock_memory,
    }
    signals = MagicMock()
    facade = ServiceFacade(services, signals)

    # 预置 identity_state_inst 为 mock，避免 part(a) 真的去构造 IdentityState
    facade._identity_state_inst = MagicMock()
    facade._identity_state_inst.inject.return_value = None
    facade._identity_state_inst.get_state.return_value = {}

    # mock 掉 chat_assist overlay（避免 chat_assist 内部调 LLM 出错）
    facade._chat_assist_to_overlay = lambda text, person_id=None: []

    return facade, all_sps


# ================================================================ #
# ① MemoryRecaller 接线：记忆块拼进 system_prompt
# ================================================================ #
def test_memory_recall_block_injected_into_system_prompt():
    """当 memory 里有和 chat_text 相关的记忆时，render 块应出现在 system_prompt 里。"""
    fake_memories = [
        {
            "content": "她喜欢吃辣，不吃香菜",
            "category": "preference",
            "memory_type": "fact",
        },
        {
            "content": "上次约会在火锅餐厅",
            "category": "relationship",
            "memory_type": "fact",
        },
    ]
    facade, all_sps = _make_facade(memories=fake_memories)

    # patch 掉 affect_definer.current_reaction，让 part(b) 不崩
    with patch("services.affect_definer.current_reaction", return_value=None):
        result = facade._run_analysis(
            chat_text="今晚吃什么好，她喜欢辣的",
            person_id="test_pid",
        )

    # 主 LLM 调用（第一次 chat）的 system_prompt 应包含记忆召回块
    assert len(all_sps) >= 1, "llm.chat() 应被至少调用一次"
    main_sp = all_sps[0]
    assert "# 记忆召回" in main_sp, "主 system_prompt 应包含 MemoryRecaller 的渲染抬头"
    assert "她喜欢吃辣" in main_sp, "相关记忆内容应被召回并拼入 prompt"
    # 验证 result 里也有 distortion/fp/ledger/discipline 新字段
    data = result["data"]
    assert "distortion_diagnosis" in data
    assert "first_principles" in data
    assert "evidence_ledger" in data
    assert "discipline_check" in data


def test_memory_recall_no_crash_when_memory_empty():
    """memory 为空时不应崩，system_prompt 仍以 BASE 为主。"""
    facade, all_sps = _make_facade(memories=[])

    with patch("services.affect_definer.current_reaction", return_value=None):
        result = facade._run_analysis(
            chat_text="你好",
            person_id="test_pid",
        )

    assert len(all_sps) >= 1
    # 空记忆时不崩即可
    assert result["module"] == "chat_analysis"


def test_memory_recall_no_crash_when_memory_none():
    """self._memory 为 None 时不应崩。"""
    facade, all_sps = _make_facade(memories=None)
    facade.services["memory"] = None  # 强制 None

    with patch("services.affect_definer.current_reaction", return_value=None):
        result = facade._run_analysis(
            chat_text="你好",
            person_id="test_pid",
        )
    assert result["module"] == "chat_analysis"


# ================================================================ #
# ② 五个模块各自被主流程触达（冒烟）
# ================================================================ #
def test_distortion_diagnosis_reached():
    """result.data.distortion_diagnosis 应是有效诊断 dict。"""
    facade, _ = _make_facade()
    with patch("services.affect_definer.current_reaction", return_value=None):
        result = facade._run_analysis("你看着办吧，随便", "p1")
    d = result["data"]["distortion_diagnosis"]
    assert d is not None
    assert "layer" in d
    assert "repair_action" in d
    # "你看着办" 是 encoding 层信号
    assert d["layer"] == "encoding"


def test_first_principles_gated_on_complex():
    """长文本或含决策词时，first_principles.gated 应为 True。"""
    long_text = "我最近一直在纠结一个问题，不知道该不该跟他继续下去，" \
                "我们在一起三年了，但是最近总是吵架，我感觉很累，" \
                "要不要分手呢？怎么办才好？"
    facade, _ = _make_facade()
    with patch("services.affect_definer.current_reaction", return_value=None):
        result = facade._run_analysis(long_text, "p1")
    fp = result["data"]["first_principles"]
    assert fp is not None
    assert fp["gated"] is True
    assert fp["blocked"] is False


def test_first_principles_not_gated_on_short():
    """短文本不含决策词时，gated=False。"""
    facade, _ = _make_facade()
    with patch("services.affect_definer.current_reaction", return_value=None):
        result = facade._run_analysis("早上好", "p1")
    fp = result["data"]["first_principles"]
    assert fp is not None
    assert fp["gated"] is False


def test_evidence_ledger_reached():
    """result.data.evidence_ledger 应包含台账摘要。"""
    facade, _ = _make_facade()
    with patch("services.affect_definer.current_reaction", return_value=None):
        result = facade._run_analysis("今天心情不太好，有点难过", "p1")
    ledger = result["data"]["evidence_ledger"]
    assert ledger is not None
    assert ledger["total"] >= 0
    # 所有结论都不应是 VERIFIED（因为没给 source）
    for c in ledger["conclusions"]:
        assert c["level"] != "VERIFIED"


def test_eight_disciplines_reached():
    """result.data.discipline_check 应包含通过/违反统计。"""
    facade, _ = _make_facade()
    with patch("services.affect_definer.current_reaction", return_value=None):
        result = facade._run_analysis("测试文本", "p1")
    dc = result["data"]["discipline_check"]
    assert dc is not None
    assert "total" in dc
    assert "passed" in dc
    assert "violations" in dc
    assert dc["total"] == len(dc["violations"]) + dc["passed"]


def test_backward_compat_old_fields_preserved():
    """既有返回字段不应被删改。"""
    facade, _ = _make_facade()
    with patch("services.affect_definer.current_reaction", return_value=None):
        result = facade._run_analysis("你好", "p1")
    data = result["data"]
    # 旧字段必须存在
    assert "emotion" in data
    assert "keywords" in data
    assert "intent" in data
    assert "relation" in data
    assert "suggested_reply" in data
    assert "safety" in data
    assert "llm_raw" in data
    assert "fight_history_count" in data
    # 新字段必须存在
    assert "distortion_diagnosis" in data
    assert "first_principles" in data
    assert "evidence_ledger" in data
    assert "discipline_check" in data
