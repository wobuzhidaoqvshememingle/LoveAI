# fix_20261103_r6_dual_scoring — game_system 随机增量泄漏权威分隔离

日期：2026-11-03（第7轮 #1，P2）
改动文件：services/game_system.py（仅 `_writeback_affection_delta`）
约束遵守：只改 game_system.py；service_facade.py 未改；蛋卷聊天行未动；冻结区未碰；未跑全量 pytest。

---

## 勘察结论（random 来源）
两套打分模型写 current_affection 同一行：
1. **权威路径**：service_facade.py:1203 `_update_affection_from_analysis` → affection_engine.update_from_message（推理层确定性写分）。
2. **随机路径**：service_facade.py:1209 `record_interaction(chat_text,"")` → game_system：
   - `add_affinity(random.randint(1,3))`（:209）
   - 亲密关键词 `add_intimacy(random.randint(2,5))`（:214）
   - 信任关键词 `add_trust(random.randint(2,5))`（:219）
   - 再 `_writeback_affection_delta(da,di,dt)` → UPDATE current_affection.total_score += da、scores_json.intimacy/trust += di/dt（F-R2-2 既有）。

即权威重算写完后，record_interaction 又把随机 1~3 叠加进权威 total_score → 随机泄漏（非 R5 引入，F-R2-2 既有；R5 审计行使其重启后显性化）。

## 修法（写域隔离，改动面最小）
- current_affection 权威行**只由 affection_engine.update_from_message 写**（确定性）。
- game_system 内存侧（affinity/intimacy/trust）保留随机 bump 作游戏手感展示。
- `_writeback_affection_delta` 不再 UPDATE/INSERT current_affection，改为 `load_from_db()` 把内存重载到权威 DB 值 → 内存=权威库口径，且无随机泄漏。
- R5 在本方法内补的 interaction_writeback 审计行随之移除（不再写随机，故无需该审计行）。
- 未改 service_facade.py（保持 1203 权威写 + 1209 record_interaction 调用顺序）。

## 验证证据
- TDD 临时库：current_affection=(total=68.1, scores={intimacy:60,trust:70})，load_from_db 后连续 5 次 record_interaction（含「宝贝/想你/秘密」触发随机 bump），断言：
  - total_score 仍 68.1（无 +random(1~3)）；
  - scores_json 不变（intimacy/trust 无 +random(2~5)）；
  - affection_events 未新增 interaction_writeback 行。✓
- py_compile game_system.py OK。
- 单测（只跑相关文件）：test_affection_engine + test_loyalty_engine + test_task_engine_dual_track 合计 **66 passed**。

## 备份与 SHA256
- .bak：services/game_system.py.bak_20261103_r6_dualscoring
- 前（.bak）：`01C79B420DB4839E6374EE1D7FC1CFB6A94651F4C2C90382B04D7F5AC179FF20`
- 后：`4FB4B172F2A10ECB7E504792B96EACEC6C45279D73F03C9420D1831B97D0AF2A`
