# F-R2-7 修复记录：deception_detector 的 person_id 空串问题

- 日期：2026-11-03（第 2 轮轮询）
- 唯一改动文件：`services/deception_detector.py`
- 工程根：`F:\LoveAI_Portable\LoveAI-v2`

## 1. 问题与根因

`detect_slip_events(messages)` 原先**不接收 person_id**，而是从每条消息 dict 里
`m.get("person_id", "")` 取归属。而主调用方 `analysis_orchestrator._load_recent_messages`
的 SQL 是：

```sql
SELECT direction, content, created_at FROM chat_messages WHERE person_id=:pid ...
```

返回行**只有 direction/content/created_at 三列，不带 person_id 键**。
于是 `m.get("person_id","")` 恒等于空串，所有露馅事件都以 `person_id=''` 落库，
按人查询全丢。

DB 实测（只读勘察）：`deception_events` 共 **6193 行，person_id 全部为空串**
（较工单登记的 5907 行又有增长）。按类型分布：

| event_type | 空串行数 |
|---|---|
| late_night | 5182 |
| interest_reaction | 592 |
| thirdparty_badmouthing | 419 |

## 2. 复现（TDD）

用临时 sqlite 库构造一条缺 person_id 的 received 深夜消息调用 `detect_slip_events`：

```
返回事件数: 1
  event.person_id = '' | type = late_night
DB deception_events 行:
  DB row person_id = '' | type = late_night   ← 复现空串落库
```

## 3. 备份与校验

### 3.1 代码文件
- 原文件备份：`services/deception_detector.py.bak_20261103_r2_deception`
- 修改前 SHA256：`7967D6C5F78F5CFC4E75E42A7E3BFEB193A97A964F761CC074F64A31C27953AE`
- 备份文件 SHA256（与原文件一致，校验通过）：同上
- 修改后 SHA256：`2DA4B3200998E19BCC856272A69E044A7720629E151E9F2B5201948006F0567E`

### 3.2 主库（回填前备份）
- 备份：`work_logs/loveai.db.bak_20261103_r2_deception`
- 回填前 loveai.db SHA256：`BDD0DA0C7B9173AE094378CA2B8C0435437986D2C4ADF56A571D0189E9D64624`
- 备份 SHA256（一致，校验通过）：同上
- 回填后 loveai.db SHA256：`616814FA878848614A9F213C69A50F42585B3F4FACF4A5997DB95AC1FAEFEAF0`

## 4. 修复内容（最小改动，仅本文件）

采用「与现有数据流一致」的方案：`analyze(person_id, messages)` 本就持有权威
person_id，把它显式传入 `detect_slip_events`；该函数再按 权威入参 → 消息 dict
自带 person_id 的优先级解析，两者皆空则**跳过 INSERT 并打 warning**（事件仍进入
返回列表，供内存风险评估，不影响 assess_risk 的 slip_events 维度）。

改动点（`services/deception_detector.py`）：

1. **`detect_slip_events` 签名**（约 :855）：
   `def detect_slip_events(self, messages, person_id: Optional[str] = None)`
   并补 docstring 说明 person_id 权威来源与空串不落库策略。
2. **事件归属解析**（约 :912）：
   ```python
   pid = (person_id or "").strip() or str(m.get("person_id", "") or "").strip()
   event = { "person_id": pid, ... }
   ```
3. **空串跳过入库**（约 :924）：
   ```python
   if self.db is not None:
       if not pid:
           logger.warning("露馅事件缺少 person_id，跳过入库 event_type=%s content=%r", ...)
           continue
       try: self.db.execute("INSERT ...", {"pid": pid, ...})
   ```
4. **analyze 主入口传参**（约 :1332）：
   `events = self.detect_slip_events(msgs, person_id=person_id)`

未改枚举、未改其他方法签名；既有测试 `tests/test_deception_detector.py` 全部用
`DeceptionDetector(None)`（不写库）且只断言 event_type/classification，行为不变。

## 5. 验证证据

### 5.1 py_compile
`python -m py_compile services/deception_detector.py` → **OK**。

### 5.2 临时库三场景断言（全过）
```
A) 缺 person_id（直接调用，消息也不带）→ 事件仍返回(person_id='')，DB 0 行（不再落空串）
   WARNING services.deception_detector: 露馅事件缺少 person_id，跳过入库 event_type=late_night ...
B) 传 person_id='P1'（analyze 路径）→ DB 行 ('P1',)
C) 消息自带 person_id='P2'（回退路径）→ DB 行 ('P1',), ('P2',)
ALL ASSERTIONS PASSED
```

