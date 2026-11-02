# -*- coding: utf-8 -*-
"""
commitment_model（Rusbult 投资模型 I_X/O_Y）接入 AnalysisOrchestrator 的集成测试。

验证：
1. orchestrate() 返回 dict 含 commitment_structure 字段（区别于 commitment_tracker 的 commitment）
2. modules_called 记录 commitment_model 为 ok
3. 无 db / 消息为空时不崩（降级为空 dict）
4. commitment_structure 结构完整：investment / alternatives / withdrawal / predictability / commitment / engine
5. satisfaction 取 affection_engine 18维总分；取不到时 I_X/O_Y 仍算，不抛异常
"""
import os
import sys
import shutil
import tempfile
import pytest
from datetime import datetime, timedelta

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PROJECT_ROOT)
os.environ["QT_QPA_PLATFORM"] = "offscreen"

from models.database import Database
from services.analysis_orchestrator import AnalysisOrchestrator


@pytest.fixture
def temp_db():
    tmpdir = tempfile.mkdtemp(prefix="loveai_cm_")
    db = Database(os.path.join(tmpdir, "test.db"))
    db.init_tables()
    db.execute(
        "INSERT INTO persons (id, nickname, gender, relationship_stage) "
        "VALUES (:pid, :nick, :gender, :stage)",
        {"pid": "cm_person_001", "nick": "测试对象", "gender": "female", "stage": 3},
    )
    now = datetime.now()
    # 造一批带投资/替代性信号的消息，保证词典法有东西可算
    sent_lines = [
        "我们第一次一起去爬山，记得你当时怕高抓着我袖子",
        "我妈下周生日，想带你一起回去吃饭",
        "这房子租期快到了，我们要不要换个大点的一起住",
        "我给你买了你爱吃的那家糕点，在你公司楼下",
        "不管以后怎么样，我都希望你好好的",
    ]
    recv_lines = [
        "嗯",
        "我同事最近还在给我介绍对象",
        "哦，随便吧",
        "我闺蜜说我一个人过也挺好的",
        "行吧",
    ]
    for i in range(20):
        direction = "sent" if i % 2 == 0 else "received"
        pool = sent_lines if direction == "sent" else recv_lines
        content = pool[i % len(pool)]
        ts = (now - timedelta(hours=i)).strftime("%Y-%m-%d %H:%M:%S")
        db.execute(
            "INSERT INTO chat_messages (person_id, direction, content, created_at) "
            "VALUES (:pid, :dir, :ct, :ca)",
            {"pid": "cm_person_001", "dir": direction, "ct": content, "ca": ts},
        )
    yield db
    try:
        db.engine.dispose()
    except Exception:
        pass
    shutil.rmtree(tmpdir, ignore_errors=True)


def test_orchestrate_returns_commitment_structure(temp_db):
    """orchestrate 返回 dict 必须带 commitment_structure 字段。"""
    orch = AnalysisOrchestrator(db=temp_db)
    result = orch.orchestrate(
        person_id="cm_person_001",
        chat_text="我们周末一起去看电影吧",
        context={},
    )
    assert "commitment_structure" in result
    cs = result["commitment_structure"]
    assert isinstance(cs, dict)
    # 六大键都在
    for k in ("investment", "alternatives", "withdrawal", "predictability", "commitment", "engine"):
        assert k in cs, f"commitment_structure 缺键: {k}"
    assert cs["engine"].startswith("commitment_model")


def test_module_called_ok(temp_db):
    """modules_called 必须把 commitment_model 记为 ok。"""
    orch = AnalysisOrchestrator(db=temp_db)
    result = orch.orchestrate(
        person_id="cm_person_001",
        chat_text="嗯",
        context={},
    )
    assert result["modules_called"].get("commitment_model") == "ok", \
        f"commitment_model 未正常跑: {result['modules_called']}"


def test_structure_keys_populated(temp_db):
    """I_X 投资量 / O_Y 替代性 / 撤回冷淡 都应有数值字段。"""
    orch = AnalysisOrchestrator(db=temp_db)
    result = orch.orchestrate(
        person_id="cm_person_001",
        chat_text="我想你了",
        context={},
    )
    cs = result["commitment_structure"]
    # investment.self 应有 index 字段
    assert "self" in cs["investment"]
    assert "index" in cs["investment"]["self"]
    # alternatives 应有 pressure
    assert "pressure" in cs["alternatives"]
    # withdrawal 是 dict（只看 received 短回复）
    assert isinstance(cs["withdrawal"], dict)


def test_no_db_does_not_crash():
    """无 db 时 commitment_structure 降级为空，不抛异常。"""
    orch = AnalysisOrchestrator(db=None)
    result = orch.orchestrate(
        person_id="ghost",
        chat_text="你好",
        context={},
    )
    assert "commitment_structure" in result
    # 无 db → _load_recent_messages 返回 [] → analyze_commitment 收到空列表
    # 不崩即可；值可能是 None 或空 dict
    assert result["modules_called"].get("commitment_model") in ("ok", "failed", "skipped")


def test_satisfaction_absent_keeps_ix_oy(temp_db):
    """affection_engine 取不到分（新人物无 18 维记录）时，
    I_X/O_Y 仍照常输出，只是 COM 链可能 missing——不能崩。"""
    orch = AnalysisOrchestrator(db=temp_db)
    result = orch.orchestrate(
        person_id="cm_person_001",
        chat_text="随便",
        context={},
    )
    cs = result["commitment_structure"]
    # I_X / O_Y 是纯词典法，与 satisfaction 无关，必须有
    assert cs["investment"]["self"]["index"] is not None
    assert cs["alternatives"]["pressure"] is not None
