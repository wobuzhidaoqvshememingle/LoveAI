# R3 数据清理四项 + config 首跑对齐 — 执行报告

- 日期：2026-11-03（Asia/Shanghai）
- 工程根：`F:\LoveAI_Portable\LoveAI-v2`；主库：`data\loveai.db`（WAL，sqlite 3.53.1）
- 执行方式：venv Python（`.venv\Scripts\python.exe`）；全程短事务 + `busy_timeout=30000`；**只动 DB 数据与导出备份文件，未修改任何代码文件**；冻结区/微信配置只读。
- 证据来源：`work_logs\survey_20261103_r2_leftovers.md`（执行前只读勘察）。

---

## 0. 整库备份（写前一次性）

| 项 | 值 |
|---|---|
| 备份文件 | `data\loveai.db.bak_20261103_r3_dataops` |
| 方式 | Python sqlite3 `src.backup(dst)`（WAL 一致性，非裸拷贝） |
| 备份 SHA256 | `1ffea86e2ee5d9bf7d8ee07d30968a29f59699cb529899a25d01b4eab9081713` |
| 备份校验 | `integrity_check=ok`；deception_events=6193、chat_messages=24497、current_affection=29（与写前一致） |
| 写前 loveai.db SHA256 | `1357a80c7d64ef483396c081094cbf056a3960683dd1317a228529bd56f3bc3d`（size=11,759,616） |

---

## 1. R3-1（P1）deception_events 空 person_id 清理

- 导出 CSV：`work_logs\_r3_backup_deception_empty_person_id.csv`（92,600 字节，9 列，619 行；列=id/person_id/event_type/content/context/detected_at/severity/classification/notes）。
- DELETE 短事务：`DELETE WHERE person_id='' OR person_id IS NULL`，rowcount=**619**（late_night=588 + interest_reaction=31）。
- 验证：

| 指标 | 前 | 后 |
|---|---|---|
| deception_events 总行 | 6,193 | **5,574** |
| 空 person_id 行 | 619 | **0** ✅ |
| 非空 person_id 行 | 5,574 | 5,574（未动） |

---

## 2. R3-2（P1/P2）scores_json loyalty 全库剥离

- 遍历 current_affection 29 行，其中 **28 行** scores_json 仍含 `"loyalty": 50.0`（20 键 = 18 维 + loyalty + health）。
- 单事务两步逐行：
  1. `INSERT INTO loyalty ... ON CONFLICT(person_id) DO UPDATE`（score=50.0，`source='migrate_r2_unify'`，`updated_at=datetime('now')`）——共 **UPSERT 28 行**；
  2. Python `json.loads → pop('loyalty') → json.dumps(ensure_ascii=False)` 剥离 loyalty 键，**20 键 → 19 键**（health 与 18 维原值保留）——共 **UPDATE 28 行**。
- `total_score` 列**未重算、未改动**（loyalty 不在 WEIGHTS，剥离不影响加权；UPDATE 语句带 `AND total_score=?` 条件保护）。
- 验证：

| 指标 | 前 | 后 |
|---|---|---|
| scores_json 仍带 loyalty 键的行 | 28 | **0** ✅ |
| loyalty 表行数 | 1（仅蛋卷，source=migrate_r2） | **29**（1 + 28 UPSERT） |
| current_affection 人 ↔ loyalty 行 | — | **一一对应，无缺漏/无多余**（R3-5 后为 28=28） |
| 蛋卷行 | 19 键 / total=68.0 / health=50.0 | **未动**（无 loyalty 键，health=50.0） |

---

## 3. R3-5（P2）僵尸账号 `wx_brandprivatemsg@hardcode` 清理

- 动态扫描**所有含 person_id 列的表**（未硬编码勘察清单），发现该 pid 落在 5 张子表 + persons：

| 表 | 行数 | 导出 CSV | 删除 |
|---|---|---|---|
| chat_messages | 8 | `_r3_backup_zombie_chat_messages.csv` | 8 |
| current_affection | 1 | `_r3_backup_zombie_current_affection.csv` | 1 |
| **financial_reports**（勘察未列，动态扫描额外发现） | **3** | `_r3_backup_zombie_financial_reports.csv` | 3 |
| affection_events | 5 | `_r3_backup_zombie_affection_events.csv` | 5 |
| loyalty（R3-2 刚 UPSERT 的行） | 1 | `_r3_backup_zombie_loyalty.csv` | 1 |
| persons（主行，is_active=0） | 1 | `_r3_backup_zombie_persons.csv` | 1 |

- 单事务：先删 5 张子表，再删 persons 主行；合计删除 **19 行**。
- 验证：该 pid 在 persons 及所有子表残留 = **0**；

