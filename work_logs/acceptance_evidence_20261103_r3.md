# R3 修复轮统一验证 — 验收证据报告（只读）

- 日期：2026-11-03（Asia/Shanghai）
- 工程根：`F:\LoveAI_Portable\LoveAI-v2`；venv：`.venv\Scripts\python.exe`
- 主库：`data\loveai.db`（**mode=ro 只读连接**，全程未写 DB/代码/未删文件/未跑 GUI）
- 对照基线：R2 = 2543 passed / 0 failed；各 fix md 记录的改后 SHA256
- 临时脚本：`work_logs\_r3_verify_db.py`、`work_logs\_r3_verify_bak_diff.py`（仅只读查询/哈希）

---

## 总览结论

| 大项 | 结论 |
|---|---|
| 1. pytest 全量 | **PASS**（2543 passed / 2 skipped / 0 failed，exit 0） |
| 2. DB 只读抽查 | **PASS**（含 1 处需说明：affection_events 总行=57，见 2d） |
| 3. SHA256 核对 | **PASS**（7 个点名文件全 MATCH；loveai_gpt 抽 9 个前后缀 MATCH；.bak 抽 9 个改前值 MATCH） |
| 4. loveai_gpt 批量改动抽查 | **PASS**（6 文件 diff 仅 PROJ/ROOT 推导行；保留项未误改；workflow JSON 合法） |
| 5. R1/R2 回归哈希 | **PASS**（6 文件前缀均未变） |

**整体：R3 修复轮全部验证项 PASS，无回归。**

---

## 1. pytest 全量复跑 — PASS

命令：`& ".\.venv\Scripts\python.exe" -m pytest -q`（工程根）

```
2543 passed, 2 skipped, 107 warnings, 48 subtests passed in 1069.39s (0:17:49)
PYTEST_EXIT=0
```

- 与 R2 基线 `2543 passed / 0 failed` **完全一致**。
- 2 个 SKIPPED 均为**环境性**（非回归）：
  - `tests/test_ai_detect_c.py:59`：C 编译链路未接入（无 gcc/clang/cl）
  - `tests/test_multi_factor_c.py:65`：C 编译链路未接入（无 gcc/clang/cl）
- 本轮改动文件（chat_retention / deception_detector / chat_importer / persona_analyzer / database）相关用例全部通过，无失败、无回归。

---

## 2. DB 只读抽查（mode=ro）— PASS

连接：`sqlite3.connect("file:.../data/loveai.db?mode=ro", uri=True)`

### 2a. 完整性与消息计数 — PASS
| 项 | 实算 | 预期 | 判定 |
|---|---|---|---|
| `PRAGMA integrity_check` | `ok` | ok | PASS |
| `chat_messages` 总行 | **24,489** | 24,489 | PASS |
| 蛋卷 `0d3d74cd` 消息数 | **11,608** | 11,608 | PASS |
| └ direction=received | **4,190** | 4,190 | PASS |
| └ direction=sent | **7,418** | 7,418 | PASS |

### 2b. deception_events — PASS
| 项 | 实算 | 预期 | 判定 |
|---|---|---|---|
| 总行数 | **5,574** | 5,574 | PASS |
| 空 person_id（`IS NULL OR =''`） | **0** | 0 | PASS |
| 抽样非空行 | id=95/100/138, person_id=0d3d74cd, event_type=interest_reaction | 非空 | PASS |

### 2c. current_affection / loyalty — PASS
| 项 | 实算 | 预期 | 判定 |
|---|---|---|---|
| current_affection 行数 | 28 | 28 | PASS |
| scores_json 仍含 `loyalty` 键的行 | **0** | 0 | PASS |
| 蛋卷 scores_json 键数 | **19** | ~19 | PASS |
| 蛋卷 scores_json 含 loyalty 键 | False | False | PASS |
| 蛋卷 total_score | **73.9** | 73.9 | PASS |
| 蛋卷 persons.relationship_stage | **7** | 7 | PASS |
| loyalty 表行数 | **28** | 28 | PASS |
| current_affection↔loyalty 缺漏（ca 有 loyalty 无） | **0** | 0 | PASS |
| current_affection↔loyalty 多余（loyalty 有 ca 无） | **0** | 0 | PASS |

