"""P2-3 smoke：验证 _chat_assist_to_overlay 返回 dict 里有 limited_task_fired 字段。
用 mock llm_gateway，不真连 LLM。跑完可删。
"""
import os, sys, types
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class _FakeLLM:
    def chat(self, *a, **kw):
        return "假回复"


class _FakeTE:
    """mock TaskEngine：模拟 generate_limited_task 命中。"""
    def generate_limited_task(self, person_id, message, emotion=None):
        if "周末" in (message or ""):
            return {"id": "lt_smoke_1", "title": "邀约推进",
                    "deadline": "2026-11-03 20:00:00", "person_id": person_id}
        return None

    def check_limited_task_expiry(self, person_id=None):
        return [{"id": "lt_old_1", "title": "过期任务", "status": "missed"}]


def main():
    import app.service_facade as sf_mod
    SF = getattr(sf_mod, "ServiceFacade", None)
    if SF is None:
        print("SMOKE_FAIL: ServiceFacade not found")
        return 1

    # 假 self：用 SimpleNamespace 挂方法所需的属性
    fake_self = types.SimpleNamespace()
    fake_self._llm = _FakeLLM()
    fake_self._safety = None
    fake_self._db = None
    fake_self._emotion = None
    fake_self.services = {"task_engine": _FakeTE()}
    fake_self._get_active_person_id = lambda: ""
    fake_self._build_chat_assist_context = lambda pid, txt: ""
    fake_self._load_contact_profile = lambda pid: None

    # mock ChatAssistService.generate_replies
    fake_svc = types.SimpleNamespace(generate_replies=lambda **kw: {
        "replies": [{"reply_text": "假回复A", "style_name": "温柔",
                     "reaction": "正面", "prob": "80%",
                     "outcome_prob": "高", "risk_level": "低", "needs_review": False}],
        "delay_suggestion": {},
    })
    import services.chat_assist as ca_mod
    orig_cls = ca_mod.ChatAssistService
    ca_mod.ChatAssistService = lambda **kw: fake_svc
    try:
        out = SF._chat_assist_to_overlay(fake_self, "周末一起吃饭吗", person_id="p_smoke")
    finally:
        ca_mod.ChatAssistService = orig_cls

    print("keys =", sorted(out.keys()))
    print("limited_task_fired =", out.get("limited_task_fired"))
    print("limited_task_expired =", out.get("limited_task_expired"))

    assert "limited_task_fired" in out, "缺 limited_task_fired 字段"
    assert isinstance(out["limited_task_fired"], list)
    assert len(out["limited_task_fired"]) == 1, "应命中 1 条限时任务"
    assert out["limited_task_fired"][0].get("id") == "lt_smoke_1"
    assert out["limited_task_fired"][0].get("title") == "邀约推进"
    assert len(out["limited_task_expired"]) == 1, "应返回 1 条过期任务"
    print("SMOKE_OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
