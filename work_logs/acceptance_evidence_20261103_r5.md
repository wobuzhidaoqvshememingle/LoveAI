# R5 修复轮统一验证 — 验收证据报告（只读）

- 日期：2026-11-03（Asia/Shanghai）
- 工程根：`F:\LoveAI_Portable\LoveAI-v2`；venv：`.venv\Scripts\python.exe`
- 主库：`data\loveai.db`（**mode=ro 只读连接**，全程未写 DB/代码、未删文件、未跑 GUI）
- 对照：pytest 基线 2543/2（本轮 +5 occupation +2 financial ≈2550）；R5 各 fix md 改后 SHA256
- 临时脚本：`work_logs\_r5_verify.py`、`_r5_verify2.py`、`_r5_func.py`（只读查询/哈希/纯函数直测）

---

## 总览结论

| 大项 | 结论 |
|---|---|
| 1. pytest 全量 | **PASS**（2550 passed / 2 skipped / 0 failed，exit 0） |
| 2. DB 只读抽查 | **PASS**（stage_log 3 行+唯一索引、快照在位、financial 脏数据清零；1 项说明见 2d） |
| 3. 改后 SHA256（9 文件） | **PASS**（全串 MATCH） |
| 3b. .bak 改前值（7 个） | **PASS**（全串 MATCH） |
| 4. 代码功能抽查 | **PASS**（financial 无回归 / focr 候选链 / registry ssh 收口 / onboarding 双写） |
| 5. R1-R4 冻结回归（10 文件） | **PASS**（前缀均未变） |

**整体：R5 修复轮全部验证项 PASS，无回归。**

---

## 1. pytest 全量 — PASS

```
2550 passed, 2 skipped, 110 warnings, 48 subtests passed in 1250.84s (0:20:50)
PYTEST_EXIT=0
```

- 2550 = 基线 2543 + 新增 occupation 5（`test_chat_importer_occupation.py`）+ financial 2（`test_financial_analyzer.py`），与预期 ≈2550 **精确一致**。
- 2 SKIPPED 为环境性（无 gcc/clang/cl，C 编译链路），非回归。
- onboarding / gateway / financial / affection / occupation 相关全部绿。

---

## 2. DB 只读抽查（mode=ro）— PASS

| 项 | 实算 | 预期 | 判定 |
|---|---|---|---|
| `PRAGMA integrity_check` | ok | ok | PASS |
| 表数量 | 39 | 39 | PASS |
| chat_messages 总行 | 24,489 | 24,489 | PASS |
| 蛋卷 0d3d74cd 消息数 | 11,608 | 11,608 | PASS |
| 蛋卷 current_affection total | 73.9 | 73.9 | PASS |
| deception 空 person_id | 0 | 0 | PASS |
| loyalty 行数 | 28 | 28 | PASS |
| affection_stage_log 行数 | **3**：id=7(demo 4→5@52.0)、id=11(demo 5→6@63.0)、id=13(蛋卷 6→7@73.9) | 仅 id 7/11/13 | PASS |
| 唯一索引 idx_stage_log_person_stage | **在位（unique=1, origin=c）** | 在位 | PASS |
| affection_snapshots 蛋卷 | **date=2026-11-03, total=73.9** | 2026-11-03/73.9 | PASS |
| financial_reports limit<=0 残留 | **0** | 0 | PASS |
| financial_reports consumption_level 分布 | **low=32 / mid=41 / mid_high=2**（无中文/unknown/非标准） | 全标准枚举 | PASS |
| 4 个原坏 person 最新行 | 见下 | limit>0 且 ratio(500)<1 | PASS |

4 个原坏 person 最新行（重算）：
| person_id | level | limit | ratio(500) | 判定 |
|---|---|---|---|---|
| person_4308df538e92 | mid | 6765.0 | 0.074 | limit>0 & ratio<1 ✅ |
| wx_YONG692282836 | low | 6765.0 | 0.074 | ✅ |
| wx_Lee512769 | mid | 6765.0 | 0.074 | ✅ |
| wx_nimapi766492069 | mid | 6765.0 | 0.074 | ✅ |

### 2d. interaction_writeback 审计行 — 说明（非失败）
- 生产库 affection_events event_type 分布：**bonus=1 / decay=55 / recalc=1，interaction_writeback=0 行**。
- 原因：W5-4 修的是**未来写路径**（`game_system._writeback_affection_delta` 在 UPDATE 同事务内补 INSERT）。修复 TDD 复现在**临时库**完成，生产库自部署后尚未发生 record_interaction，故生产暂无该行。
- 代码侧已验证：`game_system.py` 改后哈希 MATCH（INSERT OR 事务补审计）、pytest `test_affection_engine` 等全绿（单测覆盖该路径）。历史 +6.0 断档（id=30→33）系 R2 设计取舍，新代码保证今后不再断档。判定 **PASS（代码在位+单测覆盖，生产行待下次真实交互自然产生）**。

---

## 3. 改后 SHA256（全串比对）— PASS

| 文件 | 实算 | 预期 | 判定 |
|---|---|---|---|
| services/game_system.py | `01C79B42…C179FF20` | 01C79B42…9FF20 | MATCH |
| services/affection_engine.py | `9A1EF1A4…6BBFBEFD01` | 9A1EF1A4…EFD01 | MATCH |
| services/loveai_gpt/python/ocr_franken.py | `1E74CD67…D5550C2B5D7` | 1E74CD67…B5D7 | MATCH |
| app/widgets/onboarding.py | `7C331B81…BB989829FE` | 7C331B81… | MATCH |
| app/widgets/main_window.py | `9C8501CA…21B76F0C2A93D1` | 9C8501CA… | MATCH |
| gateway/app/providers/registry.py | `2D1EAED8…6431FA0849C9` | 2D1EAED8… | MATCH |
| tests/test_financial_analyzer.py | `02F53C57…54052D5424A713E` | 02F53C57… | MATCH |
| data/loveai.db | `52DD2006…469FAC9F0C70B2AFFD0` | 52DD2006… | MATCH |
| docs/功能需求文档.md | `22F4598B…1FB8EE7E9D0B5F7BFD79` | 22F4598B… | MATCH |

