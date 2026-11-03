# R6 勘察B — 核心代码新 bug 扫描报告

> 扫描时间：2026-11-03
> 范围：R5 修复之外，核心链路新 bug（数据 vs 代码口径不一致 / 下游未消费新字段 / 验收口径潜在破坏点）
> 约束：只读，未修改任何文件/DB
> 工程根：F:\LoveAI_Portable\LoveAI-v2

---

## 一、问题清单

### P1-1：affection_events 事件链存在 6.0 分未记录跳变（审计链不自洽）

- **位置**：`affection_events` 表，person_id='0d3d74cd'
- **证据**：
  - id=30（2026-11-02 16:32:12）：decay，total_after=62.1
  - id=33（2026-11-02 18:49:08）：decay，total_before=68.1
  - 中间 **6.0 分跳变无对应事件记录**
  - 全表蛋卷仅 8 条事件（7 decay + 1 recalc），无 message/bonus/interaction_writeback 类型事件
- **为什么是 bug**：好感度审计链要求 total_before(N) = total_after(N-1)，但此处断裂 6.0 分。`get_total_with_bonus()` 动态加 `_get_relation_bonus()`，bonus 变化时 total 会跳变但不产生事件，导致审计无法追溯。
- **影响**：好感度变化路径不可追溯，审计链完整性受损。当前 current_affection=73.9 与最后一条 recalc 的 after=73.9 一致（终点正确），但中间过程有缺口。
- **修复建议**：在 `get_total_with_bonus()` 的 bonus 变化时，也写一条 event_type='bonus_change' 的事件；或在 decay/recalc 时同时记录 base_total 和 bonus_total 分列。

---

### P1-2：data_pool deception_risk.risk_level 枚举与下游实际输出不一致

- **位置**：
  - `services/data_pool.py:42` — 定义枚举：`["低", "中", "高", "观察"]`
  - `services/deception_detector.py:846` — `_level_and_recommendation()` 返回 `"极高"`（>80 分时）
  - `services/strategy_advisor.py:1068` — 处理 `"极高"` 分支
  - `services/task_engine.py:2097` — 判断 `risk in ("高", "极高")`
- **证据**：data_pool schema 缺少 `"极高"`，但 deception_detector 在 risk_score>80 时输出 `"极高"`，下游 strategy_advisor / task_engine 均按"极高"分支处理。
- **为什么是 bug**：schema 契约与实际代码脱节。虽然 data_pool 枚举校验是 warning-only（不阻塞写入），但属于"数据 vs 代码口径不一致"——schema 文档说只有 4 档，实际代码有 5 档。
- **影响**：低（当前校验不阻塞，功能正常），但会导致后续基于 data_pool schema 做自动校验/迁移的工具误判。
- **修复建议**：在 data_pool.py:42 的 enum 中补上 `"极高"`：`["低", "中", "高", "极高", "观察"]`。

---

### P2-1：vision_monitor_enabled 配置读取路径不一致

- **位置**：
  - `app/widgets/wechat_preview_panel.py:195` — 读 `cfg.get("vision_monitor_enabled", False)`（**顶层**）
  - `app/application.py:797` — 读 `config.get("wechat.vision_monitor_enabled", False)`（**wechat 子键**）
  - `data/config.json` 实际值：`wechat.vision_monitor_enabled = false`（嵌套在 wechat 下）
- **证据**：wechat_preview_panel 读顶层 key，但 config.json 中顶层不存在 `vision_monitor_enabled`，实际配置在 `wechat.vision_monitor_enabled` 下。
- **为什么是 bug**：当前两者值都是 false，功能上无差异。但如果未来把 `wechat.vision_monitor_enabled` 改为 true，wechat_preview_panel 仍然读不到（会一直取默认值 False），导致视觉监控在预览面板侧不生效。
- **影响**：配置开关不同步，视觉监控功能开关可能失效。
- **修复建议**：统一为 `wechat.vision_monitor_enabled`，修改 wechat_preview_panel.py 的读取路径。

---

### P2-2：build_persona_6layer 取前 200 条 = 最早的 200 条（应为最新）

- **位置**：
  - `services/persona_analyzer.py:4621` — `_raw_texts = [... for m in msgs[:200]]`
  - `services/chat_importer.py:717` — SQL 排序 `ORDER BY created_at`（ASC，最早在前）
- **证据**：
  - chat_importer 按 created_at ASC 拉全量消息传入
  - build_persona_6layer 内部 `msgs[:200]` 取前 200 条 = **最早的** 200 条聊天
  - 蛋卷 11,608 条消息，6 层画像只基于 2026-01-07~2026-01-16 前后的早期聊天
