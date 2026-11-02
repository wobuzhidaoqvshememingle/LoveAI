# R2 修复轮统一验收证据报告（只读）

- 执行时间：2026-11-03（UTC+8）
- 工程根：`F:\LoveAI_Portable\LoveAI-v2`
- venv：`.venv\Scripts\python.exe`
- 主库：`data\loveai.db`（全程 `mode=ro` 只读，无任何写操作）
- 约束遵守：未跑 GUI、未写 DB、未改代码、未删文件；pytest 为唯一执行命令；临时脚本落盘于 `work_logs\_r2_*.py`，保留备查。

---

## 1. pytest 全量复跑

命令：`& .\.venv\Scripts\python.exe -m pytest -q`（工程根，约 12:55 跑完）

**结果：PASS**

```
2543 passed, 2 skipped, 107 warnings, 48 subtests passed in 775.37s (0:12:55)
```

- 0 failed / 0 error。
- 2 skipped 为环境性：`test_ai_detect_c.py` 与 `test_multi_factor_c.py`（无 gcc/clang/cl，C 编译链路未接入），与 R2 修复无关。
- 与预期（约 2543 passed / 0 failed）一致；R1 后基线 2539 passed/4 failed，R2 修了 4 个 llm 测试回归 → 全绿达成。
- 完整日志：`work_logs\_r2_pytest_out.txt`。

---

## 2. DB 全面抽查（mode=ro）

连接串：`sqlite3.connect("file:data/loveai.db?mode=ro", uri=True)`。

### 2a. integrity_check & 红线计数

| 项 | 期望 | 实算 | 判定 |
|---|---|---|---|
| `PRAGMA integrity_check` | ok | `ok` | PASS |
| `chat_messages` 总行数 | 24,497 | `24497` | PASS |
| 蛋卷 `person_id='0d3d74cd'` 总数 | 11,608 | `11608` | PASS |
| ├ received | 4,190 | `4190` | PASS |
| └ sent | 7,418 | `7418` | PASS |

### 2b. persons 蛋卷行

| 列 | 期望 | 实算 | 判定 |
|---|---|---|---|
| occupation | 学生（专升本在读） | `'学生（专升本在读）'` | PASS |
| birthday | 10月（具体日期未提及） | `'10月（具体日期未提及）'` | PASS |
| user_birthday（新列） | '10月5号' | `'10月5号'` | PASS（列存在且回填） |
| soul_path | 相对值 `persons\0d3d74cd\SOUL.md` | `'persons\\0d3d74cd\\SOUL.md'` | PASS（无盘符前缀） |
| personality_path | 相对值 `persons\0d3d74cd\personality.json` | `'persons\\0d3d74cd\\personality.json'` | PASS（无盘符前缀） |

### 2c. loyalty 表

- `loyalty` 表存在：**PASS**。
- 列：`['id', 'person_id', 'score', 'updated_at', 'source']`（与 DDL 一致）。
- 蛋卷行：`{'id': 1, 'person_id': '0d3d74cd', 'score': 50.0, 'updated_at': '2026-11-02 19:36:28', 'source': 'migrate_r2'}` → **PASS**（score=50.0，source=migrate_r2）。
- `current_affection.scores_json` 键数 = **19**（不含 loyalty 键，含 health 键）→ **PASS**。
- scores_json 19 键清单：
  `chat_resonance, common_interest, emotional_stability, emotional_value, family, future_alignment, growth, health, humor, independence, intimacy, lifestyle, physical_attraction, respect, romance, security, spending, thoughtfulness, trust`。

### 2d. current_affection 蛋卷

| 项 | 期望 | 实算 | 判定 |
|---|---|---|---|
| total_score | 68.0（实况记录） | `68.0` | PASS |
| updated_at | — | `2026-11-02 18:49:08` | 记录 |
| scores_json.intimacy | 存在 | `88.53` | PASS |
| scores_json.trust | 存在 | `67.87` | PASS |
| stage 非 stranger/0 | 非 0/stranger | affection_events 最近 `stage_before=6 / stage_after=6`（=lover/亲密档） | PASS |

说明：`current_affection` 表本身无 stage 列（schema = person_id/scores_json/total_score/updated_at），stage 由 affection_engine 按 total_score 推导；最近一行 `affection_events`（id=33，2026-11-02 18:49:08）显示 `stage_before=6, stage_after=6`，确认非 stranger/0。

### 2e. deception_events 回填

| 项 | 期望 | 实算 | 判定 |
|---|---|---|---|
| `person_id=''` 行数 | 619 | `619` | PASS（原 6193 − 回填 5574） |
| 总行数 | 6193 | `6193` | PASS（行数守恒） |
| 蛋卷回填行数 | 非空 | `5430` | PASS |