蛋卷 19 键清单（无 loyalty）：physical_attraction, chat_resonance, humor, thoughtfulness, trust, respect, common_interest, emotional_value, future_alignment, family, spending, lifestyle, independence, security, growth, romance, emotional_stability, intimacy, health。
蛋卷 loyalty 行：score=50.0, source=migrate_r2, updated_at=2026-11-02 19:36:28（原样未动）。

### 2d. affection_events recalc — PASS（总行数说明见下）
| 项 | 实算 | 预期 | 判定 |
|---|---|---|---|
| 蛋卷 recalc 事件 | **存在，id=62** | id=62 | PASS |
| └ total_before → total_after | **68.0 → 73.9**（delta=5.9） | 68.0/73.9 | PASS |
| └ stage_before → stage_after | **6 → 7** | — | PASS |
| └ reason | `历史重算：11608条消息（主动示好167/付出11/傲娇2）` | — | PASS |
| 蛋卷 MAX(id) | **62** | 62 | PASS |
| affection_events 总行数 | **57** | 见说明 | 说明 |

> **说明（非失败）**：任务清单写"总行数=62 或以上"，实算总行=**57**、MAX(id)=**62**。原因与 fix md 完全自洽：R3-5 僵尸账号清理删除了该 pid 的 **5 行 affection_events**（`fix_20261103_r3_data_cleanup.md` §3），而 recalc 新增 1 行（max id 61→62）。62（最大 id）− 5（已删僵尸行）= **57**（现存活行）。核心要求"蛋卷含 recalc 事件 id=62、before=68.0/after=73.9"已精确命中，判定 PASS。

### 2e. 僵尸账号 `wx_brandprivatemsg@hardcode` 残留 — PASS
| 表 | 残留行数 | 判定 |
|---|---|---|
| persons | 0 | PASS |
| chat_messages | 0 | PASS |
| current_affection | 0 | PASS |
| financial_reports | 0 | PASS |
| affection_events | 0 | PASS |
| loyalty | 0 | PASS |

### 2f. 表数量 — PASS
- `sqlite_master` type=table 计数 = **40**（原 39 + loyalty）。PASS。
- 表清单含 `loyalty`。

### 2g. 蛋卷 persons 行字段 — PASS
| 字段 | 实算 | 预期 | 判定 |
|---|---|---|---|
| occupation | `学生（专升本在读）` | 学生（专升本在读） | PASS |
| birthday | `10月（具体日期未提及）` | 10月（具体日期未提及） | PASS |
| user_birthday | `10月5号` | 10月5号 | PASS |
| soul_path | `persons\0d3d74cd\SOUL.md` | 相对路径 | PASS |
| personality_path | `persons\0d3d74cd\personality.json` | 相对路径 | PASS |
| is_active | 1 | — | — |

---

## 3. SHA256 核对 — PASS

### 3a. 本轮点名改后文件（全串比对）
| 文件 | 实算 SHA256 | 预期 | 判定 |
|---|---|---|---|
| services/chat_retention.py | `1D786B1F1980C7193BE111D4E89FD75486070EA88BDA7B6F49106FADE71001E6` | 同 | MATCH |
| services/deception_detector.py | `1747586CA31F9ED0FB4EA3D063DF521E6FDD2D4D1F49BA80D203DC708A286E9D` | 同 | MATCH |
| services/chat_importer.py | `9C80645E5E49912EB34CCD246312011C3D9E7AA2B6C48192E7E9A800B4A2186B` | 同 | MATCH |
| models/database.py | `5BA7558080CADDBE4597D726FE6BA1CA7A2E676616C8BBE48B1CCA0EDBC4C176` | 同 | MATCH |
| services/persona_analyzer.py | `408F4DE0C62B15B373A2AB4FA56C78CDEF38DE9BF585077C88C2BE9764B2AB6B` | 同 | MATCH |
| data/loveai.db | `9E6DDF17509C8EF27A09AA458ED5E292C11B8AB18833AD2532AEA607C20A3B7F` | `9e6ddf17…3b7f` | MATCH |
| data/config.json | `11C5DD42C94465845D5A698DD51557EB0C5BC07A5977C5C581755002ACBE1824` | `11c5dd42…1824` | MATCH |

