# R4 修复轮统一验证 — 验收证据报告（只读）

- 日期：2026-11-03（Asia/Shanghai）
- 工程根：`F:\LoveAI_Portable\LoveAI-v2`；venv：`.venv\Scripts\python.exe`
- 主库：`data\loveai.db`（**mode=ro 只读连接**，全程未写 DB/代码、未删文件、未跑 GUI）
- 对照：pytest 基线 2543 passed / 2 skipped；R4 各 fix md 记录的改后 SHA256
- 临时脚本：`work_logs\_r4_verify.py`、`work_logs\_r4_func.py`（仅只读查询/哈希/纯函数直测）

---

## 总览结论

| 大项 | 结论 |
|---|---|
| 1. pytest 全量 | **PASS**（2543 passed / 2 skipped / 0 failed，exit 0） |
| 2. DB 只读抽查 | **PASS**（含 _startup_probe 已 DROP、stage_log id=13 在位） |
| 3. 改后 SHA256（6 文件） | **PASS**（全串 MATCH） |
| 3b. .bak 改前值（4 个） | **PASS**（全串 MATCH） |
| 4. 代码功能抽查 | **PASS**（财务校验透传/兜底、mood confidence=None 不崩） |
| 5. R1/R2/R3 回归冻结（9 文件） | **PASS**（前缀均未变） |

**整体：R4 修复轮全部验证项 PASS，无回归。**

---

## 1. pytest 全量 — PASS

命令：`& ".\.venv\Scripts\python.exe" -m pytest -q`（工程根）

```
2543 passed, 2 skipped, 107 warnings, 48 subtests passed in 699.98s (0:11:39)
PYTEST_EXIT=0
```

- 与基线 `2543 passed / 0 failed` **完全一致**。
- 2 个 SKIPPED 为**环境性**（无 gcc/clang/cl，C 编译链路未接入），非回归。
- 本轮改动的 4 个代码文件（financial_analyzer / chat_importer / mood_service / affection_engine）相关测试全部通过。

---

## 2. DB 只读抽查（mode=ro）— PASS

| 项 | 实算 | 预期 | 判定 |
|---|---|---|---|
| `PRAGMA integrity_check` | `ok` | ok | PASS |
| 表数量 | **39** | 40−1（DROP _startup_probe） | PASS |
| `_startup_probe` 是否存在 | **不存在**（DROP 生效） | 已 DROP | PASS |
| `chat_messages` 总行 | **24,489** | 24,489 | PASS |
| 蛋卷 `0d3d74cd` 消息数 | **11,608**（received 4,190 / sent 7,418） | 11,608 | PASS |
| deception_events 空 person_id | **0** | 0 | PASS |
| loyalty 表行数 | **28** | 28 | PASS |
| current_affection 蛋卷 total_score | **73.9** | 73.9 | PASS |
| affection_events recalc | **id=62，68.0→73.9，stage 6→7** | id=62 在位 | PASS |
| affection_stage_log 蛋卷行 | **id=13，stage_from=6→stage_to=7，score_at=73.9，changed_at=2026-11-02 20:22:30** | id=13（6→7@73.9） | PASS |
| persons 蛋卷 occupation | `学生（专升本在读）` | 非空 | PASS |
| persons 蛋卷 birthday | `10月（具体日期未提及）` | 非空 | PASS |
| persons 蛋卷 user_birthday | `10月5号` | 非空 | PASS |

> 备注：`fix_20261103_r4_db_cleanup.md` §3 记 sent=7,415，实算 sent=7,418 / received=4,190（合计 11,608 红线未动）。以实算为准，总数符合预期，不影响结论。

---

## 3. 改后 SHA256（全串比对）— PASS

| 文件 | 实算 SHA256 | 预期 | 判定 |
|---|---|---|---|
| services/financial_analyzer.py | `0AA4B2137B0BF502E56B41853CAC6E0DA2088A40FDF9E3CB09E10218CEFFD94D` | 同 | MATCH |
| services/chat_importer.py | `F8B017B790B0DEE60E9A5E71BA4F50B95BE16882175C15142BE2B223911F6901` | `F8B017B7…1F6901` | MATCH |
| services/mood_service.py | `720F8D185DCE6F135565F6401A9098D5C1F950FF6D1FFFFE23AEBEF48F9C3082` | `720F8D18…C3082` | MATCH |
| services/affection_engine.py | `9A529EFB1FE107B59CA3CB38B5E20A1237F5B4DA5048E99BABBB445C66F324AE` | `9A529EFB…324AE` | MATCH |
| data/loveai.db | `8F998215D0E9EB53FA321D5031B7EE8CE44061DBE6339A735B19E998BD35747C` | `8f998215…35747c` | MATCH |
| data/persons/0d3d74cd/persona_extraction_full.json | `454F0AA57D74E591E774F0F488D3C7442AAE76019ADF3B44EAEC0DD3FC4698B9` | 同 | MATCH |