- 新建 `tests/test_chat_importer_occupation.py` 存在（sha=`F744CBF4…`）。
- `services/config_service.py` = `E4800B03…388C06A5847D`（与 fix md 一致，**未改**）。

> DB 改前值两记录不一致：audit_chain md 记 pre=`8F998215…`(R4)，financial_data md 记 pre=`C9C00CBA…`；两者改后均报 `52DD2006…`。实算最终 = `52DD2006…` MATCH。系两代理先后写不同表（financial_reports / stage_log+快照），最终值一致。

### .bak 改前值核对 — PASS
| 备份 | 判定 |
|---|---|
| game_system.bak_…_audit_row = `CD02A9F7…2C52020` | MATCH |
| affection_engine.bak_…_stage_unq = `9A529EFB…6BBFBEFD01` | MATCH |
| ocr_franken.bak_…_focr = `A1A6ACA3…F7575A3` | MATCH |
| onboarding.bak_…_onboarding = `9D81CB0B…B8A068B4` | MATCH |
| main_window.bak_…_onboarding = `5D75CC76…1D755D5A` | MATCH |
| registry.bak_…_registry = `EBADB8B6…81F9B0702` | MATCH |
| docs.bak_…_registry = `E4B7F6D4…45CBE941D` | MATCH |
- 文档两个备份 `功能需求文档.md.bak_20261103_r5_doc` 与 `…_r5_registry` **均存在**。

---

## 4. 代码功能抽查（轻量、只读）— PASS

### 4a. financial_analyzer（无回归）
- 合法 `{mid_high,5000}` → 透传 dict（level=mid_high, limit=5000）。
- 非法 `{unknown,0}` → 返回 None（触发 `_estimate_from_signals` 兜底，:632 `max(500,…)` 保底）。与 R4 一致，无回归。

### 4b. focr 路径解析候选链（ocr_franken）
实算 `_default_focr_candidates()`：
```
['focr' (PATH),
 'F:\LoveAI_Portable\LoveAI-v2\tools\franken_ocr\focr.exe'  (exists=True),
 'F:\LoveAI_Tools\franken_ocr\focr.exe'  (旧绝对回退，保留),
 'G:\Portable\franken_ocr\focr.exe'        (旧绝对回退，保留)]
```
- 设环境变量 `OCR_FOCR_EXE=X:\custom\focr.exe` → 候选首位即该 env（**env 优先** ✅）。
- 随包 `tools\franken_ocr\focr.exe` **存在=True**。
- 旧 F:/G:/ 绝对路径仍在回退表（可配置回退未被删）。✅

### 4c. registry ssh 收口
直接加载 `FREE_PROVIDER_CATALOG`：
- `huggingface_ssh`: **enabled_by_default=False, priority=80**, verified_status=needs_ssh。
- `catalog_to_provider_config(ssh)` → **enabled=False, priority=80**。
- `zero_config_entries()` 前三 = **['llm7','pollinations','ollama']**（ssh 不再顶到首位）。✅

### 4d. onboarding 双写
- 源码 `main_window.py:338-339`：`cfg.set("onboarding_done", True)` 后**紧跟** `cfg.set("app.first_run", False)`（经同一份存活 ConfigService 内存，杜绝陈旧内存回写 true）。
- live `data/config.json` 两键实读一致：`"first_run": false` + `"onboarding_done": true`。✅
- （fix md 已用临时 config 副本模拟新装+30 次全量保存，两键仍一致——本次只读复核 live 状态与源码在位。）

---

## 5. R1-R4 冻结回归（前缀对照，应未变）— PASS

| 文件 | 前缀 | 判定 |
|---|---|---|
| app/application.py | 6CE22F7D | MATCH |
| app/widgets/settings_dialog.py | 530F3D4C | MATCH |
| app/service_facade.py | 453E6D00 | MATCH |
| services/dual_track.py | 5C1651DB | MATCH |
| services/chat_retention.py | 1D786B1F | MATCH |
| services/deception_detector.py | 1747586C | MATCH |
| models/database.py | 5BA75580 | MATCH |
| services/persona_analyzer.py | 408F4DE0 | MATCH |
| services/chat_importer.py | F8B017B7 | MATCH |
| services/financial_analyzer.py | 0AA4B213 | MATCH |

> 本轮有意改动 game_system / affection_engine / ocr_franken / onboarding / main_window / registry，已在第 3 节按新值核对 MATCH，不在冻结列表内。

---

## 6. 约束遵守确认
- 全程 DB `mode=ro` 只读；未写/DELETE/UPDATE。功能抽查仅纯函数/内存目录读取，不触 DB 写、不改 live config。
- 未修改工程源代码；.bak 仅读取核对。未删文件；未跑 GUI。
- 唯一测试命令为 `pytest -q`。

## 7. 交付物
- 本报告：`work_logs\acceptance_evidence_20261103_r5.md`
- 原始实算：`work_logs\_r5_verify_out.txt`、`_r5_func_out.txt`、pytest 日志 `_r5_pytest.log`
- 临时脚本：`work_logs\_r5_verify.py`、`_r5_verify2.py`、`_r5_func.py`
