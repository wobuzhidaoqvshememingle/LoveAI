# LoveAI 工程代码层 + git 只读勘察报告

- 勘察时间：2026-11-03（UTC+8）
- 工程根：`F:\LoveAI_Portable\LoveAI-v2`
- 模式：只读勘察；未修改任何 .py / 配置文件；git 仅跑 status/log/show/ls-files
- 冻结区（knowledge\、wechat_*.py×17、services\boost_glide_planner.py）只读不评，命中即跳过

---

## 0. 逐项判定速览

| # | 项 | 判定 |
|---|----|------|
| 1 | build_persona_6layer 接线 | **存疑（模块内已接线，生产导入入口未接通）** |
| 2 | 人物信息提取→写回 persons 表 | **代码链路达标；生产可达性存疑（同 #1）** |
| 3 | 好感度 person_id 桥接 | **达标** |
| 4 | chat_retention 代码默认值 | **达标（主路径）+ 1 处边角附注** |
| 5 | _run_startup_probe list/dict 误用 | **未达标（确认为 P1 bug，已给修复建议）** |
| 6 | git 现状 | HEAD=2aa0445；链完整；loveai.db 未被 git 跟踪 |
| 7 | pytest 复跑 | **242 passed / 1 failed / 2302 deselected**；test_weighted_decay_math 本次绿 |
| 8 | workbuddy_bugs.md | **不存在**（如实说明） |

---

## 1. build_persona_6layer 接线

**定义位置**
- `services/persona_analyzer.py:4616`
  ```python
  def build_persona_6layer(person_id: str, chat_messages: list = None) -> dict:
  ```

**模块内调用链（存在且完整，非孤岛）**
- `services/chat_importer.py:514`（在 `_run_post_import_persona` 内）
  ```python
  six = build_persona_6layer(person_id, msgs_norm)
  ```
- `_run_post_import_persona` 定义于 `services/chat_importer.py:479`，由 `_save` 在 `:467` 调用：
  ```python
  persona_summary = self._run_post_import_persona(person_id)
  ```
- `_save` 定义于 `services/chat_importer.py:424`，被四个入口调用：
  - `import_text` `:294` → `return self._save(...)`
  - `import_json` `:308` → `return self._save(...)`
  - `import_csv` `:332` → `return self._save(...)`
  - `import_file` `:316/:318/:319` 按扩展名分发到上三者

**其他调用点（均为非生产）**
- 根目录一次性脚本：`_verify_and_rerun.py:75`、`_rerun_persona_full.py:33`、`_run_persona_extraction.py:47`
- 测试：`tests/test_e2e_p03_person_memory.py:43/86/117/144/145/185/192`

**生产主程序可达性（关键问题）**
- `app/application.py:765` 接线的是 `WeChatImporter`（冻结的 `services/wechat_importer.py`），**不是** `ChatImporter`。
- GUI「从文本文件导入」按钮 `app/widgets/settings_dialog.py:227-228` → `_import_from_file`（`:888`）是**桩**：只读文件行数弹框（`:895-900`），**从不调用 ChatImporter、不写库、不触发画像**。
- `services/collectors/thirdparty/t3_manual.py:86` 只调 `ChatImporter(None).parse_text(text)`（只解析，不 `_save`，不画像）。
- `app/service_facade.py:74` 仅在模块注册表字符串里列了 `"chat_importer"`，`:4228` 之后实际用的是 `wechat_importer`。
- 全工程 grep `build_persona_6layer` 未命中任何 `wechat_*.py`（冻结区，仅陈述命中事实，不展开其内部）。

**判定：存疑**。`build_persona_6layer` 在 `services/chat_importer.py:514` 被真调用，函数本身不是孤岛；但能跑到这条链的 `ChatImporter._save` 在**生产 UI / application / service_facade 中 0 个调用方**——只有测试和根目录一次性脚本在跑。上一轮做的「接线到导入流程」接在 `_save` 内部，而 `ChatImporter` 这个入口本身没有被生产导入流程接通（生产导入走冻结的 WeChatImporter）。是否算「主程序 0 调用」请上级定夺；从最终用户导入聊天记录的视角看，画像提取当前不会被自动触发。

---

## 2. 人物信息提取流程（persona / occupation / birthday → persons 表）

