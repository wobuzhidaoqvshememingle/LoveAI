# R4 数据清理 + 画像 JSON 刷新 — 执行报告

- 日期：2026-11-03（Asia/Shanghai）
- 工程根：`F:\LoveAI_Portable\LoveAI-v2`；主库：`data\loveai.db`（WAL，sqlite 3.53.1）
- 执行：venv Python；短事务 + `busy_timeout=30000`；**只动 data\loveai.db 数据与 persona_extraction_full.json 文件，未改任何代码文件**；冻结区不碰。
- 承接 R3（R3 后 loveai.db SHA256 = `9e6ddf17509c8ef27a09aa458ed5e292c11b8ab18833ad2532aea607c20a3b7f`）。

---

## 1. W5#5 `_startup_probe` 空表 DROP

- 勘察：全库 40 张表，0 行表共 18 张，但**唯一单列（仅 `id`）表**是 `_startup_probe`——其余 0 行表均为多列业务空表（memories/guides/user_profile 等），不在清理范围，未碰。
- 证据：DDL = `CREATE TABLE _startup_probe (id INTEGER PRIMARY KEY)`，行数 = 0。
- 整库备份（DROP 前）：`data\loveai.db.bak_20261103_r4_startup_probe`
  - 方式：sqlite backup API（WAL 一致）
  - **备份 SHA256：`2168d7c42e979f141a164931dee0dffa741a70641845025b8c5841d500230eec`**
  - 备份 integrity=ok，且备份内 `_startup_probe` 存在（确认备份捕获的是 DROP 前状态）。
- 执行：`DROP TABLE IF EXISTS _startup_probe`（短事务）。
- 验证：sqlite_master 中 `_startup_probe` 存在数 = **0**；`integrity_check=ok`。

## 2. W5#6b affection_stage_log 数据层补记（蛋卷 6→7）

- 触发条件：recalculate_from_history（affection_engine.py:953-1088）代码只写 `affection_events`（event_type='recalc'，id=62）+ `UPDATE persons SET relationship_stage`，**不写 affection_stage_log**——故按「数据层补」执行。
- 勘察：affection_stage_log schema = `(id INTEGER PK, person_id TEXT, stage_from INTEGER, stage_to INTEGER, score_at REAL, changed_at TEXT default datetime('now'))`；补记前全表 6 行均为 demo_linwan_001，蛋卷 **0 行**。
- 佐证：affection_events id=62（蛋卷，changed_at='2026-11-02 20:22:30'，stage_before=6，stage_after=7，total 68.0→73.9）。
- 执行（短事务 INSERT）：

| id | person_id | stage_from | stage_to | score_at | changed_at |
|---|---|---|---|---|---|
| 13 | 0d3d74cd | 6 | 7 | 73.9 | 2026-11-02 20:22:30 |

## 3. 侧卡 JSON 刷新（`_rerun_persona_full.py`）

- 运行前审查脚本：
  - DB 连接为读写模式，但 persons 写入是**条件守卫**（`if result.get(x) and not current[x]`）——R2 已填 occupation/birthday/user_birthday，本次三字段均非空 → **UPDATE 全部 no-op，无 DB 写**。
  - `build_persona_6layer`（services/persona_analyzer.py:4616）纯计算，无 INSERT/UPDATE/commit。
  - chat_messages 仅 SELECT（蛋卷 11,608 只读）。
- 运行结果：
  - 总消息 **11,608**（received=4,190 / sent=7,418；验证轮实算为准，本行原 sent=7,415 系笔误）。
  - occupation = `学生（专升本在读）`（证据：我的专升本是网课）
  - birthday = `10月（具体日期未提及）`
  - user_birthday = `10月5号`
  - persons 表现状读回：三字段已有值，未触发写入。
- 产物：`data\persons\0d3d74cd\persona_extraction_full.json`（1,921 字节）
  - **SHA256：`454f0aa57d74e591e774f0f488d3c7442aae76019adf3b44eaec0dd3fc4698b9`**
  - 校验：全文件字符串扫描 `b'\xNN'` / `"\xNN` 字节字面量垃圾 = **0 命中**；L1.notes 为干净中文文本；total_messages=11608；occupation/birthday/user_birthday 均有值。

---

## 4. 终验

| 检查项 | 结果 |
|---|---|
| `PRAGMA integrity_check` | **ok** |
| chat_messages 总数 | **24,489**（未变） |
| 蛋卷 chat_messages | **11,608（红线未动）** |
| `_startup_probe` | 已 DROP，sqlite_master 存在数 = 0 |
| affection_stage_log 蛋卷行 | id=13，6→7，score_at=73.9 |
| persona JSON b'\x 垃圾 | 0 命中 |
| **loveai.db FINAL SHA256** | `8f998215d0e9eb53fa321d5031b7ee8ce44061dbe6339a735b19e998bd35747c` |

- FINAL SHA256 与「DROP + stage_log 补记后」一致 → 证明画像脚本运行未产生任何 DB 写（幂等）。

## 5. 产物清单

- 整库备份：`data\loveai.db.bak_20261103_r4_startup_probe`
- 刷新产物：`data\persons\0d3d74cd\persona_extraction_full.json`
- 操作/校验脚本：`work_logs\_r4_survey.py`、`_r4_op_drop_and_backfill.py`、`_r4_verify_json.py`、`_r4_final.py`
