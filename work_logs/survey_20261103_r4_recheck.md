# R4 复核勘察报告（只读）：R3 修复状态实测 + 冻结区 mtime 异常复查

- 勘察时间：2026-11-03（Asia/Shanghai, UTC+8）
- 工程根：`F:\LoveAI_Portable\LoveAI-v2`
- DB 连接：`data\loveai.db`，URI `mode=ro` 只读，全程无写操作
- 口径：逐项实测证据；冻结区只读不恢复、不修
- 关联基线：R3 修复轮 HEAD 提交 `d8efee1`（2026-11-03 05:07:55，"R3 修复轮：R2 遗留 3 项 + WorkBuddy 第4轮 11 条全部落地"）；冻结文件最近一次被提交时间 2026-11-03 03:06:11

---

## 一、R3 修复状态快速实测（DB mode=ro + 静态哈希）

| # | 检查项 | 基线预期 | 实测值 | 判定 |
|---|--------|----------|--------|------|
| 1 | `PRAGMA integrity_check` | ok | `ok` | **PASS** |
| 2 | `chat_messages` 总行数 | 24,489 | `24489` | **PASS** |
| 3 | 蛋卷 `person_id=0d3d74cd` 消息数 | 11,608 | `11608` | **PASS** |
| 4 | `deception_events` 中 `person_id=0` 记录 | 空（0 行） | `person_id=0` → 0 行；`person_id IS NULL` → 0 行；孤儿 person（不在 persons 表）→ 0 行。表内合法记录共 5574 行（蛋卷 5430），分布正常 | **PASS** |
| 5 | `loyalty` 表行数 | 28 | `28` | **PASS** |
| 6 | `current_affection` 蛋卷 `total_score` | 73.9 | `73.9`（updated_at=2026-11-02 20:22:30） | **PASS** |
| 6b | 蛋卷 `stage` | 7 | `current_affection` 表无 stage 列（列为 person_id/scores_json/total_score/updated_at）；stage=7 由 `affection_events` id=62 `stage_before=6 → stage_after=7` 佐证 | **PASS（佐证）** |
| 6c | `scores_json` 无 loyalty 键 | 无 | 19 个键（physical_attraction…health），`has loyalty key = False` | **PASS** |
| 7 | `affection_events` recalc id=62 在位 | 在位 | 行在位：`(62,'0d3d74cd','2026-11-02 20:22:30','__total__',5.9,'历史重算：11608条消息（主动示好167/付出11/傲娇2）',68.0,73.9,6,7,'recalc')` | **PASS** |
| 8 | 蛋卷 `persons` occupation/birthday/user_birthday | 非空 | occupation=`学生（专升本在读）`；birthday=`10月（具体日期未提及）`；user_birthday=`10月5号` | **PASS** |
| 8b | `soul_path`/`personality_path` | 相对路径 | soul_path=`persons\0d3d74cd\SOUL.md`；personality_path=`persons\0d3d74cd\personality.json`（均相对，无盘符前缀） | **PASS** |
| 9 | `config.json` `first_run` | false | **实际 `app.first_run = True`**（顶层无 first_run 键，嵌套在 `app` 节） | **FAIL** |
| 10 | SHA256 `services/chat_retention.py` | `1D786B1F…` | `1D786B1F1980C7193BE111D4E89FD75486070EA88BDA7B6F49106FADE71001E6` | **PASS** |
| 10b | SHA256 `services/deception_detector.py` | `1747586C…` | `1747586CA31F9ED0FB4EA3D063DF521E6FDD2D4D1F49BA80D203DC708A286E9D` | **PASS** |
| 10c | SHA256 `services/chat_importer.py` | `9C80645E…` | `9C80645E5E49912EB34CCD246312011C3D9E7AA2B6C48192E7E9A800B4A2186B` | **PASS** |
| 10d | SHA256 `models/database.py` | `5BA75580…` | `5BA7558080CADDBE4597D726FE6BA1CA7A2E676616C8BBE48B1CCA0EDBC4C176` | **PASS** |
| 10e | SHA256 `services/persona_analyzer.py` | `408F4DE0…` | `408F4DE0C62B15B373A2AB4FA56C78CDEF38DE9BF585077C88C2BE9764B2AB6B` | **PASS** |

### 项 9 FAIL 说明（唯一偏差）

- `config.json` 中 first_run 实际位于 `app.first_run = True`，与 R3 基线口径 `first_run=false` 不符。
- `config.json` 在 `.gitignore` 第 144 行（`config.json`），**未被 git 跟踪**（不在 index、不在 HEAD），因此无 git 基线可比。
- 文件 mtime = `2026-11-03 01:02:46`（R3 当夜窗口内被写入）。
- 处置：按只读指令仅记录，不修改。建议上级判断：是 R3 未真正落地该开关，还是落地后被启动流程翻回 True。

### 第一项小结

15 项中 14 项 PASS、1 项 FAIL（仅 config.json first_run）。DB 主库状态、5 个关键修复文件哈希全部与 R3 记录一致，**R3 修复主体状态稳定，无需修复**；唯一偏差为 config.json 运行开关。

---

## 二、冻结区 mtime 异常复查

方法：逐文件取 `LastWriteTime` 与 `git log -1 --format=%ci -- <file>` 最近提交时间对比；`mtime > commit +5s` 记为异常（工作树被晚于提交的外部触碰）。`git status --short` 全仓复核。

### 2.1 冻结清单逐项（17 个 services/wechat_*.py + 3 个补充件）

