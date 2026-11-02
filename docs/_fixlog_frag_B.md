# P0 修复碎片 B：微信 4.x 适配器「填入」与「确认发送」两步拆分

- 日期：2026-10-30
- 范围：仅改 3 个文件；`knowledge/` 只读；未动 `dist/`、`backups/`、`skills_archive/`、`vendor_lightrag/`。
- 红线遵守：`services/collectors/pc/p7_auto_vision.py` 顶部注释「绝不触碰 auto_send_message / _do_send_text（发送永远手动）」——本次未新增任何自动发送路径；`fill_text` 内绝不偷偷按回车。

## 备份（改前）

| 原文件 | 备份名 |
|---|---|
| `services/wechat_adapters/adapter_41.py` | `services/wechat_adapters/adapter_41.py.bak_p0fix_20261030` |
| `services/wechat_adapters/base.py` | `services/wechat_adapters/base.py.bak_p0fix_20261030` |
| `services/wechat_service.py` | `services/wechat_service.py.bak_p0fix_20261030` |

## 改动明细

### 1. `services/wechat_adapters/base.py`

- L58 基类抽象方法签名：
  - 改前：`def send_message(self, text: str) -> bool:`
  - 改后：`def send_message(self, text: str, send_after_paste: bool = False) -> bool:`
  - 语义：默认行为不变（只填入不发送），保证多态调用不报错；docstring 明确「发送动作由 confirm_send() 单独触发」。
- L67 新增基类默认方法 `confirm_send(self) -> bool`：默认 `logger.debug` 并返回 `False`，子类按需覆盖。

### 2. `services/wechat_adapters/adapter_41.py`

- L245 `send_message(self, text, send_after_paste=False)` 语义保留：默认只 Ctrl+V 粘贴，不按回车。
- L268 粘贴成功后新增 `self._notify_pasted(text)` 调用——绝不自动回车。
- L280 新增 `_notify_pasted(self, text)`：若注入的 `self.signals` 上挂有 `message_pasted` 信号（pyqtSignal，带 `.emit`）则 `emit(text)`；否则退化为 `logger.info("[41适配器] 已填入微信输入框（N 字），未自动发送，等待用户确认发送")`。不硬造 Qt 信号。
- L295 新增 `confirm_send(self) -> bool`：激活微信窗口后按一次 VK_RETURN（0x0D down+up）；未连接/无 hwnd 时返回 False 不抛异常。
- 原有 `send_after_paste=True` 分支保留（显式 opt-in 的自动发送路径，默认不触发）。

### 3. `services/wechat_service.py`

- L1018–L1026 `fill_text` 适配器分支：
  - 改前：`if self._adapter.send_message(text): logger.info("适配器发送消息成功（%d 字）", len(text)); return True`
  - 改后：`if self._adapter.send_message(text): logger.info("已填入微信输入框（%d 字），未自动发送；用户确认后调 confirm_send()", len(text)); return True`
  - 注释明确红线：`send_message` 默认 `send_after_paste=False`，只 Ctrl+V 不按回车；此处绝不偷偷按回车。
- L1063 新增 `WeChatService.confirm_send(self) -> bool`：转发给 `self._adapter.confirm_send()`（用 `getattr` 探测，可调用才调）；适配器未实现该方法时 `logger.warning` 并返回 False；非适配器模式/无适配器时 warning 返回 False。UI 层点「发送」按钮时走这里真的按一次回车。

## 验证结果

1. Import 冒烟：
   ```
   & .\.venv\Scripts\python.exe -c "from services.wechat_adapters.adapter_41 import WeChatAdapter41; from services.wechat_service import WeChatService; print('import ok')"
   -> import ok
   ```
2. 相关 pytest：
   ```
   & .\.venv\Scripts\python.exe -m pytest tests/ -k "wechat or adapter" -x -q
   -> 65 passed, 2229 deselected in 7.51s
   ```
3. 工程根 `_verify_p0_adapter41.py`（保留输出）：
   ```
   [1] WeChatAdapter41 实例化成功（signals=None）
   [2] send_message('测试') 返回 False（未连接预期 False，未抛异常）
   [3] 适配器存在 confirm_send() 方法
   WARNING services.wechat_adapters.adapter_41: [41适配器] confirm_send 失败：未连接或无微信窗口
   [4] 无窗口状态下 confirm_send() 返回 False（预期 False，未崩）
   [5] WeChatService 暴露 confirm_send() 转发方法
   ALL CHECKS PASSED
   ```

## 行为总结

- 「填入输入框」= `fill_text` → `adapter.send_message(text)`（默认 False，只 Ctrl+V），完成后日志/信号提示用户文本已在输入框。
- 「按发送」= UI 用户显式点发送 → `WeChatService.confirm_send()` → `adapter.confirm_send()` → 一次 VK_RETURN。
- 两步之间无任何自动回车路径，杜绝「粘贴后自动发出」。
