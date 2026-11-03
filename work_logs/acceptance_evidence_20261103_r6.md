# R6 只读验收报告（acceptance_evidence_20261103_r6.md）

- 日期：2026-11-03
- 工程根：`F:\LoveAI_Portable\LoveAI-v2`
- venv：`.venv\Scripts\python.exe`；主库 `data\loveai.db`（`mode=ro` 只读连接，未写 DB/代码、未删文件、未跑 GUI）
- 验收脚本：`work_logs\_r6_verify.py`（DB+哈希+config，输出 `_r6_verify_out.txt`）、`work_logs\_r6_func.py`（功能抽查，输出 `_r6_func_out.txt`）
- 本轮改动：12 项（自主勘察 4 + 第7轮清单 8），覆盖 persona_analyzer / affection_engine / game_system / ocr_franken / data_pool / wechat_preview_panel / chat_retention / registry / scam_patterns / loveai.db / 根 config.json

---

## 总览：全部 PASS

| # | 验收项 | 结果 |
|---|---|---|
| 1 | 全量 pytest | **PASS** 2550 passed / 2 skipped / 0 failed |
| 2 | DB mode=ro 抽查 | **PASS** 全部红线命中 |
| 3 | R6 改后文件 SHA256（11 个） | **PASS** 全串 MATCH |
| 4 | R6 .bak 改前备份（12 个） | **PASS** 全串 MATCH |
| 5 | R1–R5 冻结文件回归（8 个前缀） | **PASS** 全未变 |
| 6 | 双侧 config 四键一致性 | **PASS** root==data |
| 7 | 功能抽查（persona窗口/focr/registry/双写隔离/retention） | **PASS** |

---

## 1. 全量 pytest

```
2550 passed, 2 skipped, 110 warnings, 48 subtests passed in 882.79s (0:14:42)
```
- 2 skipped = `test_ai_detect_c.py:59` / `test_multi_factor_c.py:65`（C 编译链路未接入，环境性，与历轮一致）。
- 0 failed。计数与 R5 基线 2550/2 持平——R6 未新增测试文件，各组改动由既有单测覆盖（fix md 各组已跑子集：retention/data_pool/deception 39 passed 等）。
- **PASS**

## 2. DB mode=ro 抽查（证据实算）

| 项 | 实算值 | 期望 | 结果 |
|---|---|---|---|
| integrity_check | ok | ok | PASS |
| 表数量 | 39 | 39 | PASS |
| chat_messages | 24,489 | 24,489 | PASS |
| 蛋卷 0d3d74cd 消息 | 11,608 | 11,608 | PASS |
| 蛋卷 current_affection.total_score | 73.9 | 73.9 | PASS |
| deception_events 空 person_id | 0 | 0 | PASS |
| loyalty 表行数 | 28 | 28 | PASS |
| affection_events recalc id=62 | before=68.0 / after=73.9 | 在位 | PASS |
| affection_events **interaction_writeback 行** | **0** | 0（双写隔离后路径移除） | PASS |
| affection_events event_type 分布 | bonus=1 / decay=55 / recalc=1 | — | PASS（R5 的 interaction_writeback 审计行随之闭环） |
| affection_stage_log | 恰 3 行：id7 demo 4→5@52 / id11 demo 5→6@63 / id13 蛋卷 6→7@73.9 | 3 行 | PASS |
| stage_log 唯一索引 | `idx_stage_log_person_stage` unique=1 | 在位 | PASS |
| affection_snapshots 蛋卷 | 2026-11-03 / 73.9 | 在位 | PASS |
| snapshot scores_json 形状 | 19 键=18 维+health，**无 loyalty**，has_health=True | 18+health 无 loyalty | PASS |
| financial_reports suggested_amount_limit≤0 残留 | 0 | 0 | PASS |
| fr id=63/65 stress_index | 列=88 / JSON=88，一致 | 一致 | PASS |
| fr summary 非字符串行 | 0（id=6、id=61 现为字符串 "0"） | 全字符串 | PASS |
| 4 原坏 person 最新行 limit | 均 6765.0 > 0 | >0 | PASS |
| 蛋卷 persons.occupation | 学生（专升本在读） | 非空 | PASS |
| 蛋卷 persons.birthday | 10月（具体日期未提及） | 非空 | PASS |
| 蛋卷 persons.user_birthday | 10月5号 | 非空 | PASS |

- 4 坏 person：`person_4308df538e92` / `wx_YONG692282836` / `wx_Lee512769` / `wx_nimapi766492069`，最新 limit 全部 6765.0。
- **PASS**

## 3. R6 改后文件 SHA256（全串，实算 MATCH）

| 文件 | 实算 SHA256（前16） | MATCH |
|---|---|---|
| services/persona_analyzer.py | 39E22C5B CF875A98… | PASS |
| services/affection_engine.py | F7BF3364 3379AAB1… | PASS |
| services/game_system.py | 4FB4B172 F2A10ECB… | PASS |
| services/loveai_gpt/python/ocr_franken.py | F62E2B2F 2A488A4C… | PASS |
| services/data_pool.py | AA2739A2 8394A92C… | PASS |
| app/widgets/wechat_preview_panel.py | 181AB525 9D541C17… | PASS |
| services/chat_retention.py | CEBAB776 6C9C8A37… | PASS |
| gateway/app/providers/registry.py | 1223F25E 087A3B1D… | PASS |
| services/scam_patterns.py | 6E35D568 0E343B02… | PASS |
| data/loveai.db | CA3BC3D7 C3F8B161… | PASS |
| 根 config.json（gitignored） | 5CF854F1 9EE111F6… | PASS |

