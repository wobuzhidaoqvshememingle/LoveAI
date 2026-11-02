# Fix 20261103 r1 — wechat 窗口测试红测修复

## 背景
- 唯一红测：`test_p0_wechat_window_check.py::test_bring_to_foreground_activates_wechat_window`
- 根因：`wechat_service.py:1199-1203` 新增 P0-4 `IsHungAppWindow` 保护，测试中 `fake_user32` 为 `MagicMock()`，`getattr(user32, "IsHungAppWindow", None)` 自动生成的 MagicMock 调用后返回 truthy，导致 fake 窗口被判为 hung，提前 return False。
- 冻结区：`wechat_service.py`（wechat_*.py×17）只读不改。仅改测试文件。

## 文件
- 修改文件：`F:\LoveAI_Portable\LoveAI-v2\tests\test_p0_wechat_window_check.py`
- 备份文件：`F:\LoveAI_Portable\LoveAI-v2\tests\test_p0_wechat_window_check.py.bak_20261103_r1_wechat_test`

## SHA256
- 改前：`8A0081AF5DA07E16DCC81A13E778C51D8540271A22C52C9F3C677F040F77101A`
- 改后：`E665320FE7DEBDD473DDB6F32C8CA50BE29B1EEA6E793A7454EAED9A7C316BCE`

## 改动 diff（仅 1 行新增）
```diff
@@ test_p0_wechat_window_check.py  (test_bring_to_foreground_activates_wechat_window)
     fake_user32.GetWindowTextW.return_value = 0  # 空标题：按 hwnd 相等判定
+    fake_user32.IsHungAppWindow.return_value = False  # P0-4：fake 窗口不被判为 hung
     monkeypatch.setattr(ctypes.windll, "user32", fake_user32)
```
- 位置：第 59 行
- 意图：让 fake 窗口通过 `IsHungAppWindow` 检查（返回 False = 非 hung），使 `_bring_wechat_to_foreground` 走完整路径到 SetForegroundWindow，验证"窗口置前成功"的原始测试意图。
- 未触碰其它断言、未改其它测试函数。

## 改前红测输出（复现证据）
```
collected 3 items

test_p0_wechat_window_check.py::test_fill_text_aborts_when_wechat_not_foreground PASSED [ 33%]
test_p0_wechat_window_check.py::test_bring_to_foreground_returns_false_without_wechat PASSED [ 66%]
test_p0_wechat_window_check.py::test_bring_to_foreground_activates_wechat_window FAILED [100%]

================================== FAILURES ===================================
______________ test_bring_to_foreground_activates_wechat_window _______________
>       assert svc._bring_wechat_to_foreground() is True
E       assert False is True

------------------------------ Captured log call ------------------------------
ERROR    services.wechat_service:wechat_service.py:1201 P0-4 保护：微信窗口(hwnd=1234)无响应(IsHungAppWindow=True)，放弃本次粘贴，避免强拉前台触发崩溃

=================== 1 failed, 2 passed, 1 warning in 4.90s ====================
```

## 改后绿测输出（目标文件）
```
collected 3 items

test_p0_wechat_window_check.py::test_fill_text_aborts_when_wechat_not_foreground PASSED [ 33%]
test_p0_wechat_window_check.py::test_bring_to_foreground_returns_false_without_wechat PASSED [ 66%]
test_p0_wechat_window_check.py::test_bring_to_foreground_activates_wechat_window PASSED [100%]

======================== 3 passed, 1 warning in 4.17s =========================
```

## 相邻回归验证（-k "wechat" 子集）
```
collected 2545 items / 2453 deselected / 92 selected
... (92 项全部 PASSED)
=============== 92 passed, 2453 deselected, 1 warning in 15.47s ===============
```
覆盖范围：test_batch18_wechat_upgrade、test_batch7_g1/g4、test_batch9b、test_ocr_service、test_p0_wechat_window_check、test_reply_chain_production_keys、test_speech_service、test_wechat_key_controller_unit、test_wechat_oneclick_keygate_live、test_wechat_oneclick_shapegate、test_wechat_service_unit 等 wechat 相关测试，全部通过，无回归。

## 约束遵守
- 仅改 `test_p0_wechat_window_check.py`，未触碰 `wechat_service.py` 等冻结区文件。
- 未跑全量 pytest，仅跑目标文件 + `-k "wechat"` 子集。
