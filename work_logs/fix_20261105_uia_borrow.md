# fix_20261105_uia_borrow 交付说明

日期：2026-11-05
任务：把抖音视频「wechatauto-replica v1.0.9」的三个微信 4.x UIA 机制借鉴进 LoveAI（只借原理，不安装 wechatauto-replica 库、不改冻结区、机制自研实现）。
判类：只借原理。

---

## 一、改动文件清单（含行号）

| 文件 | 改动 | 行号范围 | 内容 |
|---|---|---|---|
| services\uia_desktop_bridge.py | +130 行 | L13–35 | ctypes 导入 + Win32 常量（WM_GETOBJECT=0x3D、OBJID_CLIENT=0、OBJID_QUERYCLASSNAMEIDX=-4、UIA_ROOT_OBJECT_ID=-25、SMTO_ABORTIFHUNG=0x2）+ 模块级 _winuser32（便于单测 mock） |
| 同上 | 新增 | L161–185 | 静态方法 _enum_child_windows：EnumChildWindows 递归枚举子孙 HWND，失败返回空列表 |
| 同上 | 新增 | L205–295 | 公开方法 activate_qt_accessibility(hwnd, deep_verify=True, min_nodes=8, wait_after=0.25)：对主窗+全部子孙窗口发三种 lParam 的 WM_GETOBJECT 触发 Qt 无障碍桥初始化，再用 UIA descendants() 数节点验证（≥8 才 True）；幂等；hwnd 无效/任一异常返回 False 不抛 |
| services\wechat_adapters\adapter_41.py | +28 行 | L49–50 | __init__ 新增 _uia_bridge=None、_uia_activated=False 槽位 |
| 同上 | 接线 | L129 | connect() 成功置位后调用 _try_activate_uia() |
| 同上 | 新增 | L136–158 | _try_activate_uia()：延迟 import UIDesktopBridge，调 activate_qt_accessibility(self._hwnd)，结果写 _uia_activated；任何异常吞掉置 False，绝不影响 connect 返回 True（失败静默回退 OCR 原路径） |
| services\wechat_service.py | +149/−10 行 | L876–981 | 新增 _resolve_wxid_to_name（机制2）：wxid_ 前缀或 persons.wxid/wxids(JSON)/aliases(JSON) 匹配 → wechat_nickname → nickname → aliases[0] → 原输入兜底；非 wxid 透传；DB mode=ro 只读、异常降级原输入 |
| 同上 | 接线 | L1032 | import_chat_history 搜索段：person_name = self._resolve_wxid_to_name(person_name)（搜索前先映射） |
| 同上 | 替换 | L1195–1221 | fill_text 适配器分支（机制3 / P0-1 修复）：adapter.send_message 之前先 _verify_target_chat(target_nickname)；不通过→记 error、不调 send_message、不返回 True，回退剪贴板+二次校验流程；target 为空/纯空格跳过校验（向后兼容）；:1256 既有校验保持不动（双保险） |
| tests\test_qt_accessibility_gate.py | 新增 166 行 | 全文件 | 8 用例：null/invalid hwnd、WM_GETOBJECT 三种 lParam 发送、幂等、SendMessage 全抛返回 False、adapter connect 触发激活、激活异常不影响 connect、无窗口不触发 |
| tests\test_wechat_service_wxid_adapter_fix.py | 新增 234 行 | 全文件 | 14 用例：wxid 映射 9（列命中/JSON 命中/兜底/透传/DB 异常/空输入）、搜索段用映射名 1、适配器分支校验 4（不匹配不调 send_message、匹配正常、空 target 跳校验、纯空格跳校验） |

## 二、备份清单（.bak 同目录，已双重复核 SHA256；.bak 被 .gitignore 覆盖不入库）

| 文件 | 原文件 SHA256（=.bak） | 新文件 SHA256 |
|---|---|---|
| services\wechat_service.py | A956D83C550272BEA980D2DA4132C931420AA31B558936034E53841CE1EEC32F | 4F6CFD5885141776E90E6B59CBE00AA734C1F3C619FB322B5CEBBC14A0DE62FD |
| services\uia_desktop_bridge.py | D509CEB729235FF0106076137AE6B70CFC82671AD66CEA6A2077FBD6C953CF1D | 64016C1A812D4FB4EA07A0829B432868AA887D3E14E7FCEAD6611C98AC9D57E5 |
| services\wechat_adapters\adapter_41.py | AA3D399748A00D55F15FDFBEDFFF0FE6873A07FF21339FA4DD173B5F126D740A | E16626EE0F5D865140DBC5AA246A55DEA06B32DCD5B84159BBAA7AA49E367146 |

## 三、测试结果

定向（实现子代理各自执行，均全绿）：
- `python -m pytest -q tests\test_wechat_service_unit.py tests\test_wechat_service_wxid_adapter_fix.py` → 25 passed (2.16s)
- `python -m pytest -q tests\test_qt_accessibility_gate.py tests\test_uia_desktop_bridge.py` → 9 passed (新 8 + 既有 notepad 冒烟 1；notepad 单条 232s 为本机 UIA COM 初始化慢，非改动引入)