config.json 直接抽查：`"first_run": false`、`"onboarding_done": true`（与改后状态一致）。

### 3b. loveai_gpt 批量改后文件抽查（前缀+后缀比对，md 仅记录前后缀）
| 文件 | 实算（前后缀） | 判定 |
|---|---|---|
| c/auto_compare.py | `1CE3B8B6…7E12A57` | MATCH |
| python/analyze_corpus.py | `59B28AEB…EDA8315` | MATCH |
| python/_verify_franken_fallback.py | `C579C0F9…11C007FF` | MATCH |
| pipelines/daily_retrain_workflow.json | `1444ACEE…EE90438E5` | MATCH |
| data/_inspect_tok.py | `1230C37A…DF5BD1C6E` | MATCH |
| python/vector_memory.py | `D236B682…291196C1A6` | MATCH |
| python/teacher_generate.py | `7861312D…07A8E6D660` | MATCH |
| python/ocr_franken.py | `A1A6ACA3…01F7575A3` | MATCH |
| python/wechat_db_export.py | `490962D1…EEF9DA5E` | MATCH |

### 3c. .bak 改前值核对（证明备份=改前、未被污染）
| 备份 | 实算 = 改前记录 | 判定 |
|---|---|---|
| chat_retention.py.bak_20261103_r3_ts_sep | `F594C1F0…806234B` | MATCH |
| deception_detector.py.bak_20261103_r3_enum | `2DA4B320…006F0567E` | MATCH |
| chat_importer.py.bak_20261103_r3_family | `23BCF498…A4F7E84EA7` | MATCH |
| chat_importer.py.bak_20261103_r4_nickts | `E257DB24…4575151AA7` | MATCH |
| database.py.bak_20261103_r3_busy_timeout | `8E7C1268…BB1C7E2ECA` | MATCH |
| persona_analyzer.py.bak_20261103_r3_6layer | `207EA0E5…94E43883E` | MATCH |
| loveai_gpt c/auto_compare.py.bak_…_paths | `A5022E03…EDBA3D8A` | MATCH |
| loveai_gpt python/analyze_corpus.py.bak_…_paths | `3A70571F…22E86ED45` | MATCH |
| loveai_gpt pipelines/workflow.json.bak_…_paths | `39BA6495…EC3EBB912B68` | MATCH |

loveai_gpt 目录内 `.bak_20261103_r3*` 备份共 **39** 个。

---

## 4. loveai_gpt 批量改动抽查 — PASS

### 4a. diff 抽查（.bak vs 当前，6 文件）
所有改动均为 `PROJ/ROOT/PROJECT_ROOT = Path(__file__).resolve().parents[3]` 定义行或下游路径拼接，无业务逻辑改动：

- **c/auto_compare.py**：删 `C_DIR/DATA_DIR/DEFAULT_WEIGHTS` 绝对 F:\ 字面量 → `PROJECT_ROOT=Path(__file__).resolve().parents[3]`、`C_DIR=本文件目录`、`DATA_DIR=PROJECT_ROOT/"data"`、weights 由 PROJECT_ROOT 拼接。
- **python/analyze_corpus.py**：`DATA/OUT_LABELS/OUT_PHRASES` 三绝对路径 → `PROJECT_ROOT` 拼接。
- **python/_verify_franken_fallback.py**：新增 `from pathlib import Path`；`PYDIR/PNG` 绝对路径 → `parents[3]` 推导。
- **python/vector_memory.py**：`HF_HOME`、`DB_PATH`、`db.load_extension(vec0.dll)` 三处绝对路径 → `_PROJECT_ROOT` 拼接。
- **python/teacher_generate.py**：`GGUF/SEED_FILE/OUT_FILE` 三绝对路径 → `_PROJECT_ROOT` 拼接（行内注释"从现有数据抽 seed"保留）。
- **python/ocr_franken.py**：项目内 `focr.exe`、`DEFAULT_FOCR_MODEL_DIR` → `parents[3]` 推导；**外部 `F:\LoveAI_Tools\franken_ocr\focr.exe` 候选路径原样保留**。

