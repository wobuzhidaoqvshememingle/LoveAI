# -*- coding: utf-8 -*-
"""R5 onboarding 双写统一验证（临时 config 副本，不碰 live data/config.json）。"""
import json, os, shutil, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from services.config_service import ConfigService

tmp = Path(tempfile.mkdtemp(prefix="r5_onb_"))
live = ROOT / "data" / "config.json"
cfg_path = tmp / "config.json"
shutil.copy2(live, cfg_path)

# 1) 模拟新装：把临时副本改成 onboarding 缺失 / first_run=true（不碰 live）
data = json.loads(cfg_path.read_text(encoding="utf-8"))
data.pop("onboarding_done", None)
data.setdefault("app", {})["first_run"] = True
cfg_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

cs = ConfigService(str(cfg_path))
print("== 初始（模拟新装）==")
print("  onboarding_done =", cs.get("onboarding_done", "<absent>"))
print("  app.first_run    =", cs.get("app.first_run"))

# 2) 模拟 main_window._maybe_show_onboarding 向导关闭后的写入（R5 新增双写）
cs.set("onboarding_done", True)
cs.set("app.first_run", False)

# 3) 模拟 settings_dialog 全量保存 N 次（约 30 次/会话，只 set 无关键，每次触发 _save）
for i in range(30):
    cs.set("ui.pet_enabled", True)
    cs.set("proxy.port", 7890)
    cs.set("llm.cloud.model", "gpt-4o-mini")

# 4) 从磁盘重载，断言两键一致且 first_run 没被回写
cs2 = ConfigService(str(cfg_path))
done = cs2.get("onboarding_done")
fr = cs2.get("app.first_run")
print("== settings 保存 30 次后从盘重载 ==")
print("  onboarding_done =", done)
print("  app.first_run    =", fr)
assert done is True, f"onboarding_done 应为 True，实得 {done!r}"
assert fr is False, f"first_run 不应被回写为 True，实得 {fr!r}"
print("CHAIN ASSERT OK: 两键一致 + first_run 未回写")

# 5) onboarding 模块：注入 marker_path 的独立语义（单测缝）保留
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from app.widgets import onboarding as ob
mk = tmp / "marker.json"
if mk.exists():
    mk.unlink()
assert ob.is_first_run(mk) is True
ob.complete_onboarding(mk)
assert ob.is_first_run(mk) is False
assert json.loads(mk.read_text(encoding="utf-8"))["done"] is True
print("MARKER-PATH SEAM OK: 注入路径独立 {'done':bool} 语义保留")

# 6) onboarding 模块：无参生产读取应指向 config.json 唯一源（monkeypatch _live_config_path）
ob._live_config_path = lambda: cfg_path
assert ob.is_first_run() is False, "config.json onboarding_done=True 后应非首启"
# 把临时 config 改成未完成，再断言无参读取识别为首启
d2 = json.loads(cfg_path.read_text(encoding="utf-8"))
d2["onboarding_done"] = False
cfg_path.write_text(json.dumps(d2, ensure_ascii=False, indent=2), encoding="utf-8")
assert ob.is_first_run() is True, "onboarding_done=False 应识别为首启"
print("NO-ARG READ SOURCE OK: 无参 is_first_run() 读 config.json 唯一源")

shutil.rmtree(tmp, ignore_errors=True)
print("ALL ONBOARDING VERIFY OK")