### .bak 改前值核对（证明备份=改前、未被污染）— PASS

| 备份 | 实算 = 改前记录 | 判定 |
|---|---|---|
| financial_analyzer.py.bak_20261103_r4_llm_schema | `D77A6E52…594CD50A` | MATCH |
| chat_importer.py.bak_20261103_r4_family_chain | `9C80645E…B4A2186B`（=R3 后值） | MATCH |
| mood_service.py.bak_20261103_r4_mood | `39922BCD…3309867E2` | MATCH |
| affection_engine.py.bak_20261103_r4_audit | `73B49A21…8EB88DB7D`（=R2/R3 后值） | MATCH |

---

## 4. 代码功能抽查（轻量、只读）— PASS

### 4a. financial_analyzer LLM 路径 schema 校验
直测 `FinancialAnalyzer._validate_llm_report()`（`object.__new__` 跳过 __init__，纯校验方法，不触 DB）：

| 输入 | 实算输出 | 判定 |
|---|---|---|
| 合法 `{consumption_level:"mid_high", suggested_amount_limit:5000, stress_index:30}` | 透传 dict：level=`mid_high`、limit=`5000` | PASS（合法透传不变） |
| 归一化 `{level:" HIGH ", limit:"12000"}` | level 归一为 `high`、limit=12000 | PASS |
| 非法 `{level:"unknown", limit:0}` | 返回 **None** → 触发 `_estimate_from_signals()` 兜底 | PASS |
| 非法 `{level:"mid", limit:-500}` | None | PASS |
| 非法 `{level:"mid", limit:NaN}` | None | PASS |
| 非法 `{level:"mid", limit:99999999 (>1e6)}` | None | PASS |
| 非法 `{level:"高"(中文), limit:5000}` | None | PASS |

兜底"limit>500 且非 inf"佐证（源码）：
- `financial_analyzer.py:632`：`suggested_limit = max(500, suggested_limit)  # 保底500元` → 兜底 limit≥500。
- `:145-153`：LLM 校验返回 None → warning → 落 `_estimate_from_signals()` 兜底分支。
- `:248`：`if limit<=0: ratio=float("inf")` 恒判 dangerous 的旧路径，现已被"LLM 非法即 None + 兜底 max(500)"杜绝，ratio 不再为 inf。

### 4b. mood_service confidence=None 不抛 TypeError
- 源码 `:321`：`置信度：{int((current.get('confidence') or 0) * 100)}%`（守护在位）。
- 实算表达式：`confidence=None → 置信度：0%`；`0.85 → 85%`；`0 → 0%`，**均无 TypeError**。PASS。

---

## 5. R1/R2/R3 回归冻结（前缀对照，应未变）— PASS

| 文件 | 实算前缀 | 记录前缀 | 判定 |
|---|---|---|---|
| app/application.py | `6CE22F7DB9B6…0401F2DF2` | 6CE22F7D | MATCH |
| app/widgets/settings_dialog.py | `530F3D4C63CD…950820A3` | 530F3D4C | MATCH |
| app/service_facade.py | `453E6D007846…AFAA0124` | 453E6D00 | MATCH |
| services/game_system.py | `CD02A9F7FA29…263B12EB62C52020` | CD02A9F7 | MATCH |
| services/dual_track.py | `5C1651DB2B7F…404E299A499B7C480` | 5C1651DB | MATCH |
| services/chat_retention.py | `1D786B1F1980…ADE71001E6` | 1D786B1F | MATCH |
| services/deception_detector.py | `1747586CA31F…C708A286E9D` | 1747586C | MATCH |
| models/database.py | `5BA7558080CA…BBE48B1CCA0EDBC4C176` | 5BA75580 | MATCH |
| services/persona_analyzer.py | `408F4DE0C62B…77C88C2BE9764B2AB6B` | 408F4DE0 | MATCH |

> `services/affection_engine.py` 本轮**有意改动**（R4-W5#6 stage_log），已在第 3 节按新值 9A529EFB 核对 MATCH，不在冻结列表内。

---

## 6. 约束遵守确认
- 全程 DB `mode=ro` 只读；未写/DELETE/UPDATE 任何数据。
- 未修改工程源代码；`.bak` 仅读取核对。功能抽查仅调用纯校验方法与表达式，不触 DB 写。
- 未删除文件；未跑 GUI。
- 唯一测试命令为 `pytest -q`。

## 7. 交付物
- 本报告：`work_logs\acceptance_evidence_20261103_r4.md`
- 原始实算输出：`work_logs\_r4_verify_out.txt`、`work_logs\_r4_func_out.txt`、pytest 日志 `work_logs\_r4_pytest.log`
- 临时脚本：`work_logs\_r4_verify.py`、`work_logs\_r4_func.py`
