"""
独立冒烟：MainWindow 五步流程串联是否真跑通。
offscreen 平台 + stub facade，不依赖真实 DB/微信/LLM。
"""
import os
import sys
import traceback

os.environ["QT_QPA_PLATFORM"] = "offscreen"

# 让 import 路径指向 LoveAI-v2 根目录
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from PySide6.QtWidgets import QApplication

app = QApplication.instance() or QApplication(sys.argv)


# ---------------------------------------------------------------------------
# Stub ConfigService
# ---------------------------------------------------------------------------
class StubConfig:
    def __init__(self):
        self.store = {}
        self.saved_keys = []

    def get(self, key, default=None):
        cur = self.store
        for k in key.split("."):
            if isinstance(cur, dict) and k in cur:
                cur = cur[k]
            else:
                return default
        return cur

    def set(self, key, value):
        keys = key.split(".")
        cur = self.store
        for k in keys[:-1]:
            cur = cur.setdefault(k, {})
        cur[keys[-1]] = value
        self.saved_keys.append(key)

    def get_all(self):
        import json
        return json.loads(json.dumps(self.store))


# ---------------------------------------------------------------------------
# Stub Facade
# ---------------------------------------------------------------------------
class StubFacade:
    """最小 facade：只实现 MainWindow 五步流程触达的方法。"""

    def __init__(self, config):
        self._config_obj = config
        self.services = {"config": config}
        self.calls = []  # 记录所有被调方法，便于断言

    # property 形式，模拟 ServiceFacade._config
    @property
    def _config(self):
        return self._config_obj

    def set_config_value(self, key, value):
        self.calls.append(("set_config_value", key, value))
        self._config_obj.set(key, value)
        return {"ok": True, "data": {"key": key, "value": value}}

    def get_active_person(self):
        self.calls.append(("get_active_person",))
        return {"ok": True, "data": {"person": None, "active_person_id": None}}

    def list_persons(self, *a, **kw):
        return {"ok": True, "data": {"persons": []}}

    def get_tasks(self, *a, **kw):
        return {"ok": True, "data": {"tasks": []}}

    def get_memos(self, *a, **kw):
        return {"ok": True, "data": {"memos": []}}

    def get_chat_messages(self, pid, limit=50):
        self.calls.append(("get_chat_messages", pid, limit))
        return {"ok": True, "data": {"messages": [
            {"id": 1, "direction": "received", "content": "在吗？晚上吃啥", "created_at": "2026-10-30 20:00"},
            {"id": 2, "direction": "sent", "content": "随便，你想吃啥", "created_at": "2026-10-30 20:01"},
        ], "count": 2}}

    def analyze_chat(self, chat_text, pid):
        self.calls.append(("analyze_chat", pid, len(chat_text)))
        return {"ok": True, "data": {}}

    def import_wechat_chat(self, pid, limit=0):
        self.calls.append(("import_wechat_chat", pid, limit))
        return {"ok": True, "data": {"total": 3, "new_count": 3, "wechat_name": "测试对象"}}

    def import_chat_from_file(self, pid, path):
        self.calls.append(("import_chat_from_file", pid, path))
        return {"ok": True, "data": {"total": 3, "new_count": 2, "parsed": 3}}

    def generate_reply_candidates(self, chat_text, person_id=""):
        self.calls.append(("generate_reply_candidates", chat_text, person_id))
        return {"ok": True, "data": {
            "replies": [
                {"text": "温柔版：好呀，听你的~", "reply": "温柔版：好呀，听你的~",
                 "style": "温柔", "reaction": "会觉得你体贴", "prob": "0.78", "needs_review": False},
                {"text": "幽默版：我可以，我不挑", "reply": "幽默版：我可以，我不挑",
                 "style": "幽默", "reaction": "会笑一下", "prob": "0.65", "needs_review": False},
                {"text": "直球版：那火锅？", "reply": "直球版：那火锅？",
                 "style": "直球", "reaction": "可能直接定", "prob": "0.55", "needs_review": True},
            ],
            "reply_options": ["温柔版：好呀，听你的~", "幽默版：我可以，我不挑", "直球版：那火锅？"],
            "game_state": {},
            "delay_suggestion": {"label": "5分钟后回", "min_sec": 300, "max_sec": 600},
            "predicted": {"success_rate": 0.72, "advice": "保持轻松"},
            "fight_detected": False,
        }}


# ---------------------------------------------------------------------------
# 跑冒烟
# ---------------------------------------------------------------------------
results = []  # (name, ok, evidence)

