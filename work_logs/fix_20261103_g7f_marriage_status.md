# R7-G7f-6：双层模型（阶段里程碑 + 阶段内温度）落地记录

- 日期：2026-11-03
- 问题：现实已婚但 persons.relationship_stage=6「暧昧中」；引擎纯靠聊天推断不知现实状态。
- 设计（用户修正·双层模型）：第一层=关系里程碑骨架（人工锚定，跃迁=人工/重大事件，严禁日常 recalc 退档）；第二层=好感度=阶段内温度，同分数在不同阶段解读不同。

---

## 1. 备份与 SHA256

| 项 | 值 |
|---|---|
| persons 整表 SQL 备份 | `data\persons.bak_20261103_g7f_status.sql`（144,770 B，323 行） |
| 改前 DB 快照 | `data\loveai.db.bak_20261103_g7f_status`，SHA256 `A7AD64B7138AE78C2BD9C531CCBB2856F7663F51432CE2B3691BD9DAACFBD03A` |
| affection_engine.py 备份 | `services\affection_engine.py.bak_20261103_g7f_status` |
| affection_engine.py 改前 SHA256 | `08A137C74567C4E74451926A78301EEA2C51546EB5A312D302A16E536E9EDC1A` |
| affection_engine.py 改后 SHA256 | `9CDA566BB24581BFD9C01EEC06B4C5223C4D4C0DA332C4571B2E7468DCF87E90` |

---

## 2. persons 表 schema diff

```sql
ALTER TABLE persons ADD COLUMN relationship_status TEXT;   -- 新增，可空
```
其余 18 列不动。`relationship_status` 存「已婚/恋爱中/单身/订婚/老夫老妻」，为空走原分数推断 fallback。

**蛋卷 UPDATE 前后值**：
- 改前：`relationship_status=NULL`, `relationship_stage=6`
- 改后：`relationship_status='已婚'`, `relationship_stage=6`（整数阶段列不动）

---

## 3. 阶段状态机代码（affection_engine.py）

- `STAGE_STATE_MACHINE`（约 260 行起）：`陌生人→认识→朋友→暧昧→恋爱→订婚→结婚→老夫老妻`。
- `MANUAL_STATUS_TO_STAGE`：人工锚定值→状态机阶段（`已婚→结婚` 等）。
- 旧 `INTERVALS`（10 档分数区间）**完整保留**，作「无人工锚定时推断 fallback」，不删。
- `get_display(person_id, temperature)`：大标签=阶段（优先人工锚定），小标签=阶段内温度三档。

---

## 4. 每阶段温度口径表

| 阶段 | baseline（正常） | cold（冷淡） | hot（热络） | 冷淡提示 | 平稳提示 | 热络提示 |
|---|---|---|---|---|---|---|
| 暧昧 | 50 | <40 | ≥70 | 试探期 | 升温期 | 高默契 |
| 恋爱 | 60 | <45 | ≥78 | 需经营 | 稳定恋爱期 | 热恋经营良好 |
| **结婚** | **60** | **<50** | **≥75** | **关系需要经营** | **平稳日常期** | **经营良好** |
| 老夫老妻 | 62 | <52 | ≥78 | 需重拾仪式感 | 默契相伴期 | 相濡以沫 |

---

## 5. 蛋卷 67.9 婚姻口径落档（真实计算证据）

`eng.get_display('0d3d74cd', 67.9)` 真实输出：
```json
{
  "stage": "结婚",
  "anchor": "manual",
  "temperature": 67.9,
  "temperature_tier": "平稳",
  "temperature_tip": "平稳日常期",
  "manual_status": "已婚"
}
```
- 婚姻口径 baseline=60、cold=50、hot=75。67.9：>cold(50) 且 <hot(75) → **平稳 · 平稳日常期**。
- 同一 67.9 在旧口径显示「暧昧中」（60-70 区间），双层模型下显示「结婚 · 平稳日常期」——语义正确，不再误判。
- 防回退：温度持续低于 cold 仅给「关系需要经营」提示，**不自动退档**；退档只能人工标注或重大事件。

---

## 6. recalc 不碰人工锚点（防线）