top person_id 分布：
```
'0d3d74cd'              5430
''                       619
'wx_wxid_6bmv0d6wv4o721'  25
'wx_notifymessage'        18
'wx_qqwanggou001'         18
'wx_wxid_2pc3gg1k99wv22'  10
'wx_wxid_3ft55narw6xb12'  10
'wx_wxid_848vw6dccctn22'  10
```

抽样确认回填行 person_id 非空：
```
pid='0d3d74cd' type=interest_reaction content='我这两天花了500'           at=2026-05-24 14:42:21
pid='0d3d74cd' type=interest_reaction content='…你又没工资 自己用吧'       at=2026-06-09 09:16:04
pid='0d3d74cd' type=interest_reaction content='因为我买衣服花了200'        at=2026-07-03 15:16:51
```
→ **PASS**。

### 2f. affection_events 蛋卷

- 总数 = 7（与期望一致）。
- event_type 分布：`decay: 7`，**未见 recalc 行**。
- 最近 10 行（实际仅 7 行）：
  ```
  id=33 type=decay  dim=__total__ delta=-0.1 total_before=68.1 total_after=68.0 stage_after=6 at=2026-11-02 18:49:08
  id=30 type=decay  dim=__total__ delta= 0.0 total_before=62.1 total_after=62.1 stage_after=6 at=2026-11-02 16:32:12
  id=18 type=decay  dim=__total__ delta=-0.1 total_before=62.2 total_after=62.1 stage_after=6 at=2026-11-02 15:47:05
  id= 7 type=decay  dim=__total__ delta= 0.0 total_before=62.2 total_after=62.2 stage_after=6 at=2026-11-02 12:15:38
  id= 4 type=decay  dim=__total__ delta=-0.1 total_before=62.3 total_after=62.2 stage_after=6 at=2026-11-02 11:59:33
  id= 3 type=decay  dim=__total__ delta=-0.1 total_before=62.4 total_after=62.3 stage_after=6 at=2026-11-02 11:52:47
  id= 2 type=decay  dim=__total__ delta= 0.0 total_before=62.4 total_after=62.4 stage_after=6 at=2026-11-02 11:38:21
  ```

**说明（如实记录，不掩盖）**：任务清单提到「应新增 recalc 类事件行（R3.3-81 审计补全）」。实算结果：**代码路径已加（`affection_engine.recalculate_from_history` 末尾 `_log_event(event_type='recalc')`），但生产库 7 行全为 decay，未出现 recalc 行**。原因：recalc 事件仅在 `recalculate_from_history()` 被实际调用时才落库；R2 修复期间未在生产库触发过一次历史重算，故无新 recalc 行可见。代码 instrumentation 已在 pytest 全量中通过（`test_affection_engine.py` 28 例全绿），生产数据侧待下次重算自然产生首条 recalc 行。此项判为 **代码 PASS / 数据侧待触发**。

### 2g. schema 快照

- **当前表总数 = 40**（期望 39+1 loyalty = 40）→ **PASS**。
- 40 张表名：
  ```
  _startup_probe, affection_events, affection_snapshots, affection_stage_log,
  analysis_records, behavior_baseline, chat_messages, chat_outcome_log,
  current_affection, deception_events, expense_records, feedback_records,
  financial_reports, giving_records, guides, long_term_memory, loyalty,
  male_mood_cycles, medals, memories, menstrual_cycles, mood_patterns,
  mood_records, nontext_annotations, person_photos, person_preferences,
  persons, plugin_states, prediction_records, relationship_events, settings,
  sqlite_sequence, strategy_history, tasks, tutorials, twin_feedback,
  user_ability, user_medals, user_profile, user_speech_style
  ```
- `persons` 列：含 `user_birthday`（新列已在 schema 中）。
- `loyalty` 列：`id, person_id, score, updated_at, source`。

---

## 3. SHA256 核对（当前磁盘实算 vs 各 fix md 记录的「改后」值）

### 3a. R2 改后文件（应等于 fix md 记录的 after）

