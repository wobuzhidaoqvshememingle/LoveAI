# fix_20261103_r7_stage_loyalty — 双阶段体系 / 阶段显示 / 忠诚度读源 / 死代码 / 派生审计登记

日期：2026-11-03（第7轮 组G1）
改动文件：services/game_system.py、app/widgets/main_window.py、app/service_facade.py
约束遵守：affection_engine.py 只读未写（G7 重构它）；蛋卷聊天行未动；冻结区未碰；未跑全量 pytest。

---

## 1. N1 P2 双阶段体系漂移（已修）
- 病灶：game_system.get_dialogue_context()（llm_gateway.py:281 注入 LLM prompt）用本类旧 5 级阈值（stranger/acquaintance/friend/close/lover），73.9→"亲密"，与权威 persons.relationship_stage=7（热恋）不一致。
- 修法：
  - game_system 新增 `STAGE_NAMES_V10`（10 级中文：陌生人/认识/有点印象/不反感/普通朋友/有好感/暧昧中/热恋/深度绑定/灵魂伴侣），对齐 affection_engine.INTERVALS。
  - load_from_db 增读 `persons.relationship_stage` → self.relationship_stage。
  - 新增 `get_relationship_stage_name()`；get_dialogue_context() 改读它（73.9→热恋）。
  - get_stage/get_stage_name 标 [LEGACY]（保留兼容调用，不再注入 LLM）。
- 验证：临时库 persons.relationship_stage=7、current_affection.total=73.9，load_from_db 后 get_dialogue_context() 首行 = "当前关系阶段：热恋"，无"亲密"。✓

## 2. E-2 P2 阶段显示裸整数（已修）
- main_window.py：
  - 顶部栏 badge（原 `阶段 {stage}`）→ 显示 10 级中文名（`_STAGE_NAMES_V10[stage]`）。
  - 对象卡片（原 `阶段 {n}`）→ 显示 10 级中文名。
  - 档案保存 :relationship_stage 原自由 int 回写 → `max(0,min(9,int(v)))` 枚举钳制（与引擎 10 级桶一致）。
  - 模块级新增 `_STAGE_NAMES_V10` 常量。

## 3. E-1 P2 忠诚度读错源（已修）
- 病灶：service_facade.get_affection（:1087）从 `scores_json["loyalty"]` 读，R2 已剥离→恒=50。
- 修法：改 `self._affection_engine.get_loyalty(person_id)`（loyalty 表，dual_track 维护），失败回退 50。status_bar 读 get_affection 返回 payload 的 loyalty，自动对齐。
- 验证：临时库 loyalty 表=66.5，`eng.get_loyalty("tp")`=66.5（非 scores_json 恒 50）。✓

## 4. N5 P3 随机 bump 死代码（已修）
- 病灶：record_interaction 的 `add_affinity(random(1,3))` / intimacy/trust `random(2,5)` 在 R6 后被 `_writeback_affection_delta`→load_from_db() 立即覆盖 → 死代码，且注释与实现分裂。
- 修法（选简单且行为一致者）：删除死算术；record_interaction 只刷新 last_active + 调 `_writeback_affection_delta(0,0,0)`（=load_from_db 对齐权威库）。更新注释。
- 验证：临时库连续 3 次 record_interaction（含亲密/信任关键词）后 total_score 仍 73.9、loyalty 不变。✓

## 5. N4 P3 relation_bonus+health_offset 不落审计（登记，未改代码）
- 病灶：affection_engine.py:460-469 `get_total_with_bonus` 把 relation_bonus + health_offset 派生进 total，但写 current_affection 时不写 affection_events → 派生部分无审计行。
- 处理：本轮 affection_engine.py 只读（G7 重构它），**登记不修**。建议 G7 在 _save_current 落 total 时补一条 event_type='derived_offset'（或合并进 recalc 事件 reason 注明 bonus/offset 量）。审计链缺口如实记录。

---

## 备份与 SHA256

### .bak 路径
- services/game_system.py.bak_20261103_r7_stage
- app/widgets/main_window.py.bak_20261103_r7_stageui
- app/service_facade.py.bak_20261103_r7_loysrc

### SHA256（前=.bak；后=改动后）

| 文件 | 前（.bak） | 后 |
|---|---|---|
| services/game_system.py | `4FB4B172F2A10ECB7E504792B96EACEC6C45279D73F03C9420D1831B97D0AF2A` | `6B3DDD2107AF35988302E32417ADCC1D0BFB29F8A3BE30E7598D73081501D826` |
| app/widgets/main_window.py | `9C8501CA06B9FE932B59B20A10DA4DBD93A53E257D79E4F72121B76F0C2A93D1` | `AF786584A593CB24C7B94D92C14DB13988E1EF183C7D939B7D9CB8F5D82217F3` |
| app/service_facade.py | `453E6D00784668B5701514B33AECBAB27BAB794E9277450B8C196FA2AFAA0124` | `D6F2C2909841060CADB52CEEA451905632D71FA90B664AC47676E46D34A776CF` |

## 验证证据汇总
- N1：临时库 stage=7 → dialogue_context 首行"热恋"。✓
- E-1：loyalty 表 66.5 → get_loyalty 返回 66.5。✓
- N5：record_interaction 3 次后 total/loyalty 不变。✓
- py_compile 三文件 OK。
- 单测（只跑相关文件）：test_affection_engine + test_loyalty_engine + test_task_engine_dual_track 合计 **66 passed**。
- N4：登记不修（affection_engine.py 只读）。