- **为什么是 bug**：画像分析应基于近期行为（反映当前人格），而非历史早期数据。L3/L4/L5 的 love_language / conflict_pattern / triggers 都是从这 200 条早期消息提取的，不能代表当前状态。
- **影响**：6 层人格画像滞后于实际行为变化。L0/L1/L2 影响较小，L3~L5 的行为模式提取会有偏差。
- **修复建议**：改为 `msgs[-200:]`（取最新 200 条），或在函数内部按 created_at DESC 排序后取前 200。

---

### P2-3：chat_retention A 策略默认参数会删除蛋卷 96% 聊天记录（验收基线风险）

- **位置**：`services/chat_retention.py:31` — `DEFAULT_KEEP_PER_PERSON = 500`
- **证据**：
  - 蛋卷 11,608 条消息，keep=500 时 will_delete = 11,108 条
  - 保留率仅 4.3%
  - 验收红线要求"蛋卷聊天 11,608 条"
- **为什么是 bug**：不是代码 bug，是**配置风险**——如果 retention 自动执行且用默认参数，会删除 11,108 条聊天记录，直接破坏验收基线。
- **影响**：验收口径潜在破坏点。当前 retention 未自动跑（需手动触发或 scheduler 调用），但属于"一跑就炸"的高风险配置。
- **修复建议**：
  1. 要么把 keep_per_person 默认值调大（如 5000 或 0=禁用）
  2. 要么在 retention 执行前检查 person_id='0d3d74cd' 等关键人物跳过
  3. 要么在 config.json 中显式配置 `chat_retention.keep_per_person=0`（禁用 A 策略）

---

### P3-1：chat_retention A/B 策略日期归一化不一致（潜在 bug）

- **位置**：
  - B 策略 `chat_retention.py:150` — `MAX(REPLACE(created_at, 'T', ' '))` 做了 T→空格归一化
  - A 策略 `chat_retention.py:242` — `ORDER BY created_at DESC, id DESC` **未做归一化**
- **证据**：当前 DB 中 24,489 条消息全部使用空格分隔（无 T 分隔），0 条含 T。所以当前无实际影响。
- **为什么是 bug**：如果未来导入的数据出现 T 分隔的 created_at（isoformat），A 策略的 ROW_NUMBER 排序会出错——'T'(ASCII 84) > ' '(ASCII 32)，导致同日 T 分隔的消息排序在空格分隔消息之后，可能保留错误的消息。
- **影响**：低（当前数据无 T 分隔，无实际影响），属于潜在隐患。
- **修复建议**：A 策略的 ROW_NUMBER 窗口函数中也用 `REPLACE(created_at, 'T', ' ')` 排序，与 B 策略保持一致。

---

### P3-2：persona_6layer L1 notes 质量粗糙（二进制过滤不完整 + 内容粗糙）

- **位置**：`services/persona_analyzer.py:4623-4625`
- **证据**：
  - 二进制过滤：`re.match(r"^b'[^']*\\x", t)` — 只过滤**开头**是 `b'...\x...` 的字符串
  - L1 notes 只取 `texts[:50]`（50 字符截断）
  - 蛋卷实际 notes 内容：`"你已添加了强制四爱过猛成零，以上是打招呼的消息。 大傻逼 看红包封面..."`
- **为什么是 bug**：
  1. 中间嵌入的二进制垃圾无法过滤（只匹配开头）
  2. notes 包含脏话等不适合入画像的内容
  3. 50 字符截断太短，无实际信息价值
- **影响**：低——L1 notes 是辅助展示用，不影响核心逻辑。
- **修复建议**：
  1. 二进制过滤改为 `if '\\x' in t and t.startswith('b')` 或更通用的垃圾检测
  2. notes 适当加长（如 200~500 字符），并过滤脏话等敏感词

---

## 二、扫描方向逐项结论

### 1. 画像/侧卡链路

- **persona_extraction_full.json 与 DB 一致性**：
  - total_messages=11608 ✓（与 chat_messages 计数一致）
  - occupation=学生（专升本在读）✓（与 persons 表一致）
  - birthday=10月（具体日期未提及）✓
  - user_birthday=10月5号 ✓
  - 写侧 `_rerun_persona_full.py` 与读侧 `persona_analyzer.py` 口径基本一致
- **build_persona_6layer 读侧 vs _rerun_persona_full 写侧**：
  - 一致点：都传全量 msgs，都用 build_persona_6layer 函数
  - 不一致点：见 P2-2（取前 200 条 = 最早的）
- **二进制垃圾过滤后 notes 质量**：见 P3-2

### 2. deception 链路

