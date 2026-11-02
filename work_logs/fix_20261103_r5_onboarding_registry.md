# R5 修复日志：Onboarding 双写统一（P3/W6-5）+ huggingface_ssh 注册表收口（P2/W6-3）

- 执行时间：2026-11-03（UTC+8）
- 工程根：`F:\LoveAI_Portable\LoveAI-v2`
- venv Python：`.venv\Scripts\python.exe`
- 约束遵守：未跑全量 pytest（仅跑相关子集）；live `data/config.json` 未读 key/未改；冻结区未碰；微信两开关未碰。

---

## 项 1（P3/W6-5）Onboarding 双写标记不一致

### 勘察结论（真实读写链路）
- **唯一源选定：config.json 顶层 `onboarding_done`**（即 `runtime_paths.config_path()` 指向的 live `data/config.json`，由 `ConfigService` 持有内存）。
  - 选它的理由：main_window 已经读/写这里；与其它应用状态同文件、同一份内存；`settings_dialog` 只 `set()` 具体键、从不碰 `onboarding_done`，全量 `_save()` dump 内存不会冲掉它；生产实测 `data/config.json` 已有顶层 `onboarding_done=True`。
- 旧两套标记的真实链路：
  1. `app/widgets/main_window.py::_maybe_show_onboarding`（:316-342）：读 `cfg.get("onboarding_done")` 决定是否弹引导；关闭后 `cfg.set("onboarding_done", True)`（经 ConfigService 落盘）。**这是生产唯一生效的读/写。**
  2. `app/widgets/onboarding.py::_on_done`（:224-229）：向导点"完成"时调用模块级 `complete_onboarding()` 写 `data/onboarding_done.json`（独立 `{"done":bool}` 文件）。**生产实测该文件不存在（`Test-Path` = False），即孤儿写、无人读。**
  3. `services/config_service.py`：`_save()` 整份内存 dump；`set()` 即时落盘；`set_all()` 仅定义、app 侧无调用方；`app.first_run` 默认 True 仅在 config.json 缺失/不可解析时走 `_default_config()`。
  4. `app/service_facade.py::complete_onboarding`（:5893）→ `set_first_run_done()` → `set('app.first_run', False)`，仅被 IPC 侧调用，GUI 向导流程不走它。
- **first_run 回写根因**：代码里没有任何路径主动把 `app.first_run` 写成 True；R3 把盘上 `first_run` 改 false 后又被回写 True，是**内存快照陈旧覆盖**——ConfigService 启动时载入的内存里仍是旧值 True，之后任意一次 settings 保存 `_save()` dump 内存，就把 R3 的盘上修改盖回 True。修法必须在**引导完成时经同一份存活的 ConfigService 内存**把 `first_run` 置 false，使内存与盘一致。

### 改动（最小改）
1. `app/widgets/onboarding.py`
   - 模块 docstring 改为声明"唯一源 = config.json 顶层 `onboarding_done`"，旧独立标记文件降级为向后兼容/单测注入缝。
   - 新增 `_live_config_path()`（走 `runtime_paths.config_path()`，失败回退 `data/config.json`）。
   - `is_first_run(marker_path=None)`：注入路径→独立 `{"done":bool}` 语义（单测不变）；无参（生产）→读 live config.json 的 `onboarding_done`，读不到回退旧标记文件。
   - `complete_onboarding(marker_path=None)`：保留无参写 `_MARKER_PATH` 旧标记（`tests/test_onboarding.py::test_on_done_calls_complete` 依赖）；唯一源 config.json 的写盘交给 main_window 经 ConfigService 统一做（避免直接写盘被内存 dump 覆盖）。
2. `app/widgets/main_window.py::_maybe_show_onboarding`：向导关闭后除 `cfg.set("onboarding_done", True)` 外，**新增 `cfg.set("app.first_run", False)`**；facade 兜底分支同步加 `set_config_value("app.first_run", "false")`。
3. `services/config_service.py`：**未改**（post SHA256 == pre，证明无改动）。已核实 settings_dialog 全量写盘 dump 的是存活内存，引导完成后内存 first_run=false，30 次/会话保存不会回写 true。

### 数据侧
- live `data/config.json` **未改、未备份**：实测其 `onboarding_done=True`、`app.first_run=false` 两键本就一致，无需对齐。按任务约束"仅当确需对齐时才备份后改单键"，本项不触发。
- 验证用临时副本见 `work_logs/_r5_verify_onboarding.py`（`tempfile.mkdtemp`，结束即删，不碰 live）。

---

## 项 2（P2/W6-3）huggingface_ssh 注册表矛盾收口

