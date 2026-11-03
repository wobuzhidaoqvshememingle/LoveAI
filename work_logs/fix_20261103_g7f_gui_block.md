# R7-G7f：主窗口创建被 v4 judge LLM 阻塞修复（2026-11-03）

## 结论
**已修**：主窗口创建不再等 v4 judge LLM。冷启动到窗口可见 **18.5 秒**（此前 probe→窗口间隔 3 分 24 秒）；LLM judge 全程在后台线程，窗口创建前零 LLM 调用记录；标签先显「计算中…」，LLM 链结束后信号回刷真实值（心理 39.24→55.15 / 行为 100.00→80.60）。

## 1. 根因
- 阻塞链全在 GUI 线程同步执行：`MainWindow.__init__`（main_window.py:311）→ `_reload_active_person` → `_reload_affection` →（G7e 新增）`_reload_affection_v4` → `facade.get_affection_v4` → `AffectionEngineV4.analyze()` → `llm.chat()`。
- v4 analyze 带 LLM 重试链（openrouter 200/429 → ollama 11434 400×N → 本地规则兜底），G7e 实测冷启动在窗口构建阶段同步等了约 3 分 24 秒（13:13:23 probe done → 13:16:47 窗口创建），期间窗口未创建 = 用户看到黑屏/卡死。
- v4 自身降级容错（LLM 失败回落 hardcode_only）是有的，但**降级发生在 analyze() 内部**，整个 analyze() 仍然同步堵在窗口构建里——降级再快，窗口构建也得等它跑完。

## 2. 修法（选「窗口先可见 + 后台异步跑 v4」）
只改 `app/widgets/main_window.py`（facade 不动，G7e 的 60s TTL 缓存保留）：
- `main_window.py:288` 新增类信号 `_v4_loaded = Signal(object)`（跨线程自动 queued，emit 必回 GUI 线程）。
- `:312` `__init__` 里连接 `self._v4_loaded.connect(self._apply_v4_data)`。
- `:2118` `_reload_affection_v4()` 改为：标签立即置「心理/行为 计算中…」→ 起 daemon 线程 `threading.Thread(target=self._v4_worker, daemon=True).start()` 后**立即返回**，窗口构建不再等。
- `:2130` `_v4_worker()`：后台线程阻塞调 `self._facade.get_affection_v4(pid)`，完成后 `self._v4_loaded.emit(resp)`。
- `:2141` `_apply_v4_data()`：GUI 线程把真实值刷进顶栏双标签 + 人物档案卡（逻辑同 G7e）。
- 顶部 `import threading`。
- 线程安全：DB 走 SQLAlchemy WAL 连接池（models/database.py:355），BackgroundScheduler 早有跨线程调 facade 的先例；httpx 线程安全。

## 3. 窗口创建时间戳证据（gui_stderr_g7f.log）
```
13:26:40.230  Start-Process 启动
13:26:57      启动探活完成 overall=ok
13:26:58      app.window_manager: 窗口创建成功: main     ← 启动后 18.5s；probe→窗口 仅 1s
13:26:59      LoveAI 进入事件循环
13:28:12~13:28:37  openrouter/ollama LLM judge 调用   ← 窗口可见 73 秒后才发生（后台线程）
```
对比 G7e：probe 13:13:23 → 窗口 13:16:47（阻塞 3m24s，LLM 调用夹在中间）。
LLM 调用是否移出主线程：是——见 `main_window.py:2118-2139`（threading.Thread worker）。

## 4. 截图证据（work_logs\）
- `gui_verify_20261103_g7f.png`（窗口秒开态）：UI 全可用，v4 标签显「心理 计算中… / 行为 计算中…」。
- `gui_verify_20261103_g7f_filled.png`（后台算完态）：标签异步回填 **心理 39.24→55.15 / 行为 100.00→80.60**，顶栏环 68、左导航、微信预览 Dock、候选三选一、单轮分析输出卡均在。

## 5. 备份与 SHA256
| 文件 | 备份 | 改前 SHA256 | 改后 SHA256 |
|---|---|---|---|
| app/widgets/main_window.py | app/widgets/main_window.py.bak_20261103_g7f_gui_block | 4471FCA311409A2889FF0EDA3164786E7AD70F230888AADADF503296B230222D | D95A16539AA1ECBB30AC841615C43C04833B3A00788AE8D8FA28223362B7EE36 |

备份与改前哈希一致后才改；py_compile 通过。service_facade.py 本轮未动（沿用 G7e 版本：327ADB04…）。

## 6. 约束遵守
- 冻结区（knowledge\、wechat_*.py×17）零改动；生产库未动。
- 复跑命令：`cd F:\LoveAI_Portable\LoveAI-v2; .\.venv\Scripts\python.exe main.py`，日志 `work_logs\gui_stderr_g7f.log`。
