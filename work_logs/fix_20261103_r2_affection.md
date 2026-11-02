# F-R2 好感度两处一致性修复（2026-11-03）

唯一所有权文件：`app/service_facade.py` + `services/game_system.py`。
`llm_gateway.py` 仅只读参考，未改；冻结区未碰；未跑 GUI、未跑全量 pytest。

## 修复项

### F-R2-1（P1）切人不重置 game_system 单例
- **位置**：`app/service_facade.py:934 switch_person`，新增 :944-951。
- **问题**：`switch_person` 只 `_set_active_person_id` + 发 `person_switched` 信号，从不调
  `services/game_system.py:317 reset_game_system()`（该函数此前全工程 0 调用）。
  导致切人后 `get_game_system()` 仍返回旧人单例，`llm_gateway` 注入的
  `gs.get_dialogue_context()` 仍是旧人分数。
- **改法**：`_set_active_person_id(person_id)` 成功后，局部 import 并调 `reset_game_system()`，
  下次 `get_game_system()` 按新 `active_person_id` 重新 `load_from_db()`。整段 try/except 静默降级。

### F-R2-2（P1）record_interaction 只改内存不回写 DB
- **位置**：`services/game_system.py:199 record_interaction`（改），新增 :232 `_writeback_affection_delta`。
- **问题**：`record_interaction` 只 `add_affinity/add_intimacy/add_trust` 改内存，从不写
  `current_affection`。`service_facade.analyze_chat` 每轮调一次 → 聊几十句内存 90+/100，
  DB `current_affection.total_score` 仍停在旧值，prompt 注入分数与真实严重不符。
- **改法**：
  1. `record_interaction` 先记录加之前的 `affinity/intimacy/trust`，加完后用
     **`内存加后 - 加前`** 作为“实际生效增量”（被 0-100 钳制后增量可能为 0，避免写脏）。
  2. `_writeback_affection_delta(da, di, dt)` 短事务（`BEGIN IMMEDIATE` + `PRAGMA busy_timeout=5000`，
     GUI 可能占用库）按 **增量语义 DB += delta** 回写：
     - `total_score = total_score + da`（钳制 0-100）；
     - `scores_json.intimacy += di`、`scores_json.trust += dt`（钳制 0-100）。
  3. 任何异常静默降级（仅内存生效），绝不影响主对话。

## 表结构核对（重要取舍）
`current_affection` 表实际列只有 `person_id(PK) / scores_json(TEXT) / total_score(REAL) / updated_at(TEXT)`，
**没有独立的 intimacy/trust 列**。因此任务描述里的“UPDATE intimacy/trust”落地为
`scores_json` 内 `intimacy` / `trust` 两个维度键（与 `affection_engine` 18 维一致，
`load_from_db` 本来就读这两个键）。

## 取舍说明（与 affection_engine 精确分的关系）
- 精确分来源是 `services/affection_engine.py:_save_current`（:607 `INSERT OR REPLACE` 整行覆盖，
  18 维加权）。在 `analyze_chat._worker` 里执行顺序为：
  (1) `_update_affection_from_analysis` → affection_engine 写精确整行；
  (2) `get_game_system().record_interaction(...)` → 本次新增的增量回写。
- 因此每轮 game_system 的粗粒度增量是**叠加在精确分之后**的一个小“互动推进”，
  下一轮 affection_engine 重算时会 `INSERT OR REPLACE` 整行覆盖（不会重复累计）。
- 本修复的目标是“DB 与内存不脱节”：在隔离验证（不经过 affection_engine）下，
  DB `total_score` 与内存 `gs.affinity` 逐次锁步（验证差值 = 0.000）。
  与精确分模型并存时，二者是“精确校准 + 粗粒度实时推进”的叠加关系，符合任务预期。

## 备份与 SHA256
- `app/service_facade.py`
  - before SHA256：`4CE696C686FBEF433D7ABB25DA651AD6FFF9E751CDEED02CF4F1BB8423AEBEF0`
  - after  SHA256：`8DDE776F73A15B3EF364BCC432EA27BFC5FA6B59E3482EFD62AE583908367597`
  - 备份：`app/service_facade.py.bak_20261103_r2_affection`（与 before 一致，已校验 match）
- `services/game_system.py`
  - before SHA256：`76FB2C5FB1D7F8DDFEB01498CEF91621C60E4B307347029E5C52F64B6D701A4A`
  - after  SHA256：`CD02A9F7FA29603A4EEB0FC4812F8D827121CF42E3577684263B12EB62C52020`
  - 备份：`services/game_system.py.bak_20261103_r2_affection`（与 before 一致，已校验 match）

## 复现脚本
`work_logs/_repro_r2_affection.py`。
为不污染生产库，整体在 `data/loveai.db` 的临时副本上跑（monkeypatch
`services.game_system._resolve_db_path` → 副本；ServiceFacade 的 db 也指向副本；
副本里临时造两个 `is_active=1` 对象：A=蛋卷 0d3d74cd、B=person_a2977730d6a0 记 33.3）。

### 修复前输出（复现 bug）
```
BASELINE A(蛋卷): total_score=68.000 intimacy=88.530 trust=67.870
after switch B: gs.person_id=0d3d74cd gs.affinity=68.000
F-R2-1 VERDICT: FAIL(切人后仍是旧人分数=0d3d74cd)
...
start: gs.affinity(mem)=68.000 intimacy=88.530 trust=67.870
DB before: total_score=68.000
end:   gs.affinity(mem)=87.000 intimacy=100.000 trust=100.000
DB after: total_score=68.000 intimacy=88.530 trust=67.870
|gs.affinity - DB.total_score| = 19.000
F-R2-2 VERDICT: FAIL(DB与内存偏差 19.000)
OVERALL: FAIL
```
（切 B 后日志无第二条“game_system 已从 DB 加载好感度”。）

### 修复后输出（验证通过）
```
BASELINE A(蛋卷): total_score=68.000 intimacy=88.530 trust=67.870
after switch A: gs.person_id=0d3d74cd gs.affinity=68.000
INFO game_system 已从 DB 加载好感度：person=person_a2977730d6a0 total=33.3 stage=friend
after switch B: gs.person_id=person_a2977730d6a0 gs.affinity=33.300
F-R2-1 VERDICT: PASS(切人后按新人重载)
...
start: gs.affinity(mem)=68.000 intimacy=88.530 trust=67.870 stage=close
DB before: total_score=68.000
end:   gs.affinity(mem)=87.000 intimacy=100.000 trust=100.000
DB after: total_score=87.000 intimacy=100.000 trust=100.000
|gs.affinity - DB.total_score| = 0.000
F-R2-2 VERDICT: PASS(DB≈内存)
蛋卷非 stranger/0: True | stage = lover 爱人
OVERALL: PASS
```
关键证据：切 B 后日志**再次出现**“game_system 已从 DB 加载好感度：person=...total=33.3”；
10 次互动后 DB total_score 与内存 affinity **差值 = 0.000**（容差 ≤1.0 满足）。

## 其他校验
- `py_compile app/service_facade.py services/game_system.py` → OK。
- 生产库只读复核（`work_logs/_verify_prod_untouched.py`）：active_person_id=0d3d74cd，
  total_score=68.0、intimacy=88.53、trust=67.87、updated_at=2026-11-02 18:49:08，
  与修复前一致——复现跑在临时副本，**生产库零污染**。蛋卷非 stranger/0 语义保持（close/亲密）。
