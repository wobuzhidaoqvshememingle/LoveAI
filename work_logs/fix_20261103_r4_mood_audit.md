# fix_20261103_r4_mood_audit — W5#3 mood None confidence / W5#4 +6.0 断档 / W5#6 stage_log / R4-F first_run 回写

日期：2026-11-03（第4轮 r4）
改动文件：services/mood_service.py、services/affection_engine.py
约束遵守：config.json 只读未改；game_system.py / config_service.py / app/* 未改；未跑全量 pytest。

---

## 1. W5#3 mood_service confidence None 解引用（已修）

- 位置：services/mood_service.py:321（get_mood_analysis_context）。
- 病灶：`置信度：{int(current['confidence'] * 100)}%`；当 mood_records.confidence 为 NULL（历史脏数据）时 `None * 100` → TypeError。
- 最小改：`int((current.get('confidence') or 0) * 100)`。
- 验证：临时库插一条 confidence=NULL 的 mood_records，调用 get_mood_analysis_context 不再崩，输出 `置信度：0%`。

## 2. W5#4 affection_events +6.0 跳变断档（勘察结论：外部路径，登记不修）

- 现象：蛋卷 affection_events id=30（62.1→62.1，decay）到 id=33（68.1→68.0，decay）之间，total 从 62.1 跳到 68.1（+6.0），中间无事件行。
- 勘察定位：写 current_affection 但不写 affection_events 的路径是 **services/game_system.py:232 `_writeback_affection_delta`**（F-R2-2 引入）。它在 record_interaction 里按内存增量 `UPDATE current_affection SET total_score=:t, scores_json=:sj`（短事务 BEGIN IMMEDIATE + busy_timeout=5000），**刻意不写 affection_events**（注释：内存累加 + DB 增量回写，任何失败静默降级）。
- 结论：该文件不在本轮所有权（本轮只改 mood_service.py + affection_engine.py）。+6.0 = R2 修复后首轮 record_interaction 回写 62.1→68.1 类增量，属已知设计取舍（游戏化内存分与好感表对齐，不进审计链）。
- 登记：审计链缺口如实记录；建议组 D / game_system owner 在 `_writeback_affection_delta` 成功提交后补一条 `event_type='interaction_writeback'` 的 affection_events 行（含 delta=da）。本轮不改。

## 3. W5#6 affection_stage_log 未记蛋卷 6→7 跃迁（代码补 + 数据已齐）

- 表结构：affection_stage_log(id PK / person_id / stage_from / stage_to / score_at / changed_at)，与 affection_events 不重复（轻量阶段跃迁，供勋章/UI 高亮）。
- 写路径：`_maybe_log_stage_up(person_id, before, after)`，原在 update_from_message / add_bonus / record_milestone 调用；**recalculate_from_history 漏调**。
- 代码补（affection_engine.py）：在 recalculate_from_history 的 recalc 事件之后补 `self._maybe_log_stage_up(person_id, total_before, total_score)`，保证未来重算跨阶段也落 stage_log。
- 数据：蛋卷历史 6→7 行已存在（id=13，stage_from=6, stage_to=7, score_at=73.9, changed_at='2026-11-02 20:22:30'，与 affection_events id=62 recalc 68.0→73.9 对应）。勘察时已在表中，无需补插。
- 判断：代码补（根治未来），数据已齐（历史行已落）。

## 4. R4-F config.json first_run 被回写为 True（勘察结论：应用运行时行为，登记不修）

- 现状：config.json app.first_run = True，mtime=2026-11-03 01:02:46（与夜间维护 loveai.db.bak_nightmaintain_20261103_011418 同期），app.version=3.1.0（非模板默认 2.0.0，故非全新默认配置）。
- 写回方勘察：
  - 唯一把 first_run 置 False 的代码：services/config_service.py:125 `set_first_run_done()` → `set('app.first_run', False)`，由 service_fade.py:5897 `complete_onboarding` RPC 调用。
  - GUI onboarding 完成时（app/widgets/main_window.py:334）写的是**顶层 `onboarding_done=True`**，**不是** `app.first_run=False`；另有 app/widgets/onboarding.py 基于独立 marker 文件判首启。
  - settings_dialog.py 保存设置时大量 `cfg.set(...)`，每次都触发 `ConfigService._save()` 全量重写 config.json；这些 set 都不碰 app.first_run，故内存里 first_run 维持默认 True 并被反复落盘。
  - runtime_paths.ensure_default_config() 仅在 config.json 不存在时从模板复制（现文件存在，提前 return），不是写回方。
- 结论：app.first_run 字段对 GUI 流程而言是**半废弃**（实际首启判定走 marker 文件 + onboarding_done）。任何设置保存都会把内存里的 first_run=True 重写回文件。这是应用运行时行为，非本轮所有权内 bug。
- 登记：config.json 本轮只读未改；建议 config_service owner 将 first_run 与 marker/onboarding_done 对齐（或废弃 app.first_run）。本轮不改。

---

## 5. 备份与 SHA256

### .bak 路径
- services/mood_service.py.bak_20261103_r4_mood
- services/affection_engine.py.bak_20261103_r4_audit

### SHA256（前=.bak；后=改动后）

| 文件 | 前（.bak） | 后 |
|---|---|---|
| services/mood_service.py | `39922BCD1CF6B75836C865E17592C27816306260B351DF5903F09333309867E2` | `720F8D185DCE6F135565F6401A9098D5C1F950FF6D1FFFFE23AEBEF48F9C3082` |
| services/affection_engine.py | `73B49A217483A7268250249F9745D673D003AE8FC30B68FD0625D357EB88DB7D` | `9A529EFB1FE107B59CA3CB38B5E20A1237F5B4DA5048E99BABBB445C66F324AE` |

（affection_engine.py 的 .bak 即 r2 改动后哈希，与 r2 交付一致。）

## 6. 验证证据

- W5#3：临时库 confidence=NULL → get_mood_analysis_context 输出 `置信度：0%`，无 TypeError。
- W5#6：recalculate_from_history 现已调 _maybe_log_stage_up；蛋卷 stage_log 已有 id=13（6→7 @ 73.9）。
- py_compile：mood_service.py、affection_engine.py 均 OK。
- 单测（只跑相关文件）：tests/test_affection_engine.py + test_loyalty_engine.py + test_task_engine_dual_track.py 合计 **66 passed**，无失败。
- W5#4 / R4-F：勘察结论见上，未改外部文件。