- recalc 写 persons 路径唯一：`affection_engine.py:1232`
  `UPDATE persons SET relationship_stage=:stage WHERE id=:id`
  —— 显式只列 `relationship_stage`（整数），**不写 relationship_status**。
- 新列 `relationship_status` 不在任何 recalc UPDATE 字段列表中，SQL 层面天然不会被刷写。结婚锚定不会因日常 recalc 消失。

---

## 7. 测试与红线

- affection 相关全套：**103 passed, 0 failed**。
- 红线（mode=ro）：chat_messages=24,489 不动、integrity_check=ok、蛋卷 chat=11,608 未触碰。
- 生产库：仅 ALTER + 蛋卷 UPDATE（relationship_status），未动聊天行。

**交付：双层模型落地，蛋卷=结婚·平稳日常期（67.9），人工锚定不被 recalc 覆盖，测试全绿，备份可回滚。**

---

# R7-G7f-6 再修正：双向状态机（覆盖单向版）+ G7f-1 数据矛盾核对

## A. G7f-1 recalc 是否真落生产（硬证据，已查清）

用户 mode=ro 读到 total=67.8（WAL 4.1MB 未 checkpoint）。查 affection_events 审计链：

| event id | event_type | total_before | total_after | reason |
|---|---|---|---|---|
| **91** | **recalc** | **67.8** | **67.9** | 历史重算：11608条消息（主动示好167/付出11/傲娇2） |
| **119** | **decay** | **67.9** | **67.8** | 沉默20天，高分维度缓慢向中性回归0.5% |

**结论**：G7f-1 recalc **真写了生产**（id=91，67.8→67.9），不是副本测的、不是没 commit。recalc 之后 live 衰减任务（decay，沉默20天向中性回归）自动把 67.9→67.8（id=119），是引擎自身运行时漂移，非 recalc 失败。scores_json chat_resonance=0.0/intimacy=92.79 正是 recalc 后重算口径（旧存储为 chat_resonance=0.353/intimacy=91.988）。**无需重跑 recalc**；快照 `loveai.db.bak_20261103_g7f_recalc` 仍在。

## B. 双向状态机（affection_engine.py）

- 改后 SHA256 `D53A3C990572DBA8F699F86F92C81451D9A4B475E640F6C1A421CA3FF41F7C7E`，备份 `.bak_20261103_g7f_bidir`。
- `STAGE_STATE_MACHINE` 扩为完整生命周期 11 态：陌生人/认识/朋友/暧昧/恋爱中/订婚/已婚/老夫老妻/**已离婚/分手后/重逢中**。
- `MANUAL_STATUS_TO_STAGE`：relationship_status 可直接置任意状态，不写死"只升不降"。
- `LEGAL_STAGE_TRANSITIONS`（双向合法迁移边，事件驱动非温度驱动）：

| 源状态 | 可迁移到 |
|---|---|
| 陌生人 | 认识 |
| 认识 | 陌生人 / 朋友 |
| 朋友 | 认识 / 暧昧 |
| 暧昧 | 朋友 / 恋爱中 |
| 恋爱中 | 暧昧 / 订婚 / 分手后 |
| 订婚 | 恋爱中 / 已婚 |
| 已婚 | 订婚 / 老夫老妻 / 已离婚 |
| 老夫老妻 | 已婚 / 已离婚 |
| 已离婚 | 分手后 / 重逢中 |
| 分手后 | 重逢中 / 朋友 |
| 重逢中 | 朋友 / 暧昧（断联重逢→再婚回流链） |

- `can_transit_stage(src,dst)` 实测：已婚→已离婚=True、已婚→暧昧=False（跳跃非法）、分手后→重逢中→暧昧=True、恋爱中→分手后=True。
- 温度口径键名同步（恋爱→恋爱中、结婚→已婚）；已离婚/分手后/重逢中各有独立 baseline/cold/hot。
- 蛋卷锚定"已婚"不变；`get_display('0d3d74cd',67.8)` = `{stage:已婚, anchor:manual, tier:平稳, tip:平稳日常期}`。

## C. 测试

- affection 相关全套：**103 passed, 0 failed**。