### 4b. 保留项未被误改 — PASS
- ocr_franken.py 内 `F:\LoveAI_Tools`、`G:\Portable` 仍存在（grep 命中 True）。
- wechat_db_export.py 内 `F:\WeChat Files`、`F:\xwechat_files` 仍存在（grep 命中 True）。
- 全 loveai_gpt 递归（排除 .bak）残留功能性 `F:\LoveAI_Portable\LoveAI-v2` 字面量**仅 1 处**：`python/train_d512_l8_cont.py:7`，且为 **docstring 注释行**（`- 日志：F:\...\_train_d512_cont.log`），正是 fix md §2c 明确"刻意不改"项。无任何功能性硬编码残留。
- 旧死前缀 `C:\Users\87433\Doubao\chats\...new-chat-28` 命中 **0** 文件。

### 4c. workflow JSON — PASS
- `json.load` 解析 OK（顶层 keys：name/nodes/connections/active/settings/pinData/versionId）。
- 旧前缀 `new-chat-28` **已不存在**；新根 `F:\LoveAI_Portable\LoveAI-v2` 已写入 4 处命令行（:26/:40/:54/:68）。
- 如实标注（沿用 fix md）：step1/2/3 指向的 `crawl_love_content.py`/`clean_and_append.py`/`c\train.exe` 在 portable 布局下不存在，workflow 仍 `active:false`——属脚本归位的独立后续问题，非本轮"硬编码路径"修复范围。

---

## 5. R1/R2 回归哈希对照 — PASS（均未被本轮改动）
| 文件 | 实算前缀 | 记录前缀 | 判定 |
|---|---|---|---|
| app/application.py | `6CE22F7DB9B6…0401F2DF2` | 6CE22F7D | MATCH（R1 后未动） |
| app/widgets/settings_dialog.py | `530F3D4C63CD…950820A3` | 530F3D4C | MATCH（R1 后未动） |
| app/service_facade.py | `453E6D007846…AFAA0124` | 453E6D00 | MATCH（R2 后未动） |
| services/game_system.py | `CD02A9F7FA29…263B12EB62C52020` | CD02A9F7 | MATCH（R2 后未动） |
| services/dual_track.py | `5C1651DB2B7F…404E299A499B7C480` | 5C1651DB | MATCH（R2 后未动） |
| services/affection_engine.py | `73B49A217483…25D357EB88DB7D` | 73B49A21 | MATCH（R2 后未动） |

R3 recalc 为调用 `recalculate_from_history()` 函数、未改 affection_engine.py 代码——哈希未变，符合预期。

---

## 6. 约束遵守确认
- 全程 DB 以 `mode=ro` 只读连接；未执行任何写/DELETE/UPDATE。
- 未修改任何工程源代码；`.bak` 文件仅读取核对。
- 未删除任何文件；未跑 GUI。
- 唯一执行的测试命令为 `pytest -q`；临时脚本仅做只读查询与哈希。
- 本报告及两个 `_r3_verify_*.py` 脚本为本次验收新增的工作区留痕。

## 7. 交付物
- 本报告：`work_logs\acceptance_evidence_20261103_r3.md`
- 原始实算输出：`work_logs\_r3_verify_out.txt`、`work_logs\_r3_verify2_out.txt`、pytest 日志 `work_logs\_r3_pytest.log`
