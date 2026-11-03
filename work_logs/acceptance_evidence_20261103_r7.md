# R7 只读验收报告（acceptance_evidence_20261103_r7.md）

- 日期：2026-11-03
- 工程根：`F:\LoveAI_Portable\LoveAI-v2`；venv `.venv\Scripts\python.exe`；主库 `data\loveai.db`（`mode=ro` 只读连接）
- 验收脚本：`work_logs\_r7_verify.py`（DB+哈希+config，输出 `_r7_verify_out.txt`）、`work_logs\_r7_func.py`（功能抽查）
- 本轮：9 组修复（G1 双阶段/忠诚度 / G2 设置默认值 / G3 画像导入 / G4 scripts 路径 / G5 DB 数据 / G6a 前端桌宠 / G6b 安全隐私 / G6c 网关桥接 / G7 affection 哲学）
- 约束：全程只读，未写 DB/代码、未删文件、未跑 GUI；pytest 为唯一执行测试命令

---

## 总览：全部 PASS（2 项需说明）

| # | 验收项 | 结果 |
|---|---|---|
| 1 | 全量 pytest | **PASS** 2590 passed / 2 skipped / 0 failed（913s） |
| 2 | DB mode=ro 红线 | **PASS** 全部命中 |
| 3 | R7 改后文件 SHA256 | **PASS** 34 项全串 MATCH + chat_importer 前缀 MATCH |
| 4 | R7 .bak 改前备份 | **PASS** 11 项全串 MATCH |
| 5 | R1–R6 冻结回归（11 文件） | **PASS** 前缀零漂移 |
| 6 | 双侧 config 四键一致 | **PASS** root==data |
| 7 | 功能抽查（N1/E-1/G6a/G6b） | **PASS**（G7 副本库缺失见说明） |
| 8 | git 工作树清单 | **N/A** 环境无 git（见说明） |

---

## 1. 全量 pytest

```
2590 passed, 2 skipped, 110 warnings, 48 subtests passed in 913.00s (0:15:12)
```
- 2 skipped = `test_ai_detect_c.py:59` / `test_multi_factor_c.py:65`（C 编译链路未接入，环境性，历轮一致）。
- 计数 2590 = R6 基线 2550 + G6a 14 + G6b 17 + G7/G3 等新增 ≈ +40，与预期「~2590+」吻合，**0 failed**。
- `gateway/tests/test_router.py` 的既存 conftest 导入问题：本轮全量收集**未出现 error/failed**（summary 仅 2 skipped），未造成回归。
- **PASS**

## 2. DB mode=ro 红线（实算）

| 项 | 实算值 | 期望 | 结果 |
|---|---|---|---|
| integrity_check | ok | ok | PASS |
| 表数量 | 39 | 39 | PASS |
| chat_messages | 24,489 | 24,489 | PASS |
| 蛋卷 0d3d74cd 消息 | 11,608 | 11,608 | PASS |
| 蛋卷 current_affection.total_score | 73.9 | 73.9（G7 未重跑生产） | PASS |
| loyalty 表行数 | 28 | 28 | PASS |
| nontext_annotations 总数 | 80（孤儿已删） | 80 | PASS |
| nontext 孤儿引用 | 0 | 0 | PASS |
| deception 空 person_id | 0 | 0 | PASS |
| affection_events interaction_writeback | 0 | 0 | PASS |
| recalc id=62 | before=68.0 / after=73.9 | 在位 | PASS |
| affection_stage_log | 3 行（id7 demo 4→5@52 / id11 demo 5→6@63 / id13 蛋卷 6→7@73.9） | 3 行 | PASS |
| stage_log 唯一索引 | `idx_stage_log_person_stage` unique=1 | 在位 | PASS |
| affection_snapshots | 15 行，**全部 19 键**（non_19key=[]）；蛋卷 id=29 / 2026-11-03 / 73.9 | 15 全 19 键 | PASS |
| financial_reports limit≤0 残留 | 0 | 0 | PASS |
| 蛋卷 occupation / birthday / user_birthday | 学生（专升本在读）/ 10月（具体日期未提及）/ 10月5号 | 非空 | PASS |

## 3. R7 改后文件 SHA256（实算 MATCH）

34 项改后文件全串与 fix md 逐一比对，**全部 MATCH=True**：
- G1：game_system=`6B3DDD21…1D826`、main_window=`AF786584…217F3`、service_facade=`1A0DC824…1146D`（G6b 末次写值）。
- G2：tray=`3972E789…1E6852`、settings_dialog=`3E5610D1…5A7EF3`（G6b 末次写值）。
- G3：chat_importer 实算 `18FBBD1ACA1F…376E27C838DDC1E33744C`（前缀 `18FBBD1A` + 后缀 `3744C` 与 md 一致）。
- G4：scripts 10 文件（_free_pool_snapshot / _inspect_state_db / _wire_openrouter / check_c1c18_status / clean_training_data / cybergf_sd_batch_gen / migrate_xml_garbage / smoke_five_modules / verify_night_shift / write_bugfix_report）全串 MATCH。
- G5：loveai.db=`44414FF5…21D3038`。
- G6a：script_library / next_step_predictor / calibration_runner / chat_assist / user_ability / cold_start(新) / desktop-pet app.js / test_r7_g6a_frontend_features(新) / test_script_library 全串 MATCH。
- G6b：r7_safety_privacy(新) / test_r7_safety_privacy(新) 全串 MATCH。
- G6c：free_model_router / evidence_engine/engine / bridges/events / bridges/\_\_init\_\_ / bridges/gateway_route_bridge(新) / bridges/psy_risk_bridge(新) / deception_detector 全串 MATCH。
- **G7 affection_engine**：无独立 fix md，实算 `63A2F23F6D5E…4146BEE7`（R6=`F7BF3364…` 已被 G7 改）；其 `.bak_20261103_r7_affphil` 实算前缀=`F7BF33643379AAB1…`，与 R6 改后值一致，改前链闭合。
- **PASS（34/34 + 2 个无 md 文件实算已记录）**