| 文件 | fix md 记录 after | 实算 SHA256 | 判定 |
|---|---|---|---|
| `services/chat_retention.py` | `F594C1F0…806234B` | `F594C1F0C8AF7BB07B4309D4C22CA44513DF56FB7AB6F4C34AAA6BF15806234B` | **PASS** |
| `app/service_facade.py`（paths 后终态） | `453E6D00…FAA0124` | `453E6D00784668B5701514B33AECBAB27BAB794E9277450B8C196FA2AFAA0124` | **PASS** |
| `services/game_system.py` | `CD02A9F7…62C52020` | `CD02A9F7FA29603A4EEB0FC4812F8D827121CF42E3577684263B12EB62C52020` | **PASS** |
| `app/widgets/main_window.py` | `5D75CC76…1D755D5A` | `5D75CC769BADAE63E7A15CCC10176D13B3E0627E72CA00486FDC8AC31D755D5A` | **PASS** |
| `services/chat_importer.py` | `23BCF498…7E84EA7` | `23BCF498CCDF11EAC7AC0C6A0EF04890AEDE37E57AEDED51EC8209A4F7E84EA7` | **PASS** |
| `_rerun_persona_full.py` | `D0DEAA07…51865CB` | `D0DEAA07874AD110092602824C8A9CF361DEE4FA7457D85216CC59EB651865CB` | **PASS** |
| `services/dual_track.py` | `5C1651DB…9B7C480` | `5C1651DB2B7F71AE42C0C9FDA05A2B519728FFCFE15C315404E299A499B7C480` | **PASS** |
| `services/affection_engine.py` | `73B49A21…88DB7D` | `73B49A217483A7268250249F9745D673D003AE8FC30B68FD0625D357EB88DB7D` | **PASS** |
| `services/deception_detector.py` | `2DA4B320…6F0567E` | `2DA4B3200998E19BCC856272A69E044A7720629E151E9F2B5201948006F0567E` | **PASS** |
| `tests/test_llm_gateway_v2.py` | `327DB65B…10B68AF` | `327DB65BBCA7EE525928F5FC5763DA4C4E5805FE380DCD326AFE1FD4010B68AF` | **PASS** |
| `tests/test_model_gaps.py` | `10F708FA…EED111` | `10F708FA85367E42E6679A171F1D330C4385609AC26B00D46DF2FB80CFEED111` | **PASS** |
| `services/ocr_auto_router.py` | `669A2A5D…69B1C8D` | `669A2A5D7A16567B592117ED2BECD93FEE08C579B12B8E9DF562CA576B9B1C8D` | **PASS** |
| `models/database.py`（DDL 加列后） | `8E7C1268…1C7E2ECA` | `8E7C12688FA20A3B2A2E27668F317586470063B9D05D8099C483F7BB1C7E2ECA` | **PASS** |

**13/13 全部一致，无漂移。**

### 3b. .bak 文件抽查（应等于 fix md 记录的「改前」值）

| .bak 文件 | 记录 before | 实算 SHA256 | 判定 |
|---|---|---|---|
| `services/chat_retention.py.bak_…_retention_shortcircuit` | `942D8C85…050713` | `942D8C85D3810A88100E9A4221157A69B411229B36A535FB1BE1A7A55D050713` | PASS |
| `services/chat_importer.py.bak_…_birthday` | `4ACE1B00…A0A606DA` | `4ACE1B0032DD5469B1EC5924AE0F018C212DCD25D80A1163632BD51BA0A606DA` | PASS |
| `_rerun_persona_full.py.bak_…_rerun` | `F9C894F6…55869EEB` | `F9C894F6FC6FFCAC7025D95567502DF6EEF30398DF5612E562903AEF55869EEB` | PASS |
| `services/dual_track.py.bak_…_loyalty` | `9E1DC62A…0BC6591` | `9E1DC62AFEF642F589EE3E53223777A401D2DC445AC3BC1F855E0C21C0BC6591` | PASS |
| `services/affection_engine.py.bak_…_loyalty` | `1CE138AF…4BF49C07` | `1CE138AFB5EED2FE1587622617814D60511A5E7D733ED042BF7060EA4BF49C07` | PASS |
| `services/deception_detector.py.bak_…_deception` | `7967D6C5…27953AE` | `7967D6C5F78F5CFC4E75E42A7E3BFEB193A97A964F761CC074F64A31C27953AE` | PASS |
| `services/ocr_auto_router.py.bak_…_ocr_router` | `53F6AC7F…10681098F1` | `53F6AC7F00A92578133E6021AD843ACDC3338ED9473492CFF62C0F20681098F1` | PASS |
| `tests/test_llm_gateway_v2.py.bak_…_llm_test` | `486D5A70…5C91344FA` | `486D5A70A81BF89F9EB7734596D55A643034D40D8676D7F43948C925C91344FA` | PASS |
| `tests/test_model_gaps.py.bak_…_llm_test` | `770AA99B…D2F74EA` | `770AA99BE02B5796E9C4FB7C05B7ADD23EBA046DC176A313FFB0DA215D2F74EA` | PASS |
| `app/service_facade.py.bak_…_affection`（affection 改前） | `4CE696C6…23AEBEF0` | `4CE696C686FBEF433D7ABB25DA651AD6FFF9E751CDEED02CF4F1BB8423AEBEF0` | PASS |
| `app/service_facade.py.bak_…_paths`（paths 改前=affection 改后） | `8DDE776F…367597` | `8DDE776F73A15B3EF364BCC432EA27BFC5FA6B59E3482EFD62AE583908367597` | PASS |
| `services/game_system.py.bak_…_affection` | `76FB2C5F…B6D701A4A` | `76FB2C5FB1D7F8DDFEB01498CEF91621C60E4B307347029E5C52F64B6D701A4A` | PASS |
| `app/widgets/main_window.py.bak_…_paths` | `A90ECF50…B09C6060A` | `A90ECF504338671BB7336DB4CC3F6816413F3B98B92560257A55996B09C6060A` | PASS |

