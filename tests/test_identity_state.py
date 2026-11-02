# -*- coding: utf-8 -*-
"""IdentityState 身份连续性模块回归测试（tmp_path 隔离，不碰任何生产文件）。"""
import os
import sys

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PROJECT_ROOT)
os.environ["QT_QPA_PLATFORM"] = "offscreen"

from services.identity_state import IdentityState  # noqa: E402


class TestIdentityState:
    def test_record_turn_accumulates(self, tmp_path):
        ist = IdentityState(str(tmp_path))
        ist.record_turn("p1", text="你好呀", seconds=30)
        ist.record_turn("p1", text="在干嘛呢", seconds=45)
        st = ist.get_state("p1")
        assert st["message_count"] == 2
        assert st["total_seconds"] == 75
        # 最近一句非空文本更新为话题
        assert st["last_topic"] == "在干嘛呢"
        assert st["started_at"] is not None

    def test_record_turn_multi_sentence_takes_last(self, tmp_path):
        ist = IdentityState(str(tmp_path))
        ist.record_turn("p1", text="今天加班好累。晚上一起吃饭吗？我请客", seconds=60)
        assert ist.get_state("p1")["last_topic"] == "我请客"

    def test_mark_topic_updates(self, tmp_path):
        ist = IdentityState(str(tmp_path))
        ist.mark_topic("p1", "周末去海边看日落")
        assert ist.get_state("p1")["last_topic"] == "周末去海边看日落"

    def test_inject_contains_role_and_turns(self, tmp_path):
        ist = IdentityState(str(tmp_path))
        ist.set_persona("p1", "温柔学姐小满", "暧昧中")
        ist.record_turn("p1", text="今天加班好累", seconds=120)
        block = ist.inject("p1")
        assert "温柔学姐小满" in block
        assert "暧昧中" in block
        assert "第1轮" in block
        assert "上次我们聊到" in block

    def test_persistence_across_instances(self, tmp_path):
        ist = IdentityState(str(tmp_path))
        ist.set_persona("p2", "邻家姐姐阿澄", "恋爱中")
        ist.record_turn("p2", text="周末去吃那家火锅", seconds=300)
        # 二次实例 load 后状态还在
        ist2 = IdentityState(str(tmp_path))
        st = ist2.get_state("p2")
        assert st["role_name"] == "邻家姐姐阿澄"
        assert st["relationship_status"] == "恋爱中"
        assert st["message_count"] == 1
        assert st["total_seconds"] == 300
        assert "邻家姐姐阿澄" in ist2.inject("p2")

    def test_inject_unknown_person_no_crash(self, tmp_path):
        ist = IdentityState(str(tmp_path))
        block = ist.inject("nobody")
        assert isinstance(block, str)
        assert block.startswith("【我是谁】")
        # 不抛错、不产生幽灵记录（inject/get_state 均为只读，不落盘）
        assert ist.get_state("ghost")["message_count"] == 0
        assert not os.path.exists(os.path.join(str(tmp_path), "identity_state.json"))