- 全串与 fix md（persona / snapshot_shape / dual_scoring / focr_env / focr_modeldir / config_contract / registry_rest / root_config_scam / financial_residual）逐一比对，11/11 MATCH。

## 4. R6 .bak 改前备份（全串 MATCH）

12 个 .bak 实算全部 MATCH fix md 记录的改前值：
- persona_analyzer.bak_r6_persona=`408F4DE0…2AB6B`
- affection_engine.bak_r6_snapshot=`9A1EF1A4…EFD01`
- game_system.bak_r6_dualscoring=`01C79B42…9FF20`
- ocr_franken.bak_r6_focr_env=`8C972CE4…08FC5`、ocr_franken.bak_r6_focr=`1E74CD67…B5D7`（两个备份均在）
- data_pool.bak_r6_datapool=`281BF20A…953C075`
- wechat_preview_panel.bak_r6_wxpreview=`04936E4B…0E02369`
- chat_retention.bak_r6_retention=`1D786B1F…001E6`（与 R3/R4/R5 基线一致，确认未被前序改动）
- registry.bak_r6_registry=`2D1EAED8…F0849C9`
- scam_patterns.bak_r6_scam=`E6A740C6…516D31518FC`
- config.json.bak_r6_root=`6E1454AE…0976341`
- loveai.db.bak_r6_financial_residual=`52DD2006…B2AFFD0`
- **PASS（12/12）**

## 5. R1–R5 冻结文件回归（本轮未动，前缀 MATCH）

| 文件 | 实算前缀 | 基线前缀 | 结果 |
|---|---|---|---|
| app/application.py | 6CE22F7D… | 6CE22F7D | PASS |
| app/widgets/settings_dialog.py | 530F3D4C… | 530F3D4C | PASS |
| app/service_facade.py | 453E6D00… | 453E6D00 | PASS |
| services/dual_track.py | 5C1651DB… | 5C1651DB | PASS |
| services/deception_detector.py | 1747586C… | 1747586C | PASS |
| models/database.py | 5BA75580… | 5BA75580 | PASS |
| services/chat_importer.py | F8B017B7…1F6901 | F8B017B7 | PASS |
| services/financial_analyzer.py | 0AA4B213…CEFFD94D | 0AA4B213 | PASS |

- 本轮改动清单外文件哈希均未漂移，无误改。**PASS**

## 6. 双侧 config 四键一致性（只读）

```
ROOT config.json   = {app.first_run:False, onboarding_done:True, wechat.monitor_enabled:False, wechat.vision_monitor_enabled:False}
DATA config.json   = {app.first_run:False, onboarding_done:True, wechat.monitor_enabled:False, wechat.vision_monitor_enabled:False}
four_keys_equal = True ; all_consistent = True
```
- 根 `config.json`（gitignored，SHA 5CF854F1…）与 `data/config.json` 四键完全一致；微信两开关保持 false（铁律）。**PASS**

## 7. 功能抽查（轻量，不触生产写）

| 抽查 | 证据 | 结果 |
|---|---|---|
| persona 最新200窗口 | 构造 250 条（旧50标 OLDEST、新50标 NEWEST）调 `build_persona_6layer`：`layers[1].notes` 首位=NEWESTMARKER、OLDESTMARKER 不在结果、`evidence_chars=2749`（≈200 条非250） | PASS（:4624 `sorted(reverse=True)[:200]`；:4629 `^b['"]…\\x` 过滤） |
| focr env 优先 | `object.__new__(FrankenOCR)` 调 `_find_focr`：env 存在即返回 env（即便 PATH 有 focr）；删 env 后回退 PATH `focr` | PASS（:124-127 env>which>候选表） |
| registry 三条 verified_bad | free_llm_com(priority81)/ovhcloud_anon(82)/nvidia_build(83) `enabled_by_default=False, verified=verified_bad`；`zero_config_entries()[:3]=[llm7,pollinations,ollama]` | PASS |
| 双写隔离 | 源码 `game_system._writeback_affection_delta`（:232-249）仅调 `self.load_from_db()`，无 UPDATE current_affection、无 interaction_writeback INSERT；生产 DB interaction_writeback=0 | PASS（与 R5 审计行闭环一致） |
| retention A/B 归一化 | 源码 `chat_retention` A 策略 ROW_NUMBER CTE `ORDER BY REPLACE(created_at,'T',' ')`；fix md 临时副本 T/空格边界 TDD：旧码误留 id=1、修复后正确留 id=2 | PASS |

---

## 结论

R6 共 12 项修复全部通过只读验收：**pytest 2550/2/0、DB 红线全命中、11 改后哈希全串 MATCH、12 .bak 全 MATCH、8 冻结文件零漂移、双侧 config 四键一致、5 项功能抽查全 PASS**。无回归、无误改、无残留。蛋卷红线（chat_messages=11,608、total=73.9）保持。