| 指标 | 前 | 后 |
|---|---|---|
| chat_messages 总行 | 24,497 | **24,489**（=24,497−8 ✅） |
| 蛋卷 chat_messages | 11,608 | **11,608（红线未动）** ✅ |
| current_affection / loyalty | 29 / 29 | 28 / 28（一一对应） |

---

## 4. R3-6（P3）蛋卷（0d3d74cd）主动触发 recalculate_from_history

- 调用方式：实例化**生产代码路径** `models.database.Database("data/loveai.db")` + `services.affection_engine.AffectionEngine(db)`，调用 `eng.recalculate_from_history("0d3d74cd")`（未复刻逻辑、未手写 SQL，保证 scores_json/事件行格式与线上一致）。
- 触发前快照 → 触发后快照：

| 指标 | 触发前 | 触发后 |
|---|---|---|
| current_affection.total_score | 68.0 | **73.9**（Δ=+5.9，与只读模拟预测 73.9 分毫不差） |
| persons.relationship_stage | 4（陈旧） | **7** ✅（已刷新） |
| affection_events max id | 61 | **62**（新增 1 行） |
| 蛋卷 loyalty 行 | 50.0 / migrate_r2 / 2026-11-02 19:36:28 | **原样未动** ✅ |
| loyalty 表总行 | 28 | 28（重算不碰 loyalty 表） |
| chat_messages 蛋卷 / 总 | 11,608 / 24,489 | **11,608 / 24,489（只读，未动）** ✅ |
| scores_json 形态 | 19 键，health=50.0 | 19 键，health=50.0，无 loyalty 键 |

- 新增审计行（`affection_events` id=62）：
  `event_type='recalc'`，`dim='__total__'`，`delta=5.9`，`total_before=68.0`，`total_after=73.9`，`stage_before=6`，`stage_after=7`，`reason='历史重算：11608条消息（主动示好167/付出11/傲娇2）'`。
- 重算 18 维与勘察模拟一致：trust / emotional_value / future_alignment / romance / intimacy **触顶 100**；chat_resonance 被"嗯"地板规则打 **0.0**；respect=46.7、security=59.77、humor=51.0，其余 50.0。
- 说明：persons.stage 触发前为 4 是历史陈旧值（total=68.0 对应的区间本应为 6）；重算后写入 7。+5.9 跳变来自关键词引擎机械累加（子串命中无去重），非真实关系质量变化——recalc 审计行即 R3.3-81 所需的可追溯证据。

---

## 5. 追加：data\config.json 首跑状态矛盾对齐

- 矛盾：`:5 app.first_run=true` 与 `:147 onboarding_done=true` 并存，可能重复 onboarding。
- 备份：`data\config.json.bak_20261103_r3_config`，SHA256 = `8c3d4d07a25c8ecb05055d4d0b0a096a90e8cf618a2a30aa945279f7a215f2b1`（与原文件逐字节一致）。
- 修复：**精确文本替换仅第 5 行** `    "first_run": true,` → `    "first_run": false,`（与 onboarding_done=true 的已完成态对齐）。
- 验证：JSON 合法；`app.first_run=false`、`onboarding_done=true`；**逐行比对备份，仅第 5 行差异，其余所有字节一致**。
- 改后 SHA256：`11c5dd42c94465845d5a698dd51557eb0c5bc07a5977c5c581755002acbe1824`。
- **安全说明**：文件内含明文 OpenRouter key（第 4 轮 #10），本次只对齐状态键，**未读取/未改写/未删除 key 本身**；吊销需用户配合，此处仅登记。本文件已被 gitignore，不会入库。

---

## 6. 终验汇总

| 检查项 | 结果 |
|---|---|
| `PRAGMA integrity_check` | **ok** |
| 改后 loveai.db SHA256 | `9e6ddf17509c8ef27a09aa458ed5e292c11b8ab18833ad2532aea607c20a3b7f`（size=11,759,616） |
| deception_events | 5,574（空 pid=0） |
| current_affection / loyalty | 28 / 28，scores_json 无 loyalty 键残留 |
| chat_messages | **24,489**（=24,497−8） |
| 蛋卷 chat_messages | **11,608（红线）** |
| 蛋卷 total / stage | 73.9 / 7 |
| recalc 审计行 | 1 行（id=62，68.0→73.9，Δ+5.9） |
| 僵尸账号残留 | 0 |

## 7. 本地产物清单

- 整库备份：`data\loveai.db.bak_20261103_r3_dataops`
- config 备份：`data\config.json.bak_20261103_r3_config`
- CSV 留痕：`work_logs\_r3_backup_deception_empty_person_id.csv`、`_r3_backup_zombie_{chat_messages,current_affection,financial_reports,affection_events,loyalty,persons}.csv`
- 操作脚本：`work_logs\_r3_op_{preflight,backup,r31,r32,r35,r36,config,finalverify}.py`
