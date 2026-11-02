# fix_20261103_r2_loyalty_persist — R3.3-78 loyalty 独立持久化 + R3.3-81 P3 审计补全

日期：2026-11-03（第2轮 r2）
范围：services/dual_track.py、services/affection_engine.py、数据库 loyalty 表
冻结区：task_engine.py 只读参考，未改动；models/database.py 未改动。

---

## 1. 问题

- R3.3-78 违规：loyalty 被硬塞进 `current_affection.scores_json` 作为第 20 维（18 好感 + loyalty + health = 20 键），违反「与好感度并列存储、独立计算、独立衰减/回涨、不得合并进 scores[affection]」。
- `services/dual_track.py` 是纯函数（resolve_route / main_metric / extend_reward），不落库、不衰减、不回涨。
- R3.3-81 P3：`affection_events` 蛋卷 7 行全是 decay，缺分析/重算写分事件——定位到 `recalculate_from_history` 写分后未 `_log_event`。

## 2. 改动摘要

### 2.1 新建 loyalty 独立表（dual_track.ensure_loyalty_table，幂等）

```sql
CREATE TABLE IF NOT EXISTS loyalty (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    person_id TEXT NOT NULL UNIQUE,
    score REAL NOT NULL DEFAULT 50.0,
    updated_at TEXT DEFAULT (datetime('now')),
    source TEXT,
    FOREIGN KEY (person_id) REFERENCES persons(id)
);
CREATE INDEX IF NOT EXISTS idx_loyalty_person ON loyalty(person_id);
```

- person_id UNIQUE → 支撑 `ON CONFLICT(person_id) DO UPDATE` UPSERT。
- 风格对齐既有 current_affection / affection_snapshots（id 自增 + person_id + updated_at + 可空 source）。
- DDL 放在 dual_track（本模块自此接管 loyalty 表的 DDL/读写/衰减），未改 models/database.py 的静态 DDL 清单。

### 2.2 dual_track.py 新增（保留全部既有纯函数不变）

- `ensure_loyalty_table(db)`：建表（幂等）。
- `read_loyalty(db, person_id, default=50.0)`：读，无行返回 default。
- `upsert_loyalty(db, person_id, score, source=None)`：按 person_id UPSERT（短事务、单行语句），source 用 COALESCE 保留旧值。
- `apply_loyalty_decay(db, person_id, days_silent, ratio=0.012, after_days=7)`：最小衰减——沉默满 7 天后，>50 的分数每天向 50 回退 1.2%；≤50 不自动回涨；每次调用=一天步长。返回 (old, new)。
- 模块仍只依赖标准库/typing；db 为鸭子类型（execute/fetch_one），由 affection_engine 传入，无循环导入。
- **task_engine.py:498 调用的 `extend_reward(reward, route)` 签名与返回结构未动**，七维向量（含 loyalty 键）语义不变。

### 2.3 affection_engine.py 剥离 loyalty

- `__init__`：启动时幂等 `dual_track.ensure_loyalty_table(self.db)`（新库/临时库也有 loyalty 表）。
- `get_current`：loyalty 改从 loyalty 表读（不再从 scores_json 读）；scores_json 落盘只剩 18 维 + health。
- `_save_current`：删除把 loyalty 塞进 clamped/scores_json 的逻辑；入参带 loyalty 时 side-effect 调 `dual_track.upsert_loyalty` 到 loyalty 表；health 仍按 R3.3-84 留在 scores_json。
- `_read_stored_loyalty`：改读 loyalty 表。
- `apply_daily_decay`：内联 loyalty 衰减改为调 `dual_track.apply_loyalty_decay`（独立比例 0.012）。
- `get_loyalty` / `add_loyalty_bonus`：直接走 loyalty 表（读 old → upsert new → _log_event loyalty_bonus）。
- `reset`：18 维归 50 + upsert loyalty=50。

### 2.4 R3.3-81 P3：recalculate_from_history 补审计事件

- 写分前记录 `total_before`；写分后 `_log_event(dim='__total__', delta=total-total_before, reason='历史重算：N条消息（…）', event_type='recalc')`，与既有 affection_events schema 一致。

## 3. 备份与 SHA256

### .bak 路径
- `services/dual_track.py.bak_20261103_r2_loyalty`
- `services/affection_engine.py.bak_20261103_r2_loyalty`
- `data/loveai.db.bak_20261103_r2_loyalty`

### SHA256（前 = 原文件 / .bak；后 = 改动后）

| 文件 | 前（.bak） | 后 |
|---|---|---|
| services/dual_track.py | `9E1DC62AFEF642F589EE3E53223777A401D2DC445AC3BC1F855E0C21C0BC6591` | `5C1651DB2B7F71AE42C0C9FDA05A2B519728FFCFE15C315404E299A499B7C480` |
| services/affection_engine.py | `1CE138AFB5EED2FE1587622617814D60511A5E7D733ED042BF7060EA4BF49C07` | `73B49A217483A7268250249F9745D673D003AE8FC30B68FD0625D357EB88DB7D` |
| data/loveai.db（备份） | `79A5FBF78B6438C3E4628D05C674CF039F9732C51F572B744C50B000D201EC04` | 改动后 `BDD0DA0C7B9173AE094378CA2B8C0435437986D2C4ADF56A571D0189E9D64624` |

（.bak 哈希与改动前原文件一致，确认备份无误。）

## 4. 数据迁移（蛋卷 person_id=0d3d74cd）

- 迁移前 scores_json 20 键，loyalty=50.0。
- 把 50.0 UPSERT 到 loyalty 表（source='migrate_r2'）；剥掉 scores_json 的 loyalty 键后写回。

## 5. 验证证据

### 5.1 loyalty 表存在且有蛋卷行
```
loyalty 表蛋卷行: {'person_id': '0d3d74cd', 'score': 50.0,
                   'updated_at': '2026-11-02 19:36:28', 'source': 'migrate_r2'}
```

### 5.2 scores_json 不再含 loyalty 键
```
写回后 scores_json 键数 = 19  含 'loyalty' 键? False  含 'health' 键? True
18 维样例 trust = 67.87  health = 50.0
```

### 5.3 衰减逻辑跑一次（临时库，seed 80.0，days_silent=30）
```
before=80.0 old=80.0 new=79.64 after=79.64
下降 0.360（= (80-50)*0.012，与独立衰减率一致）
低分不回涨：20.0 -> old=20.0 new=20.0
```

### 5.4 P3：模拟一次重算写分 → 审计表新增事件行
```
{'id': 1, 'dim': '__total__', 'delta': 3.1,
 'reason': '历史重算：3条消息（主动示好3/付出0/傲娇0）', 'event_type': 'recalc'}
```

### 5.5 py_compile
- `services/dual_track.py`：OK
- `services/affection_engine.py`：OK

### 5.6 单测（只跑相关文件，未跑全量 pytest）
- `tests/test_task_engine_dual_track.py`：**11 passed**（task_engine.py:498 七维奖励向量接口未破坏）
- `tests/test_loyalty_engine.py`：**27 passed**
- `tests/test_affection_engine.py`：**28 passed**
- 合计 39 passed（dual_track 11 + loyalty 27 + affection 28，无失败）

## 6. 备注

- DB 变更均走 `db.execute()`（SQLAlchemy 短事务、单语句自动提交），库已开 WAL；未新增裸 sqlite 连接。
- 未跑 GUI、未跑全量 pytest。
- 蛋卷现有 loyalty 值为 50.0（中性），后续由 update_from_message / add_loyalty_bonus / apply_daily_decay 自然推进。
