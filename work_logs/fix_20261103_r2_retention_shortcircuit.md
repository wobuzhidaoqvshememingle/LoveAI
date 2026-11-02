# F-R2-11 修复：chat_retention keep_per_person=0 / max_age_days=0 全删语义短路

- 日期：2026-11-03
- 唯一改动文件：`services/chat_retention.py`
- 风险等级：P2
- 工程根：`F:\LoveAI_Portable\LoveAI-v2`

## 问题

`run_chat_retention` 中两条策略在参数为 0 时语义是「全删」而非「关闭」：

- A 策略（每 person 保留 N 条）：SQL `MAX(0, cnt - keep_per_person)`，当 `keep_per_person=0` 时
  `will_delete = cnt`，即每个有消息的 person 全部行都会被删。
- B 策略（旧会话整组删除）：`threshold = now - max_age_days`，当 `max_age_days=0` 时
  `threshold = now`，`HAVING MAX(created_at) < now` 对所有 person 恒真，命中全部 person。

当前主路径默认 `enabled=False / keep=0 / max_age=0` 兜住了风险；但一旦把 `enabled` 配成 true
且这两值留 0（或手动改 config），`chat_messages` 会被清空。

## 修复方案（最小改动）

入口处新增两个独立开关，`<=0` 即短路为「禁用该策略」，不删任何行，日志说明「策略已禁用」；
两个策略互不影响。分支内部 SQL/删除逻辑一行未动。

改动位置（改后行号）：

- `services/chat_retention.py:124-127` — 新增开关：
  ```python
  keep_enabled = keep_per_person > 0
  max_age_enabled = max_age_days > 0
  ```
- `services/chat_retention.py:143-162` — B 策略查询包进 `if max_age_enabled:`，
  `else` 打 `B策略已禁用：max_age_days=%d <= 0（不删除任何旧会话）`。
- `services/chat_retention.py:194-212` — A 策略查询包进 `if keep_enabled:`，
  `else` 打 `A策略已禁用：keep_per_person=%d <= 0（不删除任何每会话消息）`。

短路后 `old_persons=[]` / `per_person_rows=[]`，后续删除循环 targets 为空，天然删 0 行。

## 备份与哈希

- 备份文件：`services/chat_retention.py.bak_20261103_r2_retention_shortcircuit`
- 修改前 SHA256（== 备份 SHA256，已核对一致）：
  `942D8C85D3810A88100E9A4221157A69B411229B36A535FB1BE1A7A55D050713`
- 修改后 SHA256：
  `F594C1F0C8AF7BB07B4309D4C22CA44513DF56FB7AB6F4C34AAA6BF15806234B`

## 复现（修复前，副本库 data\_verify_r2_retention.db，dry_run）

副本基线：`chat_messages` 总行数 = 24497，distinct person = 86。

调用 `run_chat_retention(db_path=副本, keep_per_person=0, max_age_days=0, dry_run=True)`：

```
[chat_retention] B策略命中 86 个旧会话（<2026-11-03 03:26:44），共 24497 行（dry_run=True）
[chat_retention] A策略将删除 24497 行（每 person 保留 0，dry_run=True）
per_person_top[0] = {person_id:'0d3d74cd', total:11608, will_delete:11608}
old_sessions_top[0] = {person_id:'0d3d74cd', last_ts:'2026-10-13 15:34:43', rows:11608}
```

=> 确认修复前 keep=0/max_age=0 会算出「全删 24497 行」。

## 验证（修复后，同一副本库，dry_run）

### 用例1：keep_per_person=0, max_age_days=0

```
[chat_retention] B策略已禁用：max_age_days=0 <= 0（不删除任何旧会话）
[chat_retention] B策略命中 0 个旧会话，共 0 行（dry_run=True）
[chat_retention] A策略已禁用：keep_per_person=0 <= 0（不删除任何每会话消息）
[chat_retention] A策略将删除 0 行（每 person 保留 0，dry_run=True）
REPORT: B affected_old_sessions=0, B old_sessions_top=0, A per_person_top=0, errors=[]
```

=> 两条策略均短路，0 行将删。修复目标达成。

### 用例2：keep_per_person=500, max_age_days=180（正常启用路径）

```
[chat_retention] B策略命中 0 个旧会话（<2026-05-07 03:27:36），共 0 行
[chat_retention] A策略将删除 11108 行（每 person 保留 500，dry_run=True）
REPORT: A per_person_top=1 -> [{person_id:'0d3d74cd', total:11608, will_delete:11108}]
```

=> 启用路径行为与原 SQL 一致：只有超阈值 person（11608-500=11108）命中；其余 85 个 person
均 ≤500 行不删；B 策略 threshold=2026-05-07，最老会话在 2026-09，故命中 0。分支内部逻辑未动。

### 其它

- `python -m py_compile services/chat_retention.py` 通过（PY_COMPILE_OK）。
- 副本最终行数仍为 24497（dry_run 不写库）。
- 主库 `data/loveai.db` 全程未写；验证副本及 -wal/-shm 验证后删除。

## 约束遵守

- 只改 `services/chat_retention.py`。
- 验证一律用副本库 `data\_verify_r2_retention.db`（dry_run=True），未跑真删。
- 未碰冻结区、未跑 GUI、未跑全量 pytest。
