# R2 遗留 3 项现状勘察报告（只读轮）

- 日期：2026-11-03
- 工程根：`F:\LoveAI_Portable\LoveAI-v2`；主库：`data\loveai.db`（全程 `mode=ro` 只读，未写任何 DB/代码）
- 勘察脚本（保留）：`work_logs\_r3_survey_db1.py`、`_r3_survey_db2.py`、`_r3_survey_recalc_sim.py`、`_r3_survey_jsoncheck.py`
- 结论一句话：① deception_events 619 空串行无代码消费，建议备份后 DELETE；② 28 行 scores_json 残留 loyalty=50.0 可统一迁移（SQLite json1 可用）；③ recalculate_from_history 对蛋卷会把 68.0 校准为约 73.9（stage 6→7），有审计价值但会改写验收基线，须先备份快照。

---

## 1. deception_events 空 person_id 清理方案

### 现状证据（只读实测）

| 指标 | 值 |
|---|---|
| deception_events 总行数 | 6,193 |
| person_id 为空串行数 | **619**（占 10.0%） |
| person_id 非空行数 | 5,574 |
| 空串 event_type 分布 | `late_night`=588；`interest_reaction`=31 |
| 空串 detected_at 范围 | 2026-09-22 20:47:31 ~ 2026-10-05 02:05:20 |
| 空串按日分布 | 2026-10-05 单日 588；2026-09-22 单日 31 |
| 空串 id 区间 | id=165 ~ 6084 |

**重复度（关键证据）**：619 行按 `(event_type, content[:80])` 去重后仅 **22 个不同内容组**——

- `late_night`：21 条不同消息（"我爱你"/"晚安宝贝"/"我给你点了外卖，记得吃"/"滚，谁是你老婆"…）× 各约 28 次重复 = 588 行；全部 `detected_at=2026-10-05 01:47:32`，是一次批量回放导入。
- `interest_reaction`：仅 1 条内容"宝宝借我700我银行卡限额了 过完国庆节还你" × 31 次重复 = 31 行（classification=accidental，severity=medium，detected_at=2026-09-22 20:47:31）。

对照非空行：`late_night` 非空行里蛋卷 0d3d74cd 独占 4,578 行，其余账号最多 7 行——空串行与蛋卷的真实记录内容高度重叠，疑似历史回放脚本未传 person_id 导致。

### 代码依赖核查

- 生产写入路径唯一：`services/deception_detector.py:942` INSERT；且 **当前代码已显式防空串**（`:919-940`）：pid 为空时打 warning `露馅事件缺少 person_id，跳过入库` 并 `continue`，不再落库。→ 619 行是该守卫上线前的历史遗留，新代码不会再产生。
- **生产读路径：零**。全仓 `*.py/*.js/*.vue/*.ts/*.html` 检索 `deception_events`，命中仅 4 个文件：`deception_detector.py`（CREATE/INDEX/docstring/INSERT）+ 3 个 work_logs 旧脚本。没有任何 `SELECT FROM deception_events`，UI 风险卡（`app/widgets/analysis_output_card.py:11`、`service_facade.py:2149-2165`）取的是 orchestration 内存结果，不读此表。
- 无外键从其它表引用该表（表结构无 inbound FK）。

### 方案评估与建议

- **a) DELETE 619 行：推荐**。无按人查询路径、无外键、新代码不再产生空串行；这 619 行是 22 个内容的批量重复回放，保留价值极低。
- b) 保留加标记：无消费方，只是堆积噪音，不推荐。
- c) 其它（回填 person_id）：不可行——内容与蛋卷 4,578 行重叠但无法确证归属，强行回填会污染蛋卷的露馅统计。

**执行前 mitigation**：先把 619 行导出 CSV 落到 `work_logs\deception_events_empty_20261103_backup.csv` 再 DELETE；DB 文件整体备份一份。风险评级：低。

---

## 2. current_affection.scores_json 全库 loyalty 剥离

### 现状证据

| 指标 | 值 |
|---|---|
| current_affection 总行数 | 29 |
| scores_json 仍含 `"loyalty"` 键行数 | **28** |
| loyalty 键值分布 | 全部 = **50.0**（默认值，从未实际计算过） |
| 残留行 scores_json 键数 | 20 = 18 维 WEIGHTS + `loyalty` + `health` |
| 不含 loyalty 键的行 | 仅 1 行：`0d3d74cd`（蛋卷，19 键，health=50.0，total=68.0，R2 已迁移） |
| loyalty 表行数 | **1**（0d3d74cd, score=50.0, source=`migrate_r2`, 2026-11-02 19:36:28） |
| 28 个 person_id 在 persons 表存在性 | 28/28 全部存在 |

样例（28 行形态完全一致）：`wx_a332412901 / wx_mcdonalds888 / wx_weixin / wx_wxid_*…` 等 28 个账号，均为 2026-11-02 18:50~19:07 批量初始化的默认好感行，loyalty=50.0 只是随 JSON 模板带出来的默认键。

### 统一迁移方案（建议）

对 28 行逐行两步（建议单事务）：

1. **UPSERT loyalty 表**：`person_id=<该行>, score=50.0, source='migrate_r2_unify'`（`services/dual_track.py:244 upsert_loyalty(db, person_id, score, source)` 已存在，可直接复用）。
2. **剥离 scores_json 的 loyalty 键**：20 键 → 19 键（保留 health 及其余 18 维原样）。

**JSON 处理方式**：两种都可行——

- SQLite 原生：`UPDATE current_affection SET scores_json=json_remove(scores_json,'$.loyalty')`。已实测 venv sqlite = 3.53.1，`json_remove`/`json_extract` 可用（对真库 `json_extract(scores_json,'$.loyalty')` 蛋卷行返回 None ✓）。
- Python 读改写：`json.loads → pop('loyalty') → json.dumps`。**推荐 Python**，可逐行打 before/after 日志、便于审计与回滚。