### 5.3 既有单测回归
`pytest tests/test_deception_detector.py -q` → **19 passed in 1.58s**。
（按约束未跑全量 pytest、未跑 GUI。）

## 6. 历史 5907/6193 行空串数据处置

工单允许「若能与 chat_messages 可靠 join 则回填，否则不擅自回填」。
实测 join 键与原始写入逻辑完全一致：写入时 `detected_at = _parse_dt(_msg_time(m))`，
而 `_msg_time` 首读 `created_at`；`content = text.strip()[:120]`。故用
`deception_events.detected_at = chat_messages.created_at` 且
`substr(chat_messages.content,1,120) = deception_events.content` 且
`chat_messages.direction='received'`（事件只从 received 消息产生）做 join。

只读勘察结论：
- 可精确匹配到非空 person_id 的空串行：**5574 / 6193**；
- 匹配到**多个不同 person_id** 的歧义行：**0**；
- 同时匹配到 sent/received 双向的行：**0**；
- 故唯一可回填（received + 单 person）行数：**5574**。

据此执行了回填（事务 UPDATE，已先备份主库并记录 SHA256）：

```
回填前空串行数: 6193
UPDATE 影响行数: 5574
回填后空串行数: 619
回填后 person_id 分布 top: 0d3d74cd=5430, ''=619, wx_wxid_6bmv0d6wv4o721=25, ...
```

- **已回填 5574 行**（依据：时间戳+前120字内容精确匹配、单 person、direction=received，
  歧义 0；主体为 person `0d3d74cd` 5430 行，其余为小号联系人）。
- **保留空串 619 行**：无法精确匹配到 chat_messages（多为 detected_at 落到
  `datetime.now()` 兜底、或消息来自其他加载器/内容被改写），归属无法确证，按工单
  要求**不擅自回填**，留待后续人工或更稳证据处理。

## 7. 顺带勘察：risk_level 枚举一致性（第 3 轮预告项）

结论：**确属跨文件契约不一致，不在本文件内强行修，仅报告位置与结论。**

- `services/data_pool.py:42` 的 `deception_risk` 契约：
  `enum = {"risk_level": ["低", "中", "高", "观察"]}`。
- 本文件 `analyze()` 顶层 `risk_level` 由 `_level_and_recommendation`（:828）产出：
  **低 / 中 / 高 / 极高**，数据不足时为 **"未知"**（:740/:1249/:1281/:1365）。
  → 与 data_pool 枚举相比：多出 `极高`、`未知`；从不产出 `观察`。
- 本文件嵌套字段 `unwarranted_attention.risk_level` 用的是**英文**
  `low / medium / high / critical`（:1195-1207，默认 `low` :1225）。

为什么不在本文件内修：
1. 顶层 `极高` 被下游显式门控：`analysis_orchestrator.py:405` 与 `:1252` 均判断
   `risk_level in ("高","极高")`；`strategy_advisor.py:1053`、`task_engine.py:681`、
   `digital_twin.py:921` 默认读 `"未知"` 哨兵。改本文件词汇会破坏这些既有分支语义。
2. 真正经 `data_pool.write` 落 `deception_risk` 字段的值，会被
   `persona_analyzer.py:855-867` 在校准时**改写为 `观察` / `正常`**，
   并不直接携带本文件的 `低/中/高/极高`。即顶层 risk_level 走的是
   `deception_result` dict 通道，而非 data_pool 枚举通道。
3. 嵌套 `unwarranted_attention.risk_level` 的英文值有其消费方
   `strategy_advisor.py:1233`（`uw.get("risk_level","low")`），英文是该字段的
   既定语汇契约，改中文会击穿该消费方。

处置：保持本文件现状，登记为跨文件待统一项（建议后续在 data_pool 契约或
strategy/orchestrator 消费侧做一次口径对齐，而非单独改 deception_detector）。

## 8. 交付清单

- 改动文件：`services/deception_detector.py`（person_id 入参解析 + 空串跳过入库 + analyze 传参）
- 代码备份：`services/deception_detector.py.bak_20261103_r2_deception`
- 主库备份：`work_logs/loveai.db.bak_20261103_r2_deception`
- 回填：deception_events 空串 person_id 6193 → 619（回填 5574，歧义 0）
- 验证：py_compile OK；临时库三场景断言全过；`tests/test_deception_detector.py` 19 passed