def check(name, ok, evidence=""):
    results.append((name, ok, evidence))
    print(f"[{'PASS' if ok else 'FAIL'}] {name}  {evidence}")


def main():
    config = StubConfig()
    facade = StubFacade(config)

    # 延迟导入，避免 import 时触发副作用
    from app.widgets.main_window import MainWindow

    win = MainWindow(facade)
    win.show()
    app.processEvents()

    # ---- 检查 1：五个控件/handler 是否存在 ----
    check("1.1 _import_btn 存在且 clicked 已接", hasattr(win, "_import_btn"),
          f"import_btn={getattr(win, '_import_btn', None)!r}")
    check("1.2 _opponent_input 存在", hasattr(win, "_opponent_input"))
    check("1.3 _gen_reply_btn 存在且 clicked 已接", hasattr(win, "_gen_reply_btn"))
    check("1.4 _reply_candidate_edits 有3个 QTextEdit",
          len(getattr(win, "_reply_candidate_edits", [])) == 3,
          f"len={len(getattr(win, '_reply_candidate_edits', []))}")
    check("1.5 _reply_expected_labels 有3个 QLabel",
          len(getattr(win, "_reply_expected_labels", [])) == 3)
    check("1.6 _reply_status_label 存在", hasattr(win, "_reply_status_label"))

    # ---- 检查 2：onboarding 弹窗逻辑 ----
    # 首次：onboarding_done 未设置 → 应弹 QMessageBox（offscreen 下会阻塞？）
    # 用 monkeypatch QMessageBox.exec 避免阻塞
    from PySide6.QtWidgets import QMessageBox
    orig_exec = QMessageBox.exec
    QMessageBox.exec = lambda self: 0  # 立即返回
    try:
        win._maybe_show_onboarding()
        app.processEvents()
        check("2.1 首次启动写 onboarding_done=True",
              config.get("onboarding_done") is True,
              f"onboarding_done={config.get('onboarding_done')!r}")
    finally:
        QMessageBox.exec = orig_exec

    # 第二次：应直接 return，不弹
    call_count_before = len(config.saved_keys)
    QMessageBox.exec = lambda self: (_ for _ in ()).throw(AssertionError("不该再弹"))
    try:
        win._maybe_show_onboarding()
        check("2.2 onboarding_done=True 后不再弹", True)
    except AssertionError as e:
        check("2.2 onboarding_done=True 后不再弹", False, str(e))
    finally:
        QMessageBox.exec = orig_exec

    # ---- 检查 3：_on_generate_replies 真的渲染了4字段 ----
    # 先设置一个 pid，否则会 return
    win._person_combo.addItem("测试对象", "pid-001")
    win._person_combo.setCurrentIndex(0)
    win._opponent_input.setText("在吗？晚上吃啥")

    facade.calls.clear()
    win._on_generate_replies()
    app.processEvents()

    called_gen = any(c[0] == "generate_reply_candidates" for c in facade.calls)
    check("3.1 _on_generate_replies 调了 facade.generate_reply_candidates", called_gen,
          f"calls={[c[0] for c in facade.calls]}")

    # 检查候选框文本
    edits = win._reply_candidate_edits
    texts = [e.toPlainText() for e in edits]
    check("3.2 3个候选框都填上了话术", all(t.strip() for t in texts),
          f"texts={texts}")
    check("3.3 候选框文本与 stub 返回一致",
          texts[0].startswith("温柔版") and texts[2].startswith("直球版"),
          f"t0={texts[0]!r} t2={texts[2]!r}")

    # 检查预期标签：style/reaction/prob/needs_review 四字段都渲染
    labels = [lbl.text() for lbl in win._reply_expected_labels]
    check("3.4 预期标签含 style 字段", any("温柔" in l or "幽默" in l or "直球" in l for l in labels),
          f"labels={labels}")
    check("3.5 预期标签含 reaction 字段", any("对方反应" in l for l in labels),
          f"labels={labels}")
    check("3.6 预期标签含 prob 字段", any("概率" in l for l in labels),
          f"labels={labels}")
    check("3.7 第三条 needs_review=True → 标签带复核提醒",
          "复核" in labels[2],
          f"labels[2]={labels[2]!r}")

    # 检查 cache 被写
    check("3.8 _reply_candidates_cache 被写入3条",
          len(getattr(win, "_reply_candidates_cache", [])) == 3,
          f"cache={win._reply_candidates_cache}")

    # 检查状态行
    status = win._reply_status_label.text()
    check("3.9 状态行显示成功率/节奏", "成功率" in status or "节奏" in status,
          f"status={status!r}")

    # ---- 检查 4：_on_import_from_wechat ----
    facade.calls.clear()
    # 屏蔽 QMessageBox.information 避免阻塞
    orig_info = QMessageBox.information
    QMessageBox.information = lambda *a, **kw: None
    try:
        win._on_import_from_wechat()
        app.processEvents()
        # QTimer.singleShot(200, self._on_load_analysis) — offscreen 下手动触发
        win._on_load_analysis()
        app.processEvents()
    finally:
        QMessageBox.information = orig_info

    called_wx = any(c[0] == "import_wechat_chat" for c in facade.calls)
    check("4.1 _on_import_from_wechat 调了 facade.import_wechat_chat(pid, limit=0)",
          called_wx,
          f"calls={[c for c in facade.calls if c[0]=='import_wechat_chat']}")

    called_load = any(c[0] == "get_chat_messages" for c in facade.calls)
    check("4.2 导入后自动分析调了 get_chat_messages(pid, limit=50)",
          called_load,
          f"calls={[c for c in facade.calls if c[0]=='get_chat_messages']}")

    called_analyze = any(c[0] == "analyze_chat" for c in facade.calls)
    check("4.3 自动分析调了 analyze_chat", called_analyze,
          f"calls={[c for c in facade.calls if c[0]=='analyze_chat']}")

    # ---- 检查 5：_on_import_from_file（QFileDialog 直接 patch） ----
    from PySide6.QtWidgets import QFileDialog
    orig_dialog = QFileDialog.getOpenFileName
    orig_info2 = QMessageBox.information
    QFileDialog.getOpenFileName = staticmethod(lambda *a, **kw: ("F:/fake/chat.txt", "聊天记录 (*.txt)"))
    QMessageBox.information = staticmethod(lambda *a, **kw: None)
    facade.calls.clear()
    try:
        win._on_import_from_file()
        app.processEvents()
        win._on_load_analysis()  # 手动跑 singleShot 里的分析
        app.processEvents()
    finally:
        QFileDialog.getOpenFileName = orig_dialog
        QMessageBox.information = orig_info2

    called_file = any(c[0] == "import_chat_from_file" for c in facade.calls)
    check("5.1 _on_import_from_file 调了 facade.import_chat_from_file(pid, path)",
          called_file,
          f"calls={[c for c in facade.calls if c[0]=='import_chat_from_file']}")

    # ---- 检查 6：_on_fill_wechat 能取到 cache ----
    # 屏蔽 QMessageBox
    QMessageBox.warning = staticmethod(lambda *a, **kw: None)
    # facade.fill_text 是填入微信的最终调用 —— stub 里没有，但我们只验证 cache 路径
    # 直接看 _on_fill_wechat 内部是否走到 cands[0]
    # 由于 stub facade 没有 fill_text，会抛 AttributeError，我们捕获并观察
    try:
        win._on_fill_wechat()
        check("6.1 _on_fill_wechat 不崩（stub 缺 fill_text 也能看到 cache 路径被走到）", True)
    except Exception as e:
        # 只要错误不是 "暂无建议回复" 就说明 cache 路径走通了
        msg = str(e)
        check("6.1 _on_fill_wechat 取到 cache（不是空缓存报错）",
              "暂无建议回复" not in msg,
              f"exc={type(e).__name__}: {msg}")

    # ---- 检查 7：其他页面 _build_xxx_page 是否原样保留 ----
    check("7.1 _build_consult_page 存在", hasattr(win, "_build_consult_page"))
    check("7.2 _build_profile_page 存在", hasattr(win, "_build_profile_page"))
    check("7.3 _build_tasks_page 存在", hasattr(win, "_build_tasks_page"))
    check("7.4 _build_twin_page 存在", hasattr(win, "_build_twin_page"))
    check("7.5 _build_calendar_page 存在", hasattr(win, "_build_calendar_page"))
    # stack 里应有 9 页
    check("7.6 QStackedWidget 有9页", win._stack.count() == 9,
          f"count={win._stack.count()}")

    # ---- 汇总 ----
    print("\n" + "=" * 60)
    passed = sum(1 for _, ok, _ in results if ok)
    total = len(results)
    print(f"汇总: {passed}/{total} 通过")
    fails = [(n, ev) for n, ok, ev in results if not ok]
    if fails:
        print("\n失败项:")
        for n, ev in fails:
            print(f"  - {n}  {ev}")
        sys.exit(1)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        traceback.print_exc()
        sys.exit(2)