**注意点**：

- `loyalty` 从不进 WEIGHTS 加权（affection_engine.py:56-75 WEIGHTS 无 loyalty 键），剥离后 **total_score 不变**，无需重算。
- 不动 stage、不动 health、不动其它键。
- 一致性对齐：`get_current()`（:403-410）已改为从 loyalty 表读回；`_save_current()`（:611-618）已不再把 loyalty 写进 scores_json。迁移后全库口径与蛋卷完全一致。
- 受影响行数：28 行 UPDATE + 28 行 loyalty UPSERT。

### 风险

低。主要风险是事务中断留下"loyalty 表已写但 scores_json 未剥离"的中间态——用单事务 + 迁移前整库备份即可覆盖。无业务代码在 28 个账号上读 scores_json 里的 loyalty（读路径已切到 loyalty 表）。

---

## 3. recalculate_from_history 主动触发评估（R3.3-81 审计链）

### 函数签名与副作用（`services/affection_engine.py:953-1088`）

```python
def recalculate_from_history(self, person_id: str) -> dict
```

| 步骤 | 行为 | 写库？ |
|---|---|---|
| 读 `chat_messages WHERE person_id=:pid ORDER BY id ASC` | 全量拉取聊天记录做关键词重算 | 只读 |
| `total_before = get_total_with_bonus(...)` | 读当前好感 | 只读 |
| 18 维从 50.0 起按关键词规则累加（`_KEYWORD_RULES`/主动示好/付出/傲娇/敷衍） | 纯内存 | 否 |
| `_save_current(person_id, scores)`（:606） | **INSERT OR REPLACE current_affection（scores_json 全量覆盖 + total_score + updated_at）**；入参 scores 无 loyalty 键 → **不碰 loyalty 表**；health 从库存读回（蛋卷=50.0→偏移 0） | **写 current_affection** |
| `_log_event(..., event_type="recalc")`（:1072-1075） | 写审计行：dim=`__total__`、delta、reason="历史重算：N条消息…"、total_before/after | **写 affection_events** |
| `UPDATE persons SET relationship_stage=:stage` | 按新总分刷新阶段 | **写 persons** |

调用方：`app/service_facade.py:4584-4585` —— 档案更新后 `_async_update_profile` worker **本来就会自动对该 person 触发一次完整历史重算**；benchmark/scenario_generator.py:861 也在用。

### 只读模拟：对蛋卷触发后会变成多少？

方法：逐行复刻 :974-1062 的循环逻辑，只读 `chat_messages`（11,608 条），零写库。

- 校验通过：用库存 scores_json 加权 base=62.0 + 关系加成 6.0 = **68.0**，与当前库存 total 分毫不差 → 模拟口径可信。
- 重算计数器：sent=7,418 / received=4,190；主动示好 167；付出行为 11；傲娇 2；会话发起 2,579；敷衍 10。
- 重算后 18 维：trust/emotional_value/future_alignment/romance/intimacy **全部打到 100 封顶**；chat_resonance 被 "嗯" 子串规则打成 **0**（地板假象）；respect=46.7；security=59.77；humor=51；其余 50。
- 加权 base=67.9 + 关系加成 6.0（首条消息 2026-01-07，299 天 ≥180 天档）+ health 偏移 0 = **73.9，stage=7（热恋）**。
- **结论：当前 68.0（stage 6 暧昧中）→ 73.9（stage 7），Δ≈+5.9**。

### 安全性评估

| 验收基线项 | 是否被破坏 |
|---|---|
| 好感度非 stranger / 非 0 | 不破坏（73.9 → stage 7） |
| 蛋卷 11,608 条 chat_messages | **不动**（recalc 只 SELECT） |
| loyalty 表（0d3d74cd=50.0） | **不动**（入参无 loyalty 键，跳过 UPSERT） |
| current_affection.total_score = 68.0（R2 增量回写基线） | **会被改写为 73.9**；scores_json 18 维也被全量覆盖（非合并） |
| affection_events 审计链 | 新增 1 行 `event_type='recalc'`，total_before=68.0 → after=73.9——这正是 R3.3-81 想要的可追溯证据 |

### 最小触发方案与验证点

前置：① 整库备份（复制 loveai.db）；② 快照触发前值（current_affection 全行 + affection_events max(id)）。

触发形式（复用运行中的服务实例最稳）：

```python
# 在有 db/affection 服务实例的进程内：
affection.recalculate_from_history("0d3d74cd")
# 或等价：service_facade._async_update_profile("0d3d74cd")（现网本就会走这条路径）
```

验证点（触发后逐项核对）：

1. `current_affection.total_score` ≈ 73.9（±0.1），scores_json 18 维与本报告模拟一致（5 维封顶 100、chat_resonance=0）。
2. `loyalty` 表仍仅 1 行（0d3d74cd, 50.0）。
3. `affection_events` 新增 1 行 `event_type='recalc'`，`total_before=68.0 / total_after=73.9`。
4. `persons.relationship_stage` 随 73.9 更新。
5. `chat_messages` 计数仍 = 11,608。

### 风险提示

+5.9 的跳变来自关键词引擎的机械累加（子串命中无去重，导致 chat_resonance 触底、5 维触顶），不是真实关系质量变化。若 R2 验收基线把 68.0 钉为数值基线，触发即破基线数字（但不破"非 stranger/0"定性基线）。建议：触发前留快照、触发后接受 recalc 审计行作为 R3.3-81 证据，而不是把它当成"校准回归"。
