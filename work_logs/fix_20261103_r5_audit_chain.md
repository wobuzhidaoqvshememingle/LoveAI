# fix_20261103_r5_audit_chain — 好感度审计链三件（W5-4 / W6-4 / W6-6）

日期：2026-11-03（第5轮 r5）
改动文件：services/game_system.py、services/affection_engine.py + data/loveai.db（stage_log dedupe+唯一索引、蛋卷快照补记）
约束遵守：冻结区（knowledge\wechat_*.py×17 / boost_glide_planner.py）未碰；蛋卷聊天行与 11,608 红线未动；config.json 未碰；未跑 GUI、未跑全量 pytest；DB 写短事务 + busy_timeout=5000。

---

## 1. W5-4（P1）game_system 回写补审计事件行（已修）

- 位置：services/game_system.py `GameSystem._writeback_affection_delta`。
- 病灶：record_interaction 回写路径在既有 BEGIN IMMEDIATE 事务里只 UPDATE current_affection，不写 affection_events → 62.1→68.1 无审计行（R4 已定位，本轮落地修复）。
- 修法：在 UPDATE current_affection 之后、`conn.commit()` 之前，**同一事务内**补一条裸 sqlite3 INSERT affection_events，列对齐 affection_engine._log_event：
  - dim=`__total__`，delta=`round(da,2)`，reason=`互动回写 affinity{da:+.1f}/intimacy{di:+.1f}/trust{dt:+.1f}`[:300]
  - total_before=旧 total，total_after=new_total，stage_before/stage_after=`max(0,min(9,int(total//10)))`，event_type=`interaction_writeback`
  - changed_at=`datetime('now')`
- 并发安全：INSERT 与 UPDATE 同在 BEGIN IMMEDIATE 事务内，随 commit 落库/随 rollback 回滚，事务边界与 busy_timeout 不变。
- TDD 复现（临时库，monkeypatch _resolve_db_path）：
  - 初始 current_affection total=62.1，调用 `_writeback_affection_delta(da=3.9, di=2.0, dt=1.0)`。
  - 断言 current_affection.total_score=66.0；affection_events 新增 1 行 event_type=interaction_writeback，total_before=62.1/total_after=66.0/stage 6→6，reason=`互动回写 affinity+3.9/intimacy+2.0/trust+1.0`。✓

## 2. W6-4（P3）affection_stage_log 防重复写（已修）

- 病灶：表无 UNIQUE；写路径 `_maybe_log_stage_up` 直接 INSERT，并发/重算可重复插同一 (person_id, stage_to)。生产库已有重复（demo_linwan_001 stage_to=5 四行、stage_to=6 两行）。
- 修法（最小，与写路径一致）：
  - 代码：`_maybe_log_stage_up` 的 INSERT 改 `INSERT OR IGNORE`。
  - 代码：`AffectionEngine.__init__` 幂等建 `CREATE UNIQUE INDEX IF NOT EXISTS idx_stage_log_person_stage ON affection_stage_log(person_id, stage_to)`（建索引失败仅 debug 告警，不阻断启动——兼容历史未 dedupe 库）。
  - 数据：生产库 dedupe（保留每个 (person_id,stage_to) 最小 id，删 4 行 demo 重复行），随后建唯一索引。
- 语义说明：UNIQUE(person_id, stage_to) = "同一阶段只记首次到达"；重算回退后再进入已达阶段时 INSERT OR IGNORE 静默跳过，符合阶段勋章一次性解锁语义。
- 验证：dedupe 后 stage_log 剩 3 行——id=7(demo 4→5)、id=11(demo 5→6)、id=13(蛋卷 6→7@73.9)；`PRAGMA index_list` 确认 idx_stage_log_person_stage 已建。

## 3. W6-6（P3）affection_snapshots 接真实 person（已修）

- 勘察：affection_snapshots(id/person_id/date/scores_json/total_score/created_at)。生产 14 行全 demo_linwan_001（seed_demo_data.py 灌入），真实 person 0d3d74cd 0 行。`take_daily_snapshot`（affection_engine.py:1243）**无生产调用方**（仅 tests 调用）。
- 修法：
  - 代码：在 `apply_daily_decay` 末尾（衰减事件之后）补 `self.take_daily_snapshot(person_id)`（失败仅 debug 告警，不阻断主流程）。每日衰减即真实 person 的快照时机，写路径按传入 person_id 落库，天然覆盖真实人物。
  - 数据：蛋卷补一条当前快照——date=2026-11-03，total_score=73.9，scores_json 取当前 current_affection（19 键：18 好感 + health，无 loyalty，R2 后保持）。
- 验证：`SELECT … WHERE person_id='0d3d74cd'` 返回 2026-11-03 / 73.9。

---

## 4. 备份与 SHA256

### .bak 路径
- services/game_system.py.bak_20261103_r5_audit_row
- services/affection_engine.py.bak_20261103_r5_stage_unq
- data/loveai.db.bak_20261103_r5_snapshots

### SHA256（前=.bak；后=改动后）

| 文件 | 前（.bak） | 后 |
|---|---|---|
| services/game_system.py | `CD02A9F7FA29603A4EEB0FC4812F8D827121CF42E3577684263B12EB62C52020` | `01C79B420DB4839E6374EE1D7FC1CFB6A94651F4C2C90382B04D7F5AC179FF20` |
| services/affection_engine.py | `9A529EFB1FE107B59CA3CB38B5E20A1237F5B4DA5048E99BABBB445C66F324AE` | `9A1EF1A4FE9809F8F119565D3F56E07B4BCE08FE6E198664725CC76BBFBEFD01` |
| data/loveai.db | `8F998215D0E9EB53FA321D5031B7EE8CE44061DBE6339A735B19E998BD35747C` | `52DD2006721448C7E2B068FBF7DDB968B2AD051A3434A469FAC9F0C70B2AFFD0` |

## 5. 验证证据汇总

- W5-4：临时库 TDD 复现通过（见上 §1）。
- W6-4：stage_log dedupe 后 3 行；唯一索引 idx_stage_log_person_stage 已建；_maybe_log_stage_up 改 INSERT OR IGNORE。
- W6-6：蛋卷快照 2026-11-03/73.9 已落；apply_daily_decay 末尾接 take_daily_snapshot。
- py_compile：game_system.py、affection_engine.py 均 OK。
- 单测（只跑相关文件）：tests/test_affection_engine.py + test_loyalty_engine.py + test_task_engine_dual_track.py 合计 **66 passed**，无失败。
