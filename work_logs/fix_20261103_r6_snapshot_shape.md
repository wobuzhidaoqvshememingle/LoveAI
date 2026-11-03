# fix_20261103_r6_snapshot_shape — take_daily_snapshot 形状漂移修复

日期：2026-11-03（第6轮 r6）
改动文件：services/affection_engine.py（仅 take_daily_snapshot）
约束遵守：只改 affection_engine.py；蛋卷聊天行未动；冻结区未碰；未跑全量 pytest。

---

## 病灶
- `get_current()` 返回 18 维 WEIGHT + `loyalty`（从 loyalty 表读回，:414），**不含 health**。
- `_save_current()` 落 current_affection 是 18 维 clamped + `health`（:632），**无 loyalty**（R2 剥离）。
- `take_daily_snapshot` 原直接 `json.dumps(self.get_current(person_id))` → 快照形状 = 18 维 + loyalty（丢 health），与 current_affection 行（18+health）分叉。
- 功能不崩（total_score 单列 + 冲突检测按 total_score），但形状不一致：live DB 蛋卷种子快照是 18+health，下次代码路径触发的快照会变 18+loyalty。

## 修法（对齐 _save_current 口径）
take_daily_snapshot 改为：
1. `raw = get_current()`（18 维 + loyalty）
2. `scores = self._clamp_scores(raw)` → 仅 18 维 clamped（丢 loyalty）
3. health：`raw.get(health)`，缺则 `_read_stored_health(person_id)`，clamp 后补回 scores
4. `total = get_total_with_bonus(person_id, scores)`（先补 health 再算总分，与 _save_current 同序）
5. dumps(scores) → 18 维 + health，无 loyalty

## 验证证据
- TDD 临时库：`_save_current(p, {18 维:55, health:60})` 后 `take_daily_snapshot(p)`，断言快照 scores_json 键集合 = WEIGHTS(18) ∪ {health}，无 loyalty；health=60.0，total=56.2。✓
- py_compile affection_engine.py OK。
- 单测（只跑相关文件）：test_affection_engine + test_loyalty_engine + test_task_engine_dual_track 合计 **66 passed**。
- 蛋卷快照数据层：R5 补的快照（2026-11-03/73.9）本就从 current_affection.scores_json 复制，已是正确形状（18+health），无需重写。

## 备份与 SHA256
- .bak：services/affection_engine.py.bak_20261103_r6_snapshot
- 前（.bak）：`9A1EF1A4FE9809F8F119565D3F56E07B4BCE08FE6E198664725CC76BBFBEFD01`
- 后：`F7BF33643379AAB1DB7E360F993056050CD0A55D309A66EF70D9FB071E784B76`