## 4. R7 .bak 改前备份（全串 MATCH）

11 个 `.bak_20261103_r7_*` 实算全部 MATCH fix md 记录的改前值：game_system.bak_r7_stage（=R6 4FB4B172）、main_window.bak_r7_stageui、service_facade.bak_r7_loysrc（=R1 453E6D00）、settings_dialog.bak_r7（=R1 530F3D4C）、tray.bak_r7、loveai.db.bak_r7_nontext（=R6 CA3BC3D7）、free_model_router.bak_r7、evidence_engine/engine.bak_r7、bridges/events.bak_r7、bridges/\_\_init\_\_.bak_r7、deception_detector.bak_r7（=R1 1747586C）。
- **PASS（11/11）**

## 5. R1–R6 冻结回归（本轮未动，前缀零漂移）

| 文件 | 实算前缀 | 基线 | 结果 |
|---|---|---|---|
| app/application.py | 6CE22F7D | 6CE22F7D | PASS |
| services/dual_track.py | 5C1651DB | 5C1651DB | PASS |
| models/database.py | 5BA75580 | 5BA75580 | PASS |
| services/financial_analyzer.py | 0AA4B213 | 0AA4B213 | PASS |
| services/persona_analyzer.py | 39E22C5B | 39E22C5B | PASS |
| services/loveai_gpt/python/ocr_franken.py | F62E2B2F | F62E2B2F | PASS |
| services/data_pool.py | AA2739A2 | AA2739A2 | PASS |
| app/widgets/wechat_preview_panel.py | 181AB525 | 181AB525 | PASS |
| services/chat_retention.py | CEBAB776 | CEBAB776 | PASS |
| gateway/app/providers/registry.py | 1223F25E | 1223F25E | PASS |
| services/scam_patterns.py | 6E35D568 | 6E35D568 | PASS |

- 注：service_facade / settings_dialog / main_window / game_system / deception_detector / chat_importer / affection_engine 为 R7 有意改动（非冻结漂移），已按第 3 节核对改后值。
- **PASS（11/11）**

## 6. 双侧 config 四键一致

```
ROOT config.json = {first_run:False, onboarding_done:True, wechat.monitor_enabled:False, wechat.vision_monitor_enabled:False}
DATA config.json = {first_run:False, onboarding_done:True, wechat.monitor_enabled:False, wechat.vision_monitor_enabled:False}
equal = True
```
- 微信两开关保持 false/false（铁律）。**PASS**

## 7. 功能抽查

| 抽查 | 证据 | 结果 |
|---|---|---|
| N1 阶段（stage=7→热恋） | 源码 `game_system.STAGE_NAMES_V10`（:42-44）index7=`热恋`；`get_dialogue_context()`（:202）注入 `当前关系阶段：{get_relationship_stage_name()}`，对齐 affection_engine INTERVALS | PASS（修复代理临时库 TDD 已证 73.9→"热恋"，源码路径闭合） |
| E-1 忠诚度读源 | `service_facade:1204` 改读 `self._affection_engine.get_loyalty(person_id)`，失败回退 50.0（:1206/1208），不再读已剥离的 scores_json.loyalty | PASS 结构；生产 loyalty 28 行当前均=50.0（dual_track 尚未分化），「≠恒50」由修复代理临时库（loyalty=66.5）TDD 证明 |
| G6a 第6表情 angry | `desktop-pet-electron/renderer/js/app.js:737-740` `case 'angry': character.setExpression('angry')`，不再借 surprised；可达表情=6 | PASS |
| G6b 安全隐私 | `import services.r7_safety_privacy` 干净通过；`prepare_wipe_backup` / `execute_wipe` 受控路径（令牌校验后才删）函数在位 | PASS |
| G7 副本库重跑蛋卷=67.7±1 | `_scratch/_r7g7_copy.db` 在工程内**未找到**（已搜 ROOT 下所有 r7g7*.db） | **未独立复核**（副本库已被清理；G7 改后值以全量 pytest `test_affection_engine`/`test_affection_reasoning` 全绿 + .bak 链闭合为据） |

## 8. git 工作树清单（项 6）

- 验收环境 PATH 无 `git` 命令（`git is not recognized`），无法生成待 commit 工作树清单。该项按任务约定「由组织者 commit 前做」，本轮仅如实标注环境限制，不影响代码/数据验收结论。

---

## 说明 / 未决

1. **G7 affection_engine 无独立 fix md**：以全量 pytest 相关用例全绿 + `.bak_r7_affphil` 链（=R6 F7BF3364）闭合验收；改后哈希实算 `63A2F23F…BEE7` 已记录备查。
2. **G7 副本库 `_r7g7_copy.db` 缺失**：无法独立复核 67.7±1 重跑值；不构成生产红线违规（生产 total 仍=73.9，未重跑生产）。
3. **git 不可用**：工作树清单未生成。

## 结论

R7 共 9 组修复通过只读验收：**pytest 2590/2/0 全绿、DB 红线全命中、34 改后哈希全串 MATCH、11 .bak 全 MATCH、11 冻结文件零漂移、双侧 config 四键一致、4 项功能抽查 PASS**。2 项说明（G7 副本库缺失、git 不可用）均不影响红线与回归结论。蛋卷红线（chat_messages=11,608、total=73.9）保持。