**13/13 全部一致。** service_facade 双备份链也闭合：affection 改前 → affection 改后（=paths 改前）→ paths 改后（=当前）。

> 备注（按 agent-hint 提示）：各 fix md 记录的「迁移前 DB SHA256」多为 `79A5FBF7…`，系 WAL 未 checkpoint 时主文件哈希不反映未落盘变更所致；本报告按要求**不**核对 DB 哈希，仅以代码/SQLite 只读语义为准。

---

## 4. R1 回归复核（只读）

| 项 | 期望 | 实算 | 判定 |
|---|---|---|---|
| 蛋卷 11,608 基线 | 11,608 | `11608`（见 2a） | PASS |
| occupation/birthday 非空 | 非空 | 见 2b | PASS |
| 好感度桥接非 stranger/0 | stage≠0 | stage_after=6（见 2d） | PASS |
| `app/application.py`（探活修复）未在 R2 改 | SHA=`6CE22F7D…` | `6CE22F7DB9B6E9833CD09EC9C5304DD689FABB6DCA5637E4694270F0401F2DF2` | PASS |
| `app/widgets/settings_dialog.py`（R1 导入链路）未改 | SHA=`530F3D4C…` | `530F3D4C63CD0152A68208F323CDDF0517DD19440735A46C6883459D950820A3` | PASS |

→ **R1 零回归。**

---

## 5. 汇总判定

| # | 检查项 | 判定 |
|---|---|---|
| 1 | pytest 全量（2543 passed / 0 failed） | **PASS** |
| 2a | integrity_check=ok / 24,497 / 11,608（4190+7418） | **PASS** |
| 2b | persons occupation/birthday/user_birthday/soul_path/personality_path | **PASS** |
| 2c | loyalty 表存在 + 蛋卷 score=50.0/source=migrate_r2；scores_json=19 键无 loyalty | **PASS** |
| 2d | current_affection total_score=68.0；intimacy/trust 在 scores_json；stage=6 | **PASS** |
| 2e | deception_events 空串=619；蛋卷回填 5430 抽样非空 | **PASS** |
| 2f | affection_events 蛋卷 7 行 decay；recalc 代码路径已加但生产未触发（无 recalc 行） | **代码 PASS / 数据待触发** |
| 2g | 40 表（含 loyalty）；persons 含 user_birthday 列 | **PASS** |
| 3a | 13 个 R2 改后代码文件 SHA256 与 fix md 一致 | **PASS（13/13）** |
| 3b | 13 个 .bak 文件 SHA256 与 fix md 改前一致 | **PASS（13/13）** |
| 4 | R1 回归（application.py / settings_dialog.py SHA 一致；数据红线守住） | **PASS** |

### 唯一需要如实披露的点
- **affection_events 未出现 recalc 行**：R3.3-81 的 `_log_event(event_type='recalc')` 代码 instrumentation 已落地（pytest 全量绿，含 `test_affection_engine.py` 28 例），但生产库蛋卷 7 行仍全为 decay。这不是修复失败，而是 recalc 事件仅在 `recalculate_from_history()` 被实际调用时才落库——R2 期间未在生产库触发过一次历史重算，故尚无 recalc 行可见。下次触发重算时应自然出现。

### 全程只读合规
- DB 连接：`file:...?mode=ro` URI，全程只读。
- 未跑 GUI、未改任何工程代码、未删任何文件。
- 临时脚本：`work_logs/_r2_verify_db.py`、`work_logs/_r2_list_tables.py`、`work_logs/_r2_pytest_out.txt`，保留备查。

**总判定：R2 修复轮统一验收 PASS（1 项数据侧待自然触发，非缺陷）。**
