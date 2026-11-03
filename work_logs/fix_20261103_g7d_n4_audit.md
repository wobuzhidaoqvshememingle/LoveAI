# R7-G7d-N4：affection 派生档位审计补全落地记录

- 日期：2026-11-03
- 缺口（R7 勘察 N4 P3）：`get_total_with_bonus()` 里 bonus 跨档 / health_offset 跳变导致总分变化时，审计链无行可对账。
- 本轮：bonus 跨档 或 |health_offset| 跳变 ≥5 时补写 affection_events 审计行（event_type=`tier_bonus`/`health_shift`，dim=`__derived__`）。
- 约束：**纯审计追加，不改 get_total 数值结果**；生产库不写（仅副本验证）；不碰 v4。

---

## 1. 改动文件与 SHA256

| 文件 | 改前 SHA256 | 改后 SHA256 | 备份 |
|---|---|---|---|
| `services/affection_engine.py` | `5D40ED6B97B0FA6A75515EFA03E7F45583AE04C02F6247C3AE45895F52914F79` | `08A137C74567C4E74451926A78301EEA2C51546EB5A312D302A16E536E9EDC1A` | `.bak_20261103_g7d_n4` |
| `tests/test_affection_r7_philosophy.py` | （+4 用例） | — | — |

---

## 2. 触发规则

在 `get_total_with_bonus()` 算出 total 后，调 `_audit_derived(person_id, bonus, hoff, total)`：

| 事件 | 触发条件 | event_type |
|---|---|---|
| 派生 bonus 跨档 | 当前 bonus 与快照 bonus 值不同（0/2/4/6/8 档切换） | `tier_bonus` |
| 健康度偏移跳变 | `|health_offset_now − health_offset_快照| ≥ 5.0`（`R7N4_HEALTH_JUMP`） | `health_shift` |

- **首次调用**：只建快照（`affection_derived_snapshot`），不补发历史审计。
- **稳态无变化**：不写、不 upsert，避免读路径（UI get_current 等）刷屏。

---

## 3. 审计行结构

新表 `affection_derived_snapshot(person_id PK, bonus, health_offset, total, updated_at)`（__init__ 幂等建表）。

审计行走既有 `_log_event`，字段对齐 recalc 审计行：
`person_id / changed_at / dim='__derived__' / delta / reason / total_before / total_after / stage_before / stage_after / event_type`。
- `delta = total_after − snapshot.total`
- `reason` 含 bonus 档与 health_offset 前后值，便于对账。

---

## 4. 副本库验证

副本 `_scratch\_r7g7_copy.db` 真实 recalc：
```
副本库改前总分 = 67.8
改码后 recalc total_score = 67.9   stage = 6   ← 数值不变（纯审计追加）
```
蛋卷分仍 67.9，审计追加未影响任何既有数值。

---

## 5. 单测

- affection 全套：**87 passed, 0 failed**（3.9s，+N4 4 用例）
  - `test_first_call_no_audit_row`（首次只建快照不写行）
  - `test_tier_bonus_writes_row`（bonus 跨档写 tier_bonus，字段完整）
  - `test_no_change_no_row`（稳态不写）
  - `test_health_shift_writes_row`（hoff 50→100，|Δ|=6≥5 写 health_shift）

---

## 6. 生产库

本轮**未写生产库**（仅副本验证）。线上下次 recalc/get_total 触发跨档或跳变时，审计链即自动补行。

**交付：触发规则（跨档/hoff跳变≥5）+ 审计行结构（dim=__derived__）+ 单测 87 绿 + 数值不变 67.9 + 备份/SHA256 齐备。**