- **deception_detector 与 data_pool 枚举契约**：见 P1-2（"极高"不在 schema 中）
- **下游 digital_twin/strategy_advisor/task_engine 是否有 ==已知 特判残留**：
  - 全服务目录 grep `"已知"` = 0 匹配 ✓
  - 下游统一读 `persona.deception_risk.risk_level`，无硬编码旧枚举
- **5,574 行全合法 person_id**：
  - empty/null person_id = 0 ✓
  - 所有 person_id 都在 persons 表中 ✓
  - 蛋卷占 5,430 行（97.4%），数据集中在主人物上

### 3. retention

- **短路逻辑（keep<=0/max_age<=0）**：✓ 正确
  - `keep_enabled = keep_per_person > 0`（line 126）
  - `max_age_enabled = max_age_days > 0`（line 127）
  - 两个策略独立短路，任一 <=0 即禁用 ✓
- **日期分隔符归一化（R3）**：
  - B 策略已做 REPLACE('T',' ') ✓
  - A 策略未做 ⚠️ 见 P3-1
  - 当前数据全空格分隔，无实际影响
- **B/A 策略在蛋卷 11,608 上的模拟**：
  - A 策略（keep=500）：将删 11,108 条 ⚠️ 见 P2-3
  - B 策略（max_age=180天）：蛋卷最新消息 2026-10-13，距今（11-03）仅 21 天，不命中 ✓

### 4. 好感度审计链

- **affection_events 各 event_type 与 current_affection 一致性**：
  - 终点一致：current_affection.total_score=73.9 = 最后一条 recalc 的 after=73.9 ✓
  - 中间有缺口：见 P1-1
- **stage 阈值（get_stage）与 stage_log 自洽**：
  - persons.relationship_stage=7 ✓
  - affection_stage_log 最后一条：6→7, score=73.9 ✓
  - 时间戳一致（2026-11-02 20:22:30）✓
- **snapshots 快照频率/覆盖**：
  - 蛋卷仅 1 条 snapshot（2026-11-03），与 current_affection 值一致 ✓
  - 频率：每天 1 条（daily snapshot），当前仅 1 天数据，合理

### 5. financial 链路

- **financial_reports 读侧对 limit/枚举的新约定适配**：
  - consumption_level 枚举：low / mid / mid_high / high ✓（DB 中只有 low/mid/mid_high，无非法值）
  - suggested_amount_limit：REAL 类型，正常数值 ✓
  - `_VALID_CONSUMPTION_LEVELS` 在 financial_analyzer.py:447 定义完整 ✓
- **GUI/展示侧硬编码旧枚举**：
  - app/ 目录 grep consumption_level = 0 匹配 ✓（GUI 无硬编码）

### 6. 配置一致性

- **first_run**：在 `app.first_run`（嵌套），config_service.py 正确读取 ✓
- **onboarding_done**：True ✓
- **wechat.monitor_enabled**：false ✓
- **vision_monitor_enabled**：⚠️ 见 P2-1（路径不一致）
- **relay llm.* 白名单**：`llm.free.trusted_models`，free_model_router.py 正确读取 ✓

### 7. 杂项（死代码/未接线）

- 未发现明显未接线的核心模块。deception_detector / digital_twin / strategy_advisor / task_engine 之间通过 persona dict 传递数据，链路完整。
- `_rerun_persona_full.py` 是根目录临时脚本（已存在 .bak_20261103_r2_rerun），属于一次性运维脚本，不是死代码。

---

## 三、总结

| 优先级 | 数量 | 说明 |
|--------|------|------|
| P1 | 2 | affection 事件链缺口 / deception 枚举契约不一致 |
| P2 | 3 | vision_monitor 路径 / 6layer 取最早 200 条 / retention 默认参数风险 |
| P3 | 2 | retention A 策略日期未归一化 / persona notes 质量粗糙 |

**核心链路健康度评估**：
- 验收红线（蛋卷 11,608 条、occupation/birthday/user_birthday 非空、好感度 73.9/stage7、loyalty 28 行、deception 空 person_id=0、39 表、integrity ok）全部通过 ✓
- 发现的 7 个问题均为**口径不一致 / 潜在风险 / 质量粗糙**类，无阻断性 bug
- 最大风险点：P2-3（retention 默认参数会删 96% 聊天）—— 属于"一跑就炸"的配置风险，建议优先处理

---

> 临时脚本：`work_logs/_r6_survey_baseline.py` / `_r6_survey_persona.py` / `_r6_survey_persona2.py` / `_r6_survey_chain2.py` / `_r6_survey_chain3.py` / `_r6_survey_chain4.py`（只读，可留可删）