### 勘察结论
- `gateway/app/providers/registry.py:134-147`：`huggingface_ssh` 原 `enabled_by_default=True`、`priority=1`（最高），但 `ssh_chat` 是 best-effort 占位——`health_check()` 跑 `ssh ... exit`，非交互下 `chat.hf.co` 返回 rc=255（2026-10-10 实测不可达，`services/hf_ssh_channel.py` 已是 disabled 占位）。
- 消费链路：`gateway/app/main.py:130-149` 启动自动注册**只挑 `verified_status == "verified_ok"`**，而该条目是 `needs_ssh`，本就不会被自动路由；但 `catalog_to_provider_config()` 会把 `enabled_by_default→enabled`、`priority` 直接映射，若被 Web UI/admin 实例化，`enabled=True + priority=1` 会让不可达端点抢占所有可达端点。`zero_config_entries()` 按 `(verified_status 桶, priority)` 排序，旧 priority=1 会把 needs_ssh 顶到零配置组前列。

### 改动
1. `gateway/app/providers/registry.py` huggingface_ssh 条目：
   - `enabled_by_default: True → False`
   - `priority: 1 → 80`（沉底，与其它 disabled 占位同档）
   - 条目内补注释口径：说明占位不可达、main.py 只自动注册 verified_ok、此处收口原因。
2. `docs/功能需求文档.md:2696`：把"两处口径矛盾，待统一"自注划掉，标注【R5/2026-11-03 已收口】，口径与 hf_ssh_channel.py disabled 一致。

---

## 备份与 SHA256

| 文件 | 改前 SHA256 | 改后 SHA256 | .bak 路径 |
|---|---|---|---|
| app/widgets/onboarding.py | 9D81CB0B733662BD6E4B931E6041F701EC32FE2E93BC47AC5ED09580B8A068B4 | 7C331B8103A978CD205AB654C5753197E07333BAF4324BFC78A620BB989829FE | app/widgets/onboarding.py.bak_20261103_r5_onboarding |
| app/widgets/main_window.py | 5D75CC769BADAE63E7A15CCC10176D13B3E0627E72CA00486FDC8AC31D755D5A | 9C8501CA06B9FE932B59B20A10DA4DBD93A53E257D79E4F72121B76F0C2A93D1 | app/widgets/main_window.py.bak_20261103_r5_onboarding |
| services/config_service.py | E4800B0365135FC7D0F0035193DAEE85C6D45FAB9135DF8691AF388C06A5847D | E4800B0365135FC7D0F0035193DAEE85C6D45FAB9135DF8691AF388C06A5847D（未改） | services/config_service.py.bak_20261103_r5_onboarding |
| gateway/app/providers/registry.py | EBADB8B693BE024B8102B0EAABB287C2E1A6D817DDECE4D8943F9DA81F9B0702 | 2D1EAED8567B39204C97572AFA6564C355E99CC6B4158666BAF56431FA0849C9 | gateway/app/providers/registry.py.bak_20261103_r5_registry |
| docs/功能需求文档.md | E4B7F6D4EE18C3F86505F1A420F0249AEB8436104D10DC370936ACF45CBE941D | 22F4598B5BD41A4132C093026704C001BC8EE058EA6F1FB8EE7E9D0B5F7BFD79 | docs/功能需求文档.md.bak_20261103_r5_registry |

- live `data/config.json`：未改，故未做 `.bak_20261103_r5_onboarding` 备份（两键本就一致）。

## 验证证据

1. **py_compile**（4 个改动文件）：OK。
2. **注册表断言**（`python -c` 直接导入）：
   - `huggingface_ssh.enabled_by_default = False`
   - `priority = 80`、`verified_status = needs_ssh`
   - `catalog_to_provider_config(e).enabled = False`、`priority = 80`
   - `zero_config_entries()` 前三 = `['llm7','pollinations','ollama']`（ssh 不再顶到首位）
   - 全部 assert 通过 → `REGISTRY ASSERT OK`。
3. **onboarding 调用链**（`work_logs/_r5_verify_onboarding.py`，临时 config 副本）：
   - 模拟新装（onboarding 缺失、first_run=True）→ 经 main_window 双写 → settings 保存 30 次 → 从盘重载：`onboarding_done=True`、`app.first_run=False`，未被回写 → `CHAIN ASSERT OK`。
   - 注入 marker_path 的独立 `{"done":bool}` 语义保留 → `MARKER-PATH SEAM OK`。
   - 无参 `is_first_run()` 读 live config.json 唯一源 → `NO-ARG READ SOURCE OK`。
4. **单测子集**：
   - `pytest tests/test_onboarding.py -q` → **12 passed**。
   - `pytest gateway/tests/test_router.py gateway/tests/test_fallback.py -q` → **14 passed**。
5. live 文件核对：`data/onboarding_done.json` 仍不存在（孤儿写从未在生产发生）；`data/config.json` mtime 未被本次操作改动。

## first_run 处理结论
**已修（不是登记项）**：根因是内存快照陈旧覆盖，已通过"引导完成时经存活 ConfigService 内存同时写 `onboarding_done=true` 与 `app.first_run=false`"收口；临时副本模拟 30 次全量保存后两键仍一致。代码侧无任何主动回写 true 的路径，settings_dialog/config_service 全量写盘不会再覆盖。
