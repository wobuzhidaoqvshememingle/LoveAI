"""
LoveAI v2.0 - P1 C41 实时反馈引擎测试（直跑版）
运行：
  $env:PYTHONPATH = "F:\\LoveAI_Portable\\LoveAI-v2\\.venv\\Lib\\site-packages"
  & "E:\\DoubaoCache\\sandbox_runtime\\bases\\c98c5042338ed152c6f10ecd8591889f\\python\\python.exe" tests\\test_realtime_feedback.py
"""
import os
import sys

# 保证无论从哪个 cwd 运行，都能 import services
_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

from services.realtime_feedback import (  # noqa: E402
    RealtimeFeedbackEngine,
    get_realtime_feedback_engine,
)

_passed = 0
_failed = 0


def check(name: str, cond: bool, detail: str = "") -> None:
    global _passed, _failed
    if cond:
        _passed += 1
        print(f"  [PASS] {name}")
    else:
        _failed += 1
        print(f"  [FAIL] {name}  {detail}")


def main() -> int:
    print("== C41 实时反馈引擎测试 ==")

    # --- 0) 单例导入冒烟 ---
    eng = get_realtime_feedback_engine()
    check("单例 get_realtime_feedback_engine 返回实例",
          isinstance(eng, RealtimeFeedbackEngine))

    # --- 1) 生气场景：直接引擎，不注入 UI ---
    print("\n[1] 生气场景: '烦死了别跟我说话'")
    e1 = RealtimeFeedbackEngine()
    fb1 = e1.on_incoming_message("张三", "烦死了别跟我说话")
    print("    feedback:", fb1)
    check("severity 为 critical 或 warning",
          fb1["severity"] in ("critical", "warning"),
          f"got {fb1['severity']}")
    check("label 含 angry",
          "angry" in fb1["label"],
          f"got {fb1['label']}")

    # --- 2) 开心场景 ---
    print("\n[2] 开心场景: '哈哈哈哈哈你也太好玩了吧'")
    fb2 = e1.on_incoming_message("李四", "哈哈哈哈哈你也太好玩了吧")
    print("    feedback:", fb2)
    check("severity 为 info",
          fb2["severity"] == "info",
          f"got {fb2['severity']}")
    check("label 含 happy/love/excited",
          fb2["label"] in ("happy", "love", "excited"),
          f"got {fb2['label']}")

    # --- 3) 突变场景：5 条'嗯' → 突然愤怒质问 ---
    print("\n[3] 突变场景: 5x'嗯' -> '你到底在不在乎我！！！'")
    e3 = RealtimeFeedbackEngine()
    for _ in range(5):
        e3.on_incoming_message("王五", "嗯")
    fb3 = e3.on_incoming_message("王五", "你到底在不在乎我！！！")
    print("    feedback:", fb3)
    check("trend 命中 sudden",
          fb3["trend"] == "sudden",
          f"got {fb3['trend']}")

    # --- 4) 回调注入：recording list ---
    print("\n[4] 回调注入 recording list")
    recordings = []
    e4 = RealtimeFeedbackEngine(on_feedback=lambda d: recordings.append(d))
    fb4 = e4.on_incoming_message("赵六", "今天有点累")
    check("on_feedback 被调用",
          len(recordings) == 1,
          f"recordings={len(recordings)}")
    check("回调参数是 dict 且与返回一致",
          isinstance(recordings[0], dict) and recordings[0] is fb4,
          f"type={type(recordings[0])}")
    # 回调崩了不影响引擎
    def boom(_):
        raise RuntimeError("ui exploded")
    e4.set_on_feedback(boom)
    fb4b = e4.on_incoming_message("赵六", "测试崩溃回调不影响引擎")
    check("回调崩溃不影响引擎（仍正常返回 feedback dict）",
         isinstance(fb4b, dict) and "severity" in fb4b)

    # --- 5) 空字符串不崩 ---
    print("\n[5] 空字符串不崩")
    fb5 = e1.on_incoming_message("空串联系人", "")
    check("空串返回合法 feedback dict",
          isinstance(fb5, dict) and fb5["contact_id"] == "空串联系人",
          f"got {fb5}")

    # --- 附加：get_recent_feedback / reset ---
    print("\n[附加] get_recent_feedback / reset")
    recent = e1.get_recent_feedback("张三")
    check("get_recent_feedback 返回 list",
          isinstance(recent, list) and len(recent) >= 1,
          f"len={len(recent)}")
    e1.reset("张三")
    check("reset(contact) 后历史清空",
          e1.get_recent_feedback("张三") == [])

    print(f"\n== 结果: {_passed} passed, {_failed} failed ==")
    return 1 if _failed else 0


if __name__ == "__main__":
    sys.exit(main())
