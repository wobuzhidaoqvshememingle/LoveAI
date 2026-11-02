# -*- coding: utf-8 -*-
"""P1#11 回归：new_message 事件必须带 person_id（按当前聊天对象昵称解析）。

背景（审查报告 P1#11）：wechat_service 监听 emit 的 msg 只有 person（昵称），
facade 回落 active_person——微信切到别人聊天时，消息/记忆/好感度全记错人。
"""
from services.wechat_service import WeChatService


class _FakeSignals:
    def __init__(self):
        self.emitted = []

    def new_message(self):
        raise RuntimeError("should be Signal-like; use recorder instead")


class _RecSignal:
    def __init__(self, sink):
        self._sink = sink

    def emit(self, payload):
        self._sink.append(payload)


def _bare_service(resolver=None):
    svc = WeChatService.__new__(WeChatService)
    emitted = []
    class _Sigs:
        new_message = _RecSignal(emitted)
    svc.signals = _Sigs()
    svc._person_id_resolver = resolver
    return svc, emitted


def test_emit_carries_person_id_from_resolver():
    svc, emitted = _bare_service(resolver=lambda nickname: "pid_" + nickname)
    svc._emit_new_message(
        {"content": "在吗", "direction": "received", "person": "小红"}, "小红")
    assert len(emitted) == 1
    assert emitted[0].get("person_id") == "pid_小红", \
        f"emit 未带 person_id：{emitted[0]}"
    assert emitted[0].get("content") == "在吗"


def test_emit_person_id_none_when_resolver_missing():
    svc, emitted = _bare_service(resolver=None)
    svc._emit_new_message({"content": "hi", "person": "小红"}, "小红")
    assert emitted[0].get("person_id") is None


def test_emit_survives_resolver_exception():
    def _boom(nickname):
        raise RuntimeError("db down")
    svc, emitted = _bare_service(resolver=_boom)
    svc._emit_new_message({"content": "hi", "person": "小红"}, "小红")
    assert len(emitted) == 1
    assert emitted[0].get("person_id") is None
