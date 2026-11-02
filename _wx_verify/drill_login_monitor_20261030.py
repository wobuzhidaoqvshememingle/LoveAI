# -*- coding: utf-8 -*-
"""登录窗自动抓取监视器 #24 的离线验证。

不真的去点微信登录。分两部分：
  A. 负对照：真实检测器对「当前已登录的微信」应判定 非登录窗（不应触发）。
  B. 正例：注入假检测器，模拟「窗口从无到有」，验证监视器上升沿触发 dump 回调，
     并在 data\\wechat_decrypted\\dump\\ 生成一个真实 .dmp（只读 MiniDump）。
结果打印到 stdout；监视器内部状态与 on_dump 回调结果也打印。
"""
import os
import sys
import time

ROOT = r"F:\LoveAI_Portable\LoveAI-v2"
sys.path.insert(0, os.path.join(ROOT, ".venv", "Lib", "site-packages"))
sys.path.insert(0, ROOT)
os.chdir(ROOT)

from services.wechat_login_window_monitor import WechatLoginWindowMonitor  # noqa: E402

DUMP_DIR = os.path.join(ROOT, "data", "wechat_decrypted", "dump")


def find_live_weixin_pid():
    import psutil
    for p in psutil.process_iter(["pid", "name"]):
        if (p.info.get("name") or "").lower() in ("weixin.exe", "wechat.exe"):
            return p.info["pid"]
    return None


def main() -> int:
    print("=" * 72)
    print("登录窗自动抓取监视器 #24：离线模拟验证")
    print("=" * 72)

    # ---- A. 负对照：真实检测器现在看到什么 ----
    print("\n[A] 负对照：真实窗口检测器对当前微信状态的判定")
    mon = WechatLoginWindowMonitor()  # 默认真实检测器
    try:
        present, pid = mon._default_detect()
        print("  真实检测器 -> present=%s pid=%s" % (present, pid))
        if present:
            print("  >> 当前竟判定为登录窗（若微信正停在登录页则正常；否则需复核）。")
        else:
            print("  >> 符合预期：已登录的微信主界面不会被误判为登录窗（不触发 dump）。")
    except Exception as e:  # noqa: BLE001
        print("  真实检测器异常（记录，不硬试）: %s: %s" % (type(e).__name__, e))

    live_pid = find_live_weixin_pid()
    print("  当前存活的 Weixin/WeChat.exe pid = %s" % live_pid)

    # ---- B. 正例：模拟登录窗出现 ----
    print("\n[B] 正例：假检测器模拟「窗口从无到有」，验证上升沿触发 dump")
    before_files = set(os.listdir(DUMP_DIR)) if os.path.isdir(DUMP_DIR) else set()

    class FakeDetector:
        """前2次轮询=窗口未出现；第3次起=模拟登录窗出现。"""
        def __init__(self, pid):
            self.calls = 0
            self.pid = pid

        def __call__(self):
            self.calls += 1
            if self.calls < 3:
                return (False, None)
            return (True, self.pid)

    got = []
    det = FakeDetector(live_pid)
    mon2 = WechatLoginWindowMonitor(on_dump=lambda r: got.append(r),
                                    poll_interval=0.3, detector=det)
    mon2.start()
    # 轮询节奏：0.3s/次，前2次不触发，第3次(≈0.9s)触发；留足 dump 时间
    for _ in range(20):
        time.sleep(0.3)
        if got:
            break
    time.sleep(1.0)  # 等 dump 写完
    mon2.stop()

    st = mon2.status()
    print("  监视器状态: trigger_count=%s running=%s last_pid=%s"
          % (st["trigger_count"], st["running"], st["last_pid"]))
    print("  last_dump_ok=%s last_dump_path=%s" % (st["last_dump_ok"], st["last_dump_path"]))
    print("  last_error=%s" % st["last_error"])
    print("  on_dump 回调收到 %d 条: %s" % (len(got), got))

    after_files = set(os.listdir(DUMP_DIR)) if os.path.isdir(DUMP_DIR) else set()
    new_files = sorted(after_files - before_files)
    print("  dump 目录新增文件: %s" % new_files)
    for nf in new_files:
        fp = os.path.join(DUMP_DIR, nf)
        print("    - %s  (%.1f KB)" % (nf, os.path.getsize(fp) / 1024.0))

    print("\n[结论]")
    if got and st["trigger_count"] >= 1:
        print("  OK：模拟登录窗出现后，监视器自动触发了 dump 回调（上升沿有效）。")
        if st["last_dump_ok"] and new_files:
            print("  OK：已真实生成只读内存 dump 文件到 %s" % DUMP_DIR)
        elif live_pid is None:
            print("  如实记录：微信未运行，dump 仅验证了逻辑分支，未生成 .dmp。")
        else:
            print("  如实记录：触发了回调，但 MiniDump 未成功（见 last_error，多为权限/进程状态）。")
    else:
        print("  FAIL：模拟窗口出现后监视器未触发，需排查。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