| 文件 | mtime | 最近 commit | 判定 |
|------|-------|-------------|------|
| services/wechat_access_manager.py | 2026-10-30 22:15:11 | 2026-11-03 03:06:11 | ok |
| services/wechat_advanced_reader.py | 2026-10-07 19:56:54 | 2026-10-15 23:34:42 | ok |
| services/wechat_auto_importer.py | 2026-10-30 22:15:11 | 2026-11-03 03:06:11 | ok |
| services/wechat_cache_reader.py | 2026-10-15 23:32:02 | 2026-10-15 23:34:42 | ok |
| services/wechat_config_parser.py | 2026-10-15 23:32:02 | 2026-10-15 23:34:42 | ok |
| services/wechat_db_decryptor.py | 2026-10-09 12:01:28 | 2026-10-15 23:34:42 | ok |
| services/wechat_db_reader.py | 2026-10-30 22:15:11 | 2026-11-03 03:06:11 | ok |
| services/wechat_importer.py | 2026-10-30 22:15:11 | 2026-11-03 03:06:11 | ok |
| services/wechat_key_controller.py | 2026-10-23 19:14:17 | 2026-11-03 03:06:11 | ok |
| services/wechat_key_extractor.py | 2026-10-30 22:15:11 | 2026-11-03 03:06:11 | ok |
| services/wechat_login_window_monitor.py | 2026-10-30 01:45:02 | 2026-11-03 03:06:11 | ok |
| services/wechat_mobile_reader.py | 2026-10-30 22:15:11 | 2026-11-03 03:06:11 | ok |
| services/wechat_oneclick.py | 2026-10-17 06:52:35 | 2026-11-03 03:06:11 | ok |
| services/wechat_realtime_monitor.py | 2026-10-30 22:15:11 | 2026-11-03 03:06:11 | ok |
| services/wechat_service.py | 2026-11-02 21:35:44 | 2026-11-03 03:06:11 | ok |
| services/wechat_system_reader.py | 2026-10-07 20:04:19 | 2026-10-15 23:34:42 | ok |
| services/wechat_vision_monitor.py | 2026-11-02 20:08:35 | 2026-11-03 03:06:11 | ok |
| services/boost_glide_planner.py | 2026-10-30 22:15:11 | 2026-11-03 03:06:11 | ok |
| services/memory_service.py | 2026-11-03 00:11:06 | 2026-11-03 03:06:11 | ok |

全部 19 个：`mtime < 最近 commit`，**无一异常**。

### 2.2 knowledge\ 目录

- `knowledge\` **未被 git 跟踪**（`git ls-files knowledge/` = 0 条），无 git 基线，改用 mtime 时间窗判断。
- 目录内最新 mtime = `2026-10-17 00:58:15`（`knowledge\亲密关系咨询\references\公开版\...`）。
- **2026-11-01 之后被修改的文件数 = 0**。R3 窗口内无外部写入证据。

### 2.3 git status 全仓复核

`git status --short` 仅输出两条未跟踪项：

```
?? work_logs/_r4_survey_db.py
?? work_logs/_r4_survey_db_out.txt
```

（此二文件为兄弟子任务 R4-1a 的残留临时脚本，非本次产物；全仓无任何 tracked 文件被修改。）

### 2.4 补充扫描（超出冻结清单的 tracked wechat_*.py）

对 `git ls-files "*wechat_*.py"` 全量（含 `app/`、`app/widgets/`、`services/loveai_gpt/python/`、`services/wechat_adapters/`、`tests/` 共 35 条路径）逐一跑同一 mtime-vs-commit 对比：**ANOMALY 数 = 0**。

### 2.5 与 R3 基线对比

| R3 已知异常 | 本次结果 |
|-------------|----------|
| 3 个微信 .py mtime 异常（mtime 晚于当时最近 commit） | 按"mtime vs 最近 commit"口径全部 ok。原因：R3 已于 2026-11-03 03:06:11 提交收纳这些文件，异常基准点前移；现有 mtime（10-30 / 11-02）均早于该提交。无新异常。 |
| memory_service.py 曾被外部改写 | 当前 mtime=2026-11-03 00:11:06 早于 R3 提交 03:06:11，且 `git status` 干净（工作树=HEAD），无提交后新增改写证据。 |
| 新增异常 | **无**。冻结区 19 文件 + knowledge\ + 全量 tracked wechat_*.py 均无 mtime 晚于最近提交的证据。 |

---

## 三、结论

1. **R3 修复状态：14/15 PASS**。DB（integrity ok / chat_messages 24489 / 蛋卷 11608 / deception_events person_id=0 空 / loyalty 28 行 / current_affection 73.9 / scores_json 无 loyalty / affection_events id=62 recalc 在位 stage 6→7 / persons 三字段非空且路径相对）与 5 个关键文件 SHA256 全部与 R3 记录一致，**R3 修复主体稳定，无需修复**。
2. **唯一 FAIL**：`config.json` 的 `app.first_run = True`（基线预期 false）；该文件 gitignored、mtime 2026-11-03 01:02:46，按只读指令仅记录待上级裁决。
3. **冻结区 mtime 异常：0 新增**。R3 时 3 个微信 .py 异常已被 R3 提交收纳；memory_service 无新增改写；knowledge\（untracked）11 月以来 0 写入。
4. 全程只读：DB `mode=ro`，未修改/恢复任何冻结文件，未写项目代码。临时脚本与输出：`work_logs\_r4_survey_r3check.py`、`_r4_survey_r3check.py_out`（_out.txt）、`_r4_survey_r3check2.py`、`_r4_survey_r3check2_out.txt`。