全量（集成验收执行，694.52s）：
- **2641 passed / 2 skipped / 10 failed**
- 10 个失败**全部同根因**：`app/service_facade.py:2130  AttributeError: 'list' object has no attribute 'get'`（`_chat_assist_to_overlay(...).get("replies", [])` 打在 list 上），用例为 test_p1_next_step_predictor.py:1 + test_wiring_groupA.py:9。
- 归属：app/service_facade.py 在本轮开工前即处于未提交修改状态（任务首查 git status 即有 `M app/service_facade.py`），与本轮 5 个文件零交集；本轮新增 22 用例全部通过。按授权边界未擅自修改该既有脏区。

## 四、DB 红线核对（只读，全部不变）

| 项 | 实测 | 判定 |
|---|---|---|
| chat_messages 总行数 | 24,489 | 不变 |
| chat_messages person_id='0d3d74cd'（蛋卷） | 11,608 | 不变 |
| persons | 323 | 不变 |
| current_affection | 38 行，total_score 区间 [50.7, 67.8] | 不变 |
| affection_v4_report | 4 | 不变 |
| self_study_log | 3 | 不变 |
| long_term_memory | 30 | 不变 |

冻结区（knowledge\、wechat_*.py×17、boost_glide_planner.py）LastWriteTime 全部 ≤ 2026-11-03，未被触碰。

## 五、git

- commit：`1b7aacbe7a07cd671f5aaebd5290c3c782f68449`
  `feat(wechat): borrow wechatauto-replica UIA mechanisms - qt a11y gate + wxid name mapping + adapter chat verify (P0-1)`
- 内容：5 files changed, 697 insertions(+), 10 deletions(-)（严格定向 add，未卷进任何既有未提交/未跟踪文件、未 add .bak）
- tag：`fix_20261105_uia_borrow`（annotated）
- 提交后工作区剩余 = 既有未提交项（app/background_scheduler.py、app/service_facade.py、app/widgets/main_window.py、docs/*、services/consult_engine.py、services/safety_filter.py、tests/test_safety_filter.py 等）+ 既有未跟踪项（.workbuddy-ai/、docs/ui_design/、work_logs/workbuddy_deepseek_review_20261103.md 等），均非本轮产物。

## 六、机制原理（只借原理，自研实现）

1. **UIA 门热激活**：微信 4.x 是 Qt 5.15.14 应用，QWindowsUiaMainProvider 延迟初始化（Weixin.dll 冷态将读屏标志位置 0，主窗仅暴露 Qt51514QWindowIcon 空壳约 6 节点）。AT 客户端握手（WM_GETOBJECT 带 UiaRootObjectId 等）触发 Qt 调 QAccessible::setActive(true)，物化 mmui::* 子树。本实现走纯用户态消息路径（枚举 HWND+子孙，SendMessageTimeoutW 发 WM_GETOBJECT 三种 lParam，descendants 节点数验证），不注入、不 Hook、不写目标进程内存。
2. **wxid 搜索映射**：微信 4.x 搜索框只认昵称/备注，直接喂 wxid_xxx 搜不到人；open_chat 前先查本地 persons 表做 ID→展示名解析（wechat_nickname→nickname→aliases[0]→原输入兜底），映射失败不阻断主流程。
3. **失败自动回退 + P0-1 修复**：适配器分支原来直接 adapter.send_message 即 return，绕过 :1127 校验（社死级盲发风险）；现发送前过同一语义校验，不匹配拒绝并回退剪贴板流程（文本留剪贴板、不盲 Ctrl+V）。

## 七、未完成项 / 风险（如实上报）

1. **机制1 真机效果未验证且可能无效**：wechatauto-replica 靠 RVA 扫 Weixin.dll 写内存标志位才成功；本实现受"不注入/不写进程内存"约束，纯消息路径对微信 4.1.12+ 的硬 gate 可能无效。激活失败静默返回 False，adapter 行为与改动前一致（OCR 回退），不产生副作用。真机是否开门需用户自行开微信验证（GUI 验收以用户为准）。
2. **机制1 未把 UIA 接到具体控件定位**（get_new_messages/send_message 仍走 OCR）：本轮为"门 + 激活接线"最小落地；若真机验证门可开，后续可在 _uia_bridge 基础上接 find/click/type_text 定位标题栏通话按钮、表情行、friend 行。
3. **机制2 数据缺口**：蛋卷已知 wxid=wxid_ke3ghgo2z1ok22 不在 persons 任何行（wxid=NULL、wxids='[]'、aliases=["测试别名"]），对该 wxid 走兜底返回原输入，搜索框可能仍搜不到——属数据缺口非代码 bug，persons 补数据后自动生效。
4. **机制2 未覆盖 'wx_wxid_xxx' 前缀 id**（任务范围只要求 wxid_ 前缀 + persons 三列匹配）。
5. **未做 DB 缓存**：每次 import 全表扫 persons（表仅数百行，无性能问题）。
6. **全量 pytest 10 failed 属既有未提交改动区**（service_facade.py:2130），不在本轮授权范围，未擅自修改，需单独轮次处理。
7. **E2E/GUI 未真机验证**（遵守"不操作微信进程"约束）——"E2E 全绿"只对源码成立。
