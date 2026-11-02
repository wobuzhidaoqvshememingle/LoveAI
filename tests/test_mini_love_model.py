# -*- coding: utf-8 -*-
"""mini_love_model 冒烟测试。

跑法（项目根）：
    .venv\\Scripts\\python.exe -m pytest tests\\test_mini_love_model.py -v
"""
from __future__ import annotations
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import pytest
from services.mini_love_model import (
    MiniLoveModel, Message, OutcomeRecord,
    EMOTION_LABELS, ATTACHMENT_TYPES, REPLY_TYPES, ACTIONS,
)


@pytest.fixture(scope="module")
def model(tmp_path_factory):
    # 用临时目录，避免污染真实 data/
    d = tmp_path_factory.mktemp("mlm")
    return MiniLoveModel(model_dir=str(d), auto_train=True)


def test_emotion_classifier_basic(model):
    r1 = model.analyze_emotion("哇好想你！")
    assert r1.label in EMOTION_LABELS
    assert 0.0 <= r1.confidence <= 1.0
    assert r1.polarity in ("pos", "neu", "neg")

    r2 = model.analyze_emotion("哦。")
    assert r2.label in ("cold", "neutral")

    r3 = model.analyze_emotion("你烦不烦")
    assert r3.label == "angry"


def test_persona_classifier_anxious(model):
    now = time.time()
    msgs = [
        Message("out", "在开会", created_at=now - 200),
        Message("in", "你在吗？怎么半天不回我", created_at=now - 100),
        Message("in", "我做错什么了吗", created_at=now - 90),
        Message("in", "你是不是烦我了", created_at=now - 80),
        Message("in", "别不理我好不好", created_at=now - 70),
    ]
    p = model.build_persona("p1", msgs)
    assert p.attachment in ATTACHMENT_TYPES
    assert 0.0 <= p.attachment_conf <= 1.0
    assert 0 <= p.n_messages
    # 焦虑信号密集，应判 anxious（允许小样本置信低）
    assert p.attachment == "anxious"


def test_reply_predictor(model):
    from services.mini_love_model.types import Persona
    p = Persona(person_id="x", attachment="anxious", avg_reply_delay_sec=120,
                question_rate=0.4, init_rate=0.5)
    pred = model.predict_reply("你吃饭了吗？", p, context={"hour": 20})
    assert pred.reply_type in REPLY_TYPES
    assert 0.0 <= pred.probability <= 1.0
    assert pred.expected_delay_sec >= 0
    assert pred.top_alternatives  # 非空


def test_task_recommender(model):
    from services.mini_love_model.types import Persona, ReplyPrediction
    p = Persona(person_id="x", attachment="anxious", avg_reply_delay_sec=120)
    pred = ReplyPrediction(reply_type="question", probability=0.3, expected_delay_sec=60)
    rec = model.recommend_action(
        state={"last_msg_age_sec": 300, "n_unanswered_from_her": 0},
        persona=p, prediction=pred,
    )
    assert rec.action in ACTIONS
    assert isinstance(rec.expected_value, float)
    assert 0.0 <= rec.risk <= 1.0


def test_learner_q_update(model):
    l = model._ensure_learner()
    l.record(OutcomeRecord(state_key="s_test", action="send_message", reward=0.8))
    l.record(OutcomeRecord(state_key="s_test", action="send_message", reward=0.6))
    l.record(OutcomeRecord(state_key="s_test", action="wait", reward=-0.2))
    assert l.q_value("s_test", "send_message") > l.q_value("s_test", "wait")
    assert l.best_action("s_test", explore=False) == "send_message"
    st = l.stats()
    assert st["n_updates"] >= 3


def test_e2e_chain(model):
    """走完整 5 模块一遍，不抛异常就算过。"""
    now = time.time()
    history = [
        Message("out", "在吗", created_at=now - 600),
        Message("in", "在呀，怎么了", created_at=now - 500),
        Message("out", "周末有空吗", created_at=now - 400),
        Message("in", "有的，怎么啦", created_at=now - 380),
    ]
    persona = model.build_persona("e2e", history)
    pred = model.predict_reply("周末一起吃饭？", persona, {"hour": 19})
    rec = model.recommend_action({"last_msg_age_sec": 200}, persona, pred)
    model.record_outcome(OutcomeRecord(
        state_key=f"e2e|{persona.attachment}|{pred.reply_type}",
        action=rec.action, reward=0.5,
    ))
    assert persona.n_messages > 0
    assert pred.reply_type in REPLY_TYPES
    assert rec.action in ACTIONS
