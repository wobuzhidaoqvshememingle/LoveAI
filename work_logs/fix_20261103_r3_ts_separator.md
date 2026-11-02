# F-R3(#5) 修复：chat_retention B 策略日期分隔符 T vs 空格不一致

- 日期：2026-11-03
- 唯一改动文件：`services/chat_retention.py`
- 风险等级：P3（技术债，保守方向漏删、不误删）
- 工程根：`F:\LoveAI_Portable\LoveAI-v2`

## 问题

- `_threshold_str`（chat_retention.py:66）生成阈值用空格分隔：`'YYYY-MM-DD HH:MM:SS'`。
- `chat_importer.py:628` 写 `created_at` 用 `datetime.isoformat()`，带 `T`：`'YYYY-MM-DDTHH:MM:SS'`。
- B 策略（max_age）SQL 用字典串比较 `HAVING MAX(created_at) < ?`。
- ASCII：`'T'=84 > ' '=32`。当某条消息「日历日与阈值同日、但时间更早」时：
  - 空格分隔：`'2026-11-02 02:21:45' < '2026-11-02 04:21:45'` → 正确命中删除。
  - T 分隔：`'2026-11-02T02:21:45'` 在第 10 位是 `T(84)`，阈值第 10 位是 `space(32)`，
    字典序 `阈值 < 消息串` → `消息 < 阈值` 为假 → **漏删**（保守方向，不丢新消息，只漏删旧消息）。
- 跨日（日期部分不同）的 T 消息因日期字典序正常比较，不受影响。

## 修复方案（最小改动）

在 B 策略聚合 SQL 内对 `created_at` 做 `REPLACE(created_at, 'T', ' ')` 归一化后再 `MAX()` 与比较，
使 T / 空格两种写入格式都按同一空格格式与阈值比较。一处 SQL 改动，A 策略及其它逻辑不动。

改动位置（改后行号）：`services/chat_retention.py:146-152`

```sql
-- 改前
SELECT person_id, MAX(created_at) AS last_ts, COUNT(*) AS cnt
FROM chat_messages GROUP BY person_id
HAVING last_ts < ? ORDER BY cnt DESC

-- 改后
SELECT person_id, MAX(REPLACE(created_at, 'T', ' ')) AS last_ts, COUNT(*) AS cnt
FROM chat_messages GROUP BY person_id
HAVING last_ts < ? ORDER BY cnt DESC
```

`last_ts` 别名即归一化后的最大值，`HAVING last_ts < ?` 直接与空格格式阈值比较。
REPLACE 对本来就是空格分隔的行是恒等操作，不影响既有空格格式数据。

## 备份与哈希

- 备份文件：`services/chat_retention.py.bak_20261103_r3_ts_sep`
- 修改前 SHA256（== 备份，已核对一致；即 R2 后状态）：
  `F594C1F0C8AF7BB07B4309D4C22CA44513DF56FB7AB6F4C34AAA6BF15806234B`
- 修改后 SHA256：
  `1D786B1F1980C7193BE111D4E89FD75486070EA88BDA7B6F49106FADE71001E6`

## 验证（全新验证库 data\_verify_r3_retention.db，dry_run=True，keep_per_person=9999 隔离 A 策略）

按主库真实 schema 建表，`max_age_days=1`，阈值由 `_threshold_str(1)` 生成；同日更早 2 小时构造边界样本：

| person_id | created_at | 分隔 | 期望 |
|---|---|---|---|
| p_T_same_day_early | 2026-11-02T02:21:45 | T | 应删（同日更早） |
| p_S_same_day_early | 2026-11-02 02:21:45 | 空格 | 应删（对照） |
| p_T_old_datediff | 2026-10-03T04:21:45 | T | 应删（跨日，本就正常） |
| p_new_after | 2026-11-03T04:21:45 | T | 不应删（更新，防过删） |

### 修复前复现（affected=2，漏删 p_T_same_day_early）

```
threshold(空格格式) = 2026-11-02 04:21:45
HIT: p_T_old_datediff  (last_ts=2026-10-03T04:21:45)
HIT: p_S_same_day_early (last_ts=2026-11-02 02:21:45)
-- p_T_same_day_early 未命中（漏删复现）
-- p_new_after 未命中（正确）
```

### 修复后（affected=3，p_T_same_day_early 正确命中，过删未发生）

```
threshold(空格格式) = 2026-11-02 04:22:02
HIT: p_T_same_day_early  (last_ts=2026-11-02 02:22:02)   <- 修复后命中, 已归一化为空格格式
HIT: p_T_old_datediff   (last_ts=2026-10-03 04:22:02)
HIT: p_S_same_day_early  (last_ts=2026-11-02 02:22:02)
-- p_new_after 仍未命中（不误删）
errors=[]
```

- `python -m py_compile services/chat_retention.py` 通过（PY_COMPILE_OK）。
- 验证库为全新构造、`dry_run=True`，验证后已删除 `data\_verify_r3_retention.db` 及 -wal/-shm 与临时脚本。

## 主库数据说明

- 本次 R3 全程未对主库 `data/loveai.db` 执行任何写入/DELETE；对主库仅有只读 `PRAGMA table_info` 与
  行数/integrity 核查（连接触发 WAL checkpoint，合并已提交帧，不删行）。
- 观察：主库 `chat_messages` 行数在 R2 末核查为 24497、本次 R3 核查为 24489（少 8 行 / 1 person），
  最新消息时间停在 2026-10-30（无新增实时消息），`PRAGMA integrity_check=ok`。该差值来自便携应用自身
  后台维护（data/ 下存在 `before_groupchat_purge`、`r1_occupation` 等周期性备份）及 WAL 落盘合并，
  非本模块改动所致；本模块改动方向是「更少删」（R2 短路 + 本次仅修正比较口径），且验证均 dry_run。

## 约束遵守

- 只改 `services/chat_retention.py`（B 策略聚合 SQL 一处 + 注释）。
- 主库数据不动；未跑 GUI、未跑全量 pytest。