**关键函数与写回链路（代码完整）**
- `services/chat_importer.py:479 _run_post_import_persona(self, person_id)` 编排全流程：
  1. `:493-496` 从 `chat_messages` 拉该 person 全量消息；
  2. `:514` `build_persona_6layer(...)`；
  3. `:521` `extract_family_context(msgs_norm)`；
  4. `:527` `_extract_occupation_birthday(received_texts, all_messages=msgs_norm)`；
  5. `:530-540` 写 `data/persons/<id>/persona_extraction.json`；
  6. `:542-560` **UPDATE persons 写回 occupation/birthday，且仅当原值为 NULL/空才写，不覆盖已有值**：
     ```python
     upd_occ = cur.get("occupation") in (None, "")
     upd_bd  = cur.get("birthday")  in (None, "")
     if new_occ and upd_occ:
         self.db.execute("UPDATE persons SET occupation=:occ, updated_at=datetime('now') WHERE id=:pid", ...)
     if new_bd and upd_bd:
         self.db.execute("UPDATE persons SET birthday=:bd, updated_at=datetime('now') WHERE id=:pid", ...)
     ```

**提取器实现**
- `:234 _extract_occupation_birthday(received_texts, all_messages=None)`：occupation 走 `_OCCUPATION_PATTERNS` 正则（`:251-256`），birthday 先走 `_BIRTHDAY_HARD_PATTERNS` 硬正则（`:258-266`），传了 `all_messages` 再叠加聪明版（`:271-275`）。
- `:81 _extract_birthday_smart(messages)`：区分说话人（received=对方/sent=用户）、上下文推断（「明天我生日」「我这个月生日」「我X号过生日」「生日快乐」等信号）、交叉验证，输出 `birthday` / `user_birthday` 及各自 evidence。

**判定：代码链路达标；生产可达性存疑（同 #1）**。「导入后自动跑画像并写回 persons 表」的代码确实存在且写回条件正确，但它只在 `ChatImporter._save` 内触发，而 `ChatImporter` 生产入口未接通（见 #1）。

---

## 3. 好感度桥接（game_system 单例）

文件：`services/game_system.py`

**默认值（仅作 DB 读不到时的兜底）**
- `:116-118`
  ```python
  self.person_id: str | None = None
  self.current_stage = "stranger"
  self.affinity = 0
  ```

**按 person_id 桥接（非硬编码 stranger/0）**
- `:216 load_from_db(self, db_path=None)`：
  - `:232-238` 读 `settings.active_person_id` → `pid`；无则返回 False 保持默认；
  - `:240-242` 按 person_id 参数化查询：
    ```python
    "SELECT total_score, scores_json FROM current_affection WHERE person_id = :pid"
    ```
  - `:253-263` 把 `self.person_id=pid`，`self.affinity=clamp(total,0,100)`，intimacy/trust 从 `scores_json` 解析，`current_stage=self.get_stage()`。
- `:271-273` 任何异常静默降级保持默认，不让主程序崩。

**单例生命周期**
- `:305-314 get_game_system()`：首次 new 后自动 `load_from_db()`。
- `:317-320 reset_game_system()`：切人后置空单例，下次重新按 active_person_id 加载。

**判定：达标**。好感度初始化/查询已按 `active_person_id`→`current_affection.person_id` 桥接；`stranger/0` 只是无激活人物或无记录时的静默兜底，不是硬编码。

---

## 4. chat_retention 代码默认值

主控制在 `app/application.py:205 _init_chat_retention_timer`，核心在 `:226-246`。

**默认值（已从代码根治，不靠配置文件）**
- `:243-245`
  ```python
  enabled         = bool(_get_cfg("chat_retention.enabled", False))   # 默认 False
  keep_per_person = int(_get_cfg("chat_retention.keep_per_person", 0)) # 默认 0
  max_age_days    = int(_get_cfg("chat_retention.max_age_days", 0))    # 默认 0
  ```
- `:249-251` `enabled` 为假时直接 `return`，retention 不挂定时器。

**嵌套 dict 兼容（不抛异常）**
- `:226-241 _get_cfg(key_path, default)`：先按 `.` 分段走嵌套 dict（`:229-234` 捕获 `KeyError/TypeError/AttributeError`），失败再回退扁平点号 `cfg.get(key_path)`（`:235-240` broad except），最后返回 default。两种格式都兼容，读不到也不抛。

