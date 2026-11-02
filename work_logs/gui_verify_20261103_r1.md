# LoveAI GUI 启动验证（2026-11-03 R1，F1 修复后轮）

## 结论
**界面正常 ✅** —— 进程存活、无致命异常栈、主窗口可见且主要 UI 元素完整、关键日志标记齐全。
本轮 F1（startup_probe list/dict 误用）修复**已生效**：状态栏提示从笼统「部分服务」变为具体服务名 `l3_api_key、voice_deps`，且不再出现 `'list' object has no attribute 'items'` 吞错。

## 1. 进程情况（启动前检查）
- 启动前 `Get-CimInstance Win32_Process` 扫描：无 GUI 实例；仅有两个 pytest 进程
  （PID 42504 / 26256，`python -m pytest tests/ -q`，2:19 启动）——按约束**未触碰**。
- 端口 9876 启动前空闲（上轮验收报告提过被占，本轮无冲突）。
- 处置：**新启动**实例。

## 2. 启动命令
```
F:\LoveAI_Portable\LoveAI-v2\.venv\Scripts\python.exe main.py
工作目录: F:\LoveAI_Portable\LoveAI-v2
Start-Process -WindowStyle Hidden -RedirectStandardError work_logs\gui_stderr_r1.log
                              -RedirectStandardOutput work_logs\gui_stdout_r1.log
启动时间: 2026-11-03 02:42:06（launcher PID=56920）
```
- launcher PID 56920（1 线程、隐藏 ConsoleWindowClass）派生子进程 **PID 69024（68 线程）= 真正的 Qt GUI 进程**。
- 因窗口挂在子进程，`Get-Process -Id 56920` 查不到 MainWindowHandle，需按 PID 69024 看窗口。

## 3. 窗口证据
| 项 | 值 |
|---|---|
| 窗口句柄 | HWND 727152（属 PID 69024） |
| 窗口类 | Qt6112QWindowIcon |
| 可见性 | IsWindowVisible=True，非最小化（Iconic=False） |
| 窗口标题 | **LoveAI v3.1.0 - LoveAI** |
| 窗口矩形 | (93,70)–(1339,864)，1246×794 |

截图（全屏 1536×864）：`F:\LoveAI_Portable\LoveAI-v2\work_logs\gui_verify_20261103_r1.png`
（246,947 字节，非空；图中可见左侧 persona「蛋卷/阶段4·female·学生(专升本在读)/好感度62」、
聊天分析/情感咨询/人物档案/英雄墙/勋章墙/日历备忘/NPC关系图/任务列表/数字分身 页签、
新建对象/导入聊天记录/生成回复 按钮、候选回复三选一面板、单轮分析输出框、右侧微信预览 Dock）。

## 4. 日志关键行摘录（work_logs\gui_stderr_r1.log）
```
02:42:11 [INFO] websockets.server: server listening on 127.0.0.1:9876
02:42:11 [INFO] LoveAI.pet_ws: 桌宠 WS 服务端已启动: ws://127.0.0.1:9876 (main_version=3.1.0)
02:42:14 [INFO] LoveAI: [chat_retention] 已被 config 关闭（chat_retention.enabled=false）   ← retention 标记在
02:42:14 [INFO] LoveAI: LoveAIApplication 初始化完成
02:42:24 [INFO] services.startup_probe: 启动探活 overall=fail（ok=5 degraded=1 fail=1）
02:42:24 [WARNING] LoveAI: 启动探活明细已写入 ...\logs\startup_probe.log
02:42:43 [INFO] app.window_manager: 窗口创建成功: main
02:42:45 [WARNING] LoveAI: 状态栏已提示探活故障: l3_api_key、voice_deps   ← ★F1 修复生效：具体服务名，非笼统「部分服务」
02:42:47 [INFO] LoveAI: LoveAI 进入事件循环
```
- **对比上轮**（gui_stderr3.log:92）旧日志有 `启动探活跳过: 'list' object has no attribute 'items'`，本轮该行**消失**。
- 全日志扫描 `Traceback|ERROR|Exception|致命|Fatal`：**0 命中**。
- `logs\startup_probe.log` 最新一条（02:42:24）：
  - `[FAIL] l3_api_key: 未配置任何 L3 云端 api_key`（环境性，未填 key）
  - `[DEGRADED] voice_deps: 缺失: pyaudio`（既有依赖缺失）
  - 两项均为预存环境问题，状态栏正确展示了这两个名字。

## 5. 已知/既有现象（非本次改动引入，如实记录）
- 桌宠拉起 `launch_failed`：`桌宠进程拉起后2秒内退出，可能未正确安装（桌宠未安装）`——与上轮一致；
  但本轮 liveportrait driver（venv-liveportrait，PID 63816/46144, --port 9230）被拉起且存活。
- `桌宠版本与主程序不一致：桌宠=30.5.1 主程序=3.1.0`（既有）。
- 探活 overall=fail（l3_api_key 未配 / pyaudio 缺失）——预存环境问题。
- `QSystemTrayIcon::setVisible: No Icon set`（既有警告，托盘仍显示）。

## 6. 判定
进程存活（PID 69024，68 线程，事件循环中）+ 无致命异常栈 + 主窗口截图可见全部主要界面元素
+ retention 标记在 + F1 探针修复输出（具体服务名 l3_api_key、voice_deps）在
→ **GUI 界面正常，F1 修复验证通过**。

## 7. 约束遵守
- 未杀任何进程（pytest 42504/26256、launcher 56920、GUI 69024 均在运行）。
- 未修改工程任何代码/配置。
- 截图仅用 user32/GDI 系统 API；为截主窗口做过 ShowWindow(SW_RESTORE)+SetForegroundWindow（未改动应用状态）。