**模块常量附注**
- `services/chat_retention.py:31-32` 仍保留 `DEFAULT_KEEP_PER_PERSON=500` / `DEFAULT_MAX_AGE_DAYS=180`；但 `application.py:266-272` 调 `run_chat_retention(...)` 时**显式传入** keep_per_person/max_age_days（默认 0），故运行时不使用这两个模块常量。
- 边角观察：`application.py:216-219` 局部初值仍是 `enabled=True / 500 / 180`，仅当 `cfg is None`（`:220 if cfg is not None` 整块跳过）时才会落到这组值。生产里 config 服务恒在，主路径默认值即 False/0/0；该边角仅在「config 服务缺失」的异常启动形态下才会让 retention 默认开。

**判定：达标（主路径）**。enabled=False / keep_per_person=0 / max_age_days=0 默认值与嵌套 dict 兼容均已落实，不依赖配置文件。附注上面那条 cfg=None 兜底边角，建议后续把 `:216-219` 也改成 False/0/0 以求彻底，但不影响本次主结论。

---

## 5. _run_startup_probe list/dict 误用（P1 bug）

**位置**：`app/application.py:1259-1261`
```python
items = report.get("items") or report.get("services") or {}
bad = [k for k, v in items.items()
       if isinstance(v, dict) and v.get("status") in ("degraded", "fail")]
```

**实际返回结构**（`services/startup_probe.py`）
- `:237` `items.append(fn())`、`:240` `items.append(_item(name, "fail", ...))` → `items` 是 **list**。
- `:262` `report = {"items": items, "summary": summary}`。
- 每个元素是 dict：`{"name","status"(ok/degraded/fail),"detail","fallback"}`（`:45`）。

**Bug 判定：确认为未达标（P1）**。`report["items"]` 是 list，代码却调 `items.items()` → 抛 `AttributeError: 'list' object has no attribute 'items'`。该异常被 `:1263 except Exception` 吞掉，只打一行 `启动探活跳过`。后果链：
- `:1254 write_degraded_to_logfile(report)` 已正常执行（它在 `startup_probe.py:271/289` 正确地把 items 当 list 迭代），日志文件能落盘；
- `:1252 self._startup_probe_status` 已正确置为 degraded/fail；
- 但 `:1262 self._startup_probe_bad = bad` **从未执行**，保留 `:1308` 的初值 `[]`；
- 于是 `_nudge_status_bar_probe`（`:1266`）走到 `:1282` `detail = "部分服务"`，状态栏只能显示「⚠ 启动探活降级：部分服务 未就绪」，**列不出具体是哪些服务降级**。

**建议修法（本轮只勘察，未改文件）**：
```python
raw_items = report.get("items") or report.get("services") or []
bad = [it.get("name", "?") for it in raw_items
       if isinstance(it, dict) and it.get("status") in ("degraded", "fail")]
self._startup_probe_bad = bad
```
（与 `startup_probe.py:289` 里 `it['status'] / it['name']` 的正确迭代方式对齐。）

---

## 6. git 现状（F:\Git\cmd\git.exe，只读）

**HEAD / 分支**
- `rev-parse HEAD` = `2aa044533a79b87101fd7e0c03d9d5f9cfa3a36f`
- `branch --contains e9a5e9f` → `* main`

**git log --oneline -20（顶部）**
```
2aa0445 fix: 聪明版生日提取器（区分说话人+上下文推断）+ retention 默认关闭根治
e9a5e9f night-maintain: P0/P1 修复轮次（2026-11-03 凌晨）
0ab4409 P2-7: Python 版本锁声明落盘（requirements.txt 头注释）
b72db65 P2-8: services/*.py 可达性统计
4439baf fix(deepseek-review-p2): P2-8 死模块归档
39654cb P2-3: TaskEngine 假接入改由 Application 注入真实实例
381e8f6 P2-2: generate_replies 645行拆四段
9d43a6a fix(deepseek-review-20261101): P2 优化项 4 个安全修复
6861751 fix(deepseek-review-20261101): P0×4 + P1×8，全量 pytest 2501 passed
...
```
- 已知链 `6861751→9d43a6a→381e8f6→39654cb→4439baf→b72db65→0ab4409` **完全在链**；`e9a5e9f` 在 `0ab4409` 与 `2aa0445` 之间，**确在链上**；`2aa0445` 即当前 tip，**无更新提交**。
- tag：`nightmaintain_20261103` 存在（另含 v3.0.0 / v3.1.x 系列 tag）。

**git show --stat 2aa0445**
```
app/application.py                |   6 +-   # retention 默认 True→False
services/chat_importer.py        | 212 +++-  # _extract_birthday_smart 等
.../fix_20261103_0200_smart_birthday_extract.md | 36 +
3 files changed, 236 insertions(+), 18 deletions(-)
```
- 与预期对照：含「聪明版生日提取器」「retention 默认值」✓；**本 commit 不含 DB 恢复文件**（DB 恢复对应另一份日志 `work_logs/fix_20261103_0114_p01_restore_chats.md`，应落在更早的 `e9a5e9f`，未在本 commit stat 内）。

**git ls-files data/**
- 输出为空 → **`data/` 下没有任何文件被 git 跟踪，loveai.db 未被 git 跟踪**（符合便携/隐私预期，库不入库）。

**git status --short 摘要**
- 已跟踪改动（M）很多，涉及 `services/persona_analyzer.py`、`services/wechat_*.py`、`models/database.py`、`main.py`、大量 `desktop-pet-electron/` 资源、`docs/*.md` 等；`app/application.py` 已随 2aa0445 提交，不在 M 列表（干净）。
- 未跟踪（??）大量根目录脚本、`services/*.py` 新模块、`docs/*.md`、桌宠帧图等。工作树整体是脏的，存在大量未提交改动。

---

## 7. pytest 复跑

命令：`python -m pytest -k "memory or chat_assist or wechat or deception or compass or preference" -q`

**结果：`1 failed, 242 passed, 2302 deselected, 5 warnings in 33.43s`**

**唯一红测**
- `tests/test_p0_wechat_window_check.py::test_bring_to_foreground_activates_wechat_window`
- 失败断言：`assert False is True`（`tests\test_p0_wechat_window_check.py:64`）。
- 根因：被测代码新增 P0-4 保护 `services/wechat_service.py:1201`（微信窗口 IsHungAppWindow 时放弃置前），但该测试的 fake `user32` 没 mock `IsHungAppWindow`，返回 truthy MagicMock → 日志打印 `IsHungAppWindow=True` → 判定「窗口无响应」返回 False。属「新保护未在单测里打桩」的测试侧失配（wechat_service.py 属冻结区，仅陈述现象不评改）。

**test_weighted_decay_math**
- 该 -k 子集不含它（2302 deselected）；单独补跑 `pytest -k weighted_decay_math -q` → **`1 passed, 2544 deselected`**。
- 结论：历史红（差 0.00036）**本次不复现，当前为绿**。

---

## 8. workbuddy_bugs.md 检查

- `F:\LoveAI_Portable\LoveAI-v2\work_logs\workbuddy_bugs.md` **不存在**。
- `work_logs\` 下相关文件（供参照，非任务要求摘录对象）：
  - `workbuddy_fixed.md`
  - `fix_20261103_0114_p01_restore_chats.md`
  - `fix_20261103_0125_p1_affection_bridge.md`
  - `fix_20261103_0130_retention_cfg_bug.md`
  - `fix_20261103_0200_smart_birthday_extract.md`
  - `survey_20261103_skill.md`、`验收报告_20261103_0140.md`

---

## 附：本轮新发现（供上级决策）
1. **P1（未改）**：`app/application.py:1259-1261` list/dict 误用，导致降级/失败服务名单无法上报状态栏（见 #5，已给修法）。
2. **接线存疑**：build_persona_6layer / occupation·birthday 提取代码完整，但 `ChatImporter` 在生产 UI/application/facade 无调用方，GUI 文本导入是桩——导入后自动画像目前对最终用户不生效（见 #1/#2）。
3. **测试失配**：`test_bring_to_foreground_activates_wechat_window` 因新增 IsHungAppWindow 保护未打桩而红（见 #7）。
4. retention `:216-219` cfg=None 兜底仍为 True/500/180 的边角（见 #4）。
