# WorkBuddy Bug 清单（第 2 轮）

> WorkBuddy 只读轮询发现的新 bug。修复子代理按 P0→P1→P2 顺序处理。
> 生成时间：2026-11-03 02:30（第 2 轮）

## [第2轮] 2026-11-03 02:00~02:30

### P1（4 个实锤）

- [P1] `_run_startup_probe` 把 list 当 dict 调 `.items()`，探活故障明细收集失败，状态栏只显示模糊"部分服务" | `app/application.py:1259-1261` | `services/startup_probe.py:262` 返回 `{"items": <list>, ...}`，但 application.py:1259 `items = report.get("items") or {}` 取到 list，:1260 `items.items()` 抛 `AttributeError: 'list' object has no attribute 'items'`，被 :1263 外层 except 吞掉。复现：启动主程序（当前环境 l3_api_key 未配 + pyaudio 缺失必现 overall=fail），日志出现 `启动探活跳过: 'list' object has no attribute 'items'`（gui_stderr3.log:92），状态栏提示"部分服务"而非具体故障项。修复：`:1260-1261` 改为遍历 list `[it["name"] for it in items if isinstance(it, dict) and it.get("status") in ("degraded","fail")]`。

- [P1] `switch_person` 不重置 game_system 单例，切人后好感度/关系阶段仍是旧人 | `app/service_facade.py:934-950`（switch_person）+ `services/game_system.py:305-320`（get_game_system 全局缓存 _game_system；reset_game_system 已定义但全工程 0 调用） | `get_game_system()` 首次调用 load_from_db() 后缓存单例，`switch_person` 只 `_set_active_person_id` + 发信号，不调 `reset_game_system()`。切人后 llm_gateway.py:279-283 注入 prompt 的 `gs.get_dialogue_context()` 仍是旧人分数；record_interaction 也在旧人单例上累加。复现：切到另一个 is_active=1 的 person 后看日志，`game_system 已从 DB 加载好感度` 不会再次出现。修复：switch_person 成功后调 `reset_game_system()`。

- [P1] `record_interaction` 只改内存不回写 current_affection，聊几十句内存好感度顶到 100，DB 仍 62.1，prompt 注入分数与真实严重不符 | `services/game_system.py:199-214`（record_interaction 只 add_affinity 内存操作）+ `app/service_facade.py:1196-1200`（analyze_chat 每轮调用） | llm_gateway.py:281 注入 prompt 用 `gs.affinity`（内存），每聊一句 +1~3 不回写 DB；DB current_affection.total_score=62.1 由 _affection_engine 精确算。几十句后内存 90+/100 而 DB 62.1，LLM 被告知"好感度90"实际 62。复现：连续聊 30 句后查 `SELECT total_score FROM current_affection WHERE person_id='0d3d74cd'`（仍 ~62）对比 `gs.affinity`（已 90+）。修复：record_interaction 增量回写 current_affection 或改为读取为主、去除内存累加。

- [P1] `user_birthday`（用户生日=10月5号）提取后无处落地：只写 JSON 不写 DB，运行时无人读 | `services/chat_importer.py:230-231`（smart 返回 user_birthday）+ `:270-278`（_extract_occupation_birthday 丢弃 user_birthday）+ `:542-560`（只 UPDATE persons.birthday） | `_extract_birthday_smart` 返回的 `user_birthday` 在第 273-274 行被丢弃；persons 表无 user_birthday 列。实测：用户生日=10月5号只存在于 data/persons/0d3d74cd/persona_extraction.json 的 occupation_birthday.user_birthday 字段，DB 查不到。复现：导入聊天后 `SELECT birthday FROM persons WHERE id='0d3d74cd'` 只有蛋卷生日。修复：persons 表加 user_birthday 列并在 _save 写回，或明确定义 user_birthday 的存储位置。

### P2（7 个）

- [P2] `_rerun_persona_full.py:23` 只传 received_texts 没传 all_messages，绕过智能生日提取，产物 JSON birthday=null 与 DB 不同步 | `_rerun_persona_full.py:23` | `_extract_occupation_birthday(received_texts)` 缺 `all_messages=` kwarg，chat_importer.py:272 `if all_messages:` 整段不执行，智能推断（"我这个月生日"→10月）被跳过。实测 data/persons/0d3d74cd/persona_extraction_full.json 里 occupation_birthday.birthday=null，但 DB persons.birthday='10月（具体日期未提及）'。复现：重跑该脚本，JSON 产物 birthday=null。修复：`:23` 改为 `_extract_occupation_birthday(received_texts, all_messages=msgs_for_extract)`。

- [P2] deception_events 5907 行 person_id 写空串，按人查询全丢 | `services/deception_detector.py:913` | `"person_id": str(m.get("person_id", ""))`，消息 dict 不带 person_id 时静默落 `""`。实测 DB 5907 行全部 person_id=""（event_type=late_night，2026-04-14 起）。复现：按 person_id 查露馅事件查不到这批。修复：detect 入口要求 person_id 必填，空串时跳过 INSERT 或记入 active_person_id。

- [P2] `_extract_birthday_smart` "我X号过生日"用消息发送月份代替提到的月份 | `services/chat_importer.py:172-179` | `day_match` 只抓 day，month 取自消息发送日期的月份。例：9/28 说"我15号过生日"→ 提取"9月15号"（已过），实际应是 10/15。复现：构造"9月底说 我X号过生日"。修复：结合后续"我这个月生日"信号交叉修正，或对 day < 当前day 时推断为下月。

- [P2] "明天我生日"跨月进位粗糙，产生无效日期 | `services/chat_importer.py:131-135` | `if next_day > 30: next_day=1; next_month=month+1`：day=30→next=31（4/6/9/11 月无效）；month=12 时 next_month=13（无效，无 12→1 回绕）。修复：用 `calendar.monthrange` 或 `datetime + timedelta(days=1)`。

- [P2] "你生日" mention_other 信号收集后被过滤，等于白收集 | `services/chat_importer.py:164-170`（append 时 month=None,day=None）+ `:200,224`（`month_signals` 过滤 `month is not None`） | "你生日"/"你的生日"信号 append 时 month/day 均 None，后续 month_signals 过滤直接滤掉，对最终决策零贡献。复现：只有"你生日"类信号时决策为空。修复：对 mention_other 单独决策或填充上下文月份。

- [P2] chat_retention `keep_per_person=0` 语义是"全删"不是"关闭"，无 <=0 短路保护 | `services/chat_retention.py:182`（`MAX(0, cnt-0)=cnt`）+ `:209-223` | keep_per_person=0 时 will_delete=cnt，所有有消息的 person 全删；max_age_days=0 时 threshold=now 全部命中 B 策略。当前 enabled 默认 False 兜住，但一旦有人把 enabled 配 true 而 keep/max_age 留 0（或手动改 config），会清空 chat_messages 全库。复现：`run_chat_retention(dry_run=False, keep_per_person=0, max_age_days=0)`。修复：入口对 keep_per_person<=0 / max_age_days<=0 短路为禁用该策略。

- [P2] persons.soul_path / personality_path 存绝对盘符路径，工程移动即失效 | `data/persons/0d3d74cd` 行（soul_path=`F:\LoveAI_Portable\...`） | DB 落的是绝对 F:\ 路径，工程从 F:\ 挪到别的盘/机器直接失效；工程其余部分靠 services/runtime_paths.py 相对解析。复现：把工程拷到 D: 盘运行。修复：落相对路径或按 person_id 拼 runtime_paths 动态解析。

### 需求对照差异（P1，需求明确要求但未做到）

- [P1] R3.3-78 双轨指标——忠诚度无独立持久化 | `data/loveai.db`（无 loyalty 表）+ `services/dual_track.py`（纯函数）+ `services/affection_engine.py:607-613`（scores_json 写库） | 需求原文：loyalty"与好感度并列存储、独立计算、独立衰减/回涨规则，不得合并进 scores[affection]"。实测：(1) 39 张表无 loyalty 表；(2) current_affection.scores_json 硬塞 `"loyalty": 50.0` 作为 20 维之一（正是需求禁止的合并形态）；(3) dual_track.py 只在 task_engine.py:498 算一次性七维向量，不落库、不衰减、不回涨。状态行标"已完成"但持久化层缺失。复现：查 scores_json 可见 loyalty 字段混入。修复：建 loyalty 独立表 + dual_track 落库/衰减逻辑。

### 非 bug 说明（附证据）

- **retention 硬编码默认值 True（application.py:216-218）— 误报**：两侦察子代理均报该处为 `enabled=True/keep=500/max_age=180`，但当前工作区代码 216-218 行实为 `enabled=False/keep_per_person=0/max_age_days=0`（上一轮已修，亲眼 Read 验证）。cfg=None 时 enabled=False 直接 return，安全。此条不修。
- **pytest 5 个失败中 4 个是测试回归非生产 bug**：llm_gateway 降级链已改 `["l3","free","l2","l1"]`（2026-11-01 P0-2 修复），4 个用例只 mock l3/l2/l1 没 mock `_call_free`，l3 抛错后真调 free 拿到非空返回停在 last_layer='free'，断言 'free'!='stat'/'rules' 失败。修复属于 tests/，P2 级可选。
- **pytest 第 5 个失败（wechat window 假 hwnd=1234）**：环境无真微信窗口，IsHungAppWindow=True 保护逻辑正确触发，测试环境问题。
- **桌宠版本不一致（桌宠=30.5.1 主程序=3.1.0）/ npm start 2秒退出 / 426 Upgrade Required / 快捷键未注册**：桌宠 Electron 包未同步发版、node_modules 缺失、WS 协议正常行为、窗口创建前初始化属设计如此——环境/日志噪音，非代码 bug。
- **探活 l3_api_key 未配置 / pyaudio 缺失**：用户未配 L3 key、未装 pyaudio，属环境配置，文字聊天不受影响。
- **蛋卷最新消息停在 2026-10-13**：wechat.monitor_enabled=false 本就不会拉新消息，属预期。
- **active_person_id 假人安全**：grep 全工程 `SET is_active=1` 仅 memory_service.py:380（memory_table 非 persons 表）；switch_person 要求 is_active=1 才能切，delete_person 只置 0。无代码路径会把 323 个软删 person 重新激活。
- **user_medals 4 行 person_id=NULL**：schema 有 source_person_id（='0d3d74cd'），设计上奖章归来源人，非真孤儿。
- **蛋卷聊天数据完整**：11,608 条（received=4190/sent=7418），0 未来时间、0 超老时间、0 重复 wechat_msg_id、0 外键孤儿，PRAGMA integrity_check=ok。

## 汇总

- 本轮新增：**P1×4 + P2×7 + 需求差异 P1×1 = 12 条**（另含 pytest 测试回归 P2×1 可选）
- 误报 1 条（retention 216-218 行，已亲眼验证当前代码安全）
- 已修范围确认无问题：P0-1 恢复 ✅ / P0-1b config 读取 ✅ / P0-2/3 提取接线 ✅（但 user_birthday 未落地 + 3 个生日逻辑细节 bug 见上）/ P1-4 桥接加载 ✅（但切人刷新 + 回写缺失见上）/ retention 默认关闭 ✅

---

## [第3轮] 2026-11-03 02:55

> 第 2 轮后 R1 轮已修 5 条（P1-5 探活 / P1-6 retention 兜底 / P1-7 GUI 导入 / P2-8 occupation / P2-9 单测，见 workbuddy_fixed.md）。本轮为 R1 后首轮扫描：新 bug + R1 回归审查 + 遗留项核实。

### 新 bug（第 3 轮新增）

- **[P1] 微信导出格式（昵称+时间）解析完全失效：N 条消息合并成 1 条巨长消息，时间戳全丢** | `services/chat_importer.py:480-486`（+ `:33-35` _TS_RE、`:485`） | ① `_TS_RE` 要求行首是数字时间 `^\d{1,2}:\d{2}`，但微信导出格式是「昵称 时间」（昵称在前），`_TS_RE.match("张三 10:00")` 不匹配，所有行落到续行逻辑被追加进第一条消息 → 整段聊天变成 1 条；② 即使匹配成功，`:485` `self._norm_ts(ts_m.group(2) or "")` 取 group(2)=秒部分（如 ":30"），`_norm_ts(":30")` 失败返回 datetime.now() → 所有消息时间戳丢失。复现：`parse_text("张三 10:00\n你好啊\n李四 10:01\n在吗")` → 1 条消息 content=全文、created_at=当前时间。影响：R1 轮 P1-7 刚接通的 GUI「从文本文件导入」导入微信导出格式时画像提取完全失效。修复：_TS_RE 支持「昵称 时间」前缀 + `_norm_ts(group(1))` 取完整时间。

- **[P1] occupation 第三人称过滤漏洞：把对方家人的职业安到蛋卷头上** | `services/chat_importer.py:108-111`（`_occupation_candidate_ok`）+ `:75`（`_IMPLICIT_WORK_PATTERNS[3]` 职业是无主语限制） | 过滤逻辑 `if "我" not in text` 检查——但「我爸」「我妈」「我老公」都含「我」字，绕过检查，配合无主语正则直接捕获。复现：`_extract_occupation_birthday(["我爸职业是医生，我妈职业是老师"])` → occupation="医生"（错，蛋卷是学生）。修复：排除「我(爸|妈|老公|老婆|哥|姐|弟|妹|儿子|女儿|家人)」等亲属前缀。

- **[P2] chat_messages 蛋卷 1,755 条（15.1%）是二进制 repr 垃圾** | `chat_messages` 表（person_id='0d3d74cd'，content 以 `b'(\xb5/\xfd` 开头）+ 微信批量导入路径（对 protobuf blob 做 str()） | 1,755 行 content 形如 `b'(\xb5/\xfd\xda\x02\r...'`，其中 134 行 msg_type='1'（文本消息）也是二进制 repr（如 id=1,078,810 解码后含"小主，订酒店"）。已污染 persona_extraction_full.json 的 L1 notes（`"你已添加了强制四爱过猛成零…大傻逼 b'(\\xb5/\\xfd`\\xed\\x0e"`）。影响：这些行进入 LLM 上下文和画像提取变噪声。复现：`SELECT COUNT(*) FROM chat_messages WHERE person_id='0d3d74cd' AND (content LIKE "b'(_%" OR content LIKE 'b"(_%')` → 1755。修复：导入路径对非文本/二进制消息跳过或提取文本字段，勿 str(bytes)。

- **[P2] 学生自述模式误报：场景描述/阅读书籍被误判为学生** | `services/chat_importer.py:65`（_STUDENT_SELF_PATTERNS） | 复现：`"我在上课的时候不能玩手机"` → occupation="学生"（场景描述，非身份自述）；`"我在读书"` → occupation="学生"（成年人阅读也命中）。修复：要求自述上下文（如"我是学生""我还在上学""我在读专升本"等强身份句）而非场景词。

- **[P2] deception_detector 输出 "未知" vs data_pool 枚举契约不一致** | `services/deception_detector.py:740,1249,1281,1365` × `services/data_pool.py:42` | deception_detector 默认 risk_level="未知"，data_pool 枚举只接受 `["低","中","高","观察"]`。GUI stderr 重复 WARNING：`DAL 枚举校验失败: deception_risk.risk_level=未知 不在 ['低','中','高','观察']`，且可能丢弃字段。复现：任何返回"未知"的 deception 分析触发。修复：对齐枚举（"未知"→"观察"或加进枚举）。

- **[P2] OCR 自动路由硬编码 F:\ 绝对路径（运行时代码，非开发脚本）** | `services/ocr_auto_router.py:29` `_MODELS_DIR = r"F:\LoveAI_Portable\LoveAI-v2\models_local"`（调用方 `services/collectors/thirdparty/t4_screenshots.py:66`） | 项目搬家后 `_has_local_model()` 返回 False，OCR 静默降级为 rule_based（不崩溃但功能退化），未走 runtime_paths。修复：改用 runtime_paths 解析 models_local。

- **[P2] 侧卡 JSON 与 DB 不一致：persona_extraction*.json 的 occupation/birthday=null，DB 已有值** | `data/persons/0d3d74cd/persona_extraction.json`（01:25）+ `persona_extraction_full.json`（01:31）+ `persona_profile.json`（02:50） | 三份 JSON 里 occupation_birthday.occupation/birthday 均 null，而 DB persons.occupation=`学生（专升本在读）`（updated_at=2026-11-02 18:39:18）。根因：_rerun_persona_full.py:23 未传 all_messages（遗留）+ 重跑发生在 R1 正则补丁合入之前，侧卡是旧代码产物。影响：若 UI 读侧卡 JSON 而非 DB，occupation/birthday 显示为空。修复：用当前代码重跑一次画像提取刷新侧卡。

- **[P2] import_file 硬编码 utf-8 编码，GBK 微信导出乱码** | `services/chat_importer.py:413` `open(path, "r", encoding="utf-8", errors="replace")` | 微信导出的 .txt 常为 GBK/GB18030，utf-8 读取会全乱码（errors="replace" 静默替换）。复现：导入 GBK 编码的微信导出文件。修复：尝试 utf-8 失败后回退 gb18030，或用 charset 探测。

- **[P3] 好感度 +6 跳变无事件审计（R3.3-81 证据链缺失）** | `data/loveai.db` affection_events 表（蛋卷 7 行全 event_type='decay'）+ `services/affection_engine.py` | current_affection.total_score 62.1→68.0（+6.0）跳变，affection_events 里无任何 bonus/提升记录（全库 bonus 仅 1 行属 prod_demo）；emotional_value=89.96 / intimacy=88.53 等高分维无对应事件。R3.3-81 要求"每个维度变化必须带证据链"。复现：`SELECT * FROM affection_events WHERE person_id='0d3d74cd' ORDER BY changed_at` → 7 行全 decay。修复：_update_affection_from_analysis 写分时同步写 affection_events 事件。

### R1 轮修复审查（5 条）

| # | 修复项 | 审查结论 |
|---|---|---|
| P1-5 | 探活 items 遍历（application.py:1261-1268） | ✅ 已修，`isinstance(it, dict)` + `it.get("status")` 正确遍历 list[dict]，无回归 |
| P1-6 | retention cfg 兜底 | ⚠️ enabled 默认 False 已对；但 application.py:244 `keep_per_person` 默认值仍传 0（见遗留#9），enabled=true 时全删风险仍在 |
| P1-7 | GUI 从文本文件导入（settings_dialog.py:888-1008） | ⚠️ 链路已接通（后台线程+QTimer 回主线程+错误框），无代码层 bug；但暴露 chat_importer 格式3 微信导出解析完全失效（新 bug #1）+ import_file utf-8 硬编码（新 bug #8） |
| P2-8 | occupation 提取增强 | ⚠️ DB 已写回 `学生（专升本在读）`（evidence"我的专升本是网课"）；但 `_occupation_candidate_ok` 第三人称漏洞（新 bug #2）+ 学生模式场景误报（新 bug #4） |
| P2-9 | wechat 窗口单测补桩 | ✅ 已修（test_p0_wechat_window_check 转绿）；但 llm_gateway 4 个链序测试仍失败（见测试结果），P2-9 只修了 wechat 单测 |

### 测试结果（对比第 2 轮）

- **4 failed / 2539 passed / 2 skipped**（第 2 轮 5 failed，wechat 单测已转绿）
- 仍失败的 4 个全是 llm_gateway 链序测试：`test_chat_all_fail_stat_empty_uses_rule`（'free'!='rules'）、`test_chat_all_fail_uses_stat_fallback`（'free'!='stat'）、`test_l1_missing_file_degrades_gracefully`、`test_l1_chain_includes_l2_for_chinese`（test_model_gaps.py）——根因同第 2 轮：测试只 mock l3/l2/l1 没 mock `_call_free`，链序 `["l3","free","l2","l1"]` 下 l3 抛错后真调 free 停在 last_layer='free'。属测试未随链序更新，P2 级可选。

### 遗留项核实（第 3 轮扫描时状态，8 条）

| 遗留项 | 第3轮状态 | 证据 |
|---|---|---|
| 切人不重置 game_system 单例 | ❌ 仍存在 | service_facade.py:934-950 `switch_person` 只 emit signal，不调 reset_game_system() |
| record_interaction 只改内存不回写 | ❌ 仍存在 | game_system.py:199-214 只 add_affinity/add_intimacy/add_trust，不写 DB |
| user_birthday 无处落地 | ❌ 仍存在 | models/database.py:17-34 persons 表无 user_birthday 列；_extract_occupation_birthday:373-374 只取 smart["birthday"] |
| R3.3-78 忠诚度无独立持久化 | ⚠️ 部分改善 | affection_engine.py:596-599 已从 scores_json 读 loyalty，但 scores_json 里 loyalty 仍是硬塞默认 50.0，无独立表/独立衰减 |
| _rerun_persona_full.py:23 缺 all_messages | ❌ 仍存在 | line 23 `_extract_occupation_birthday(received_texts)` 未传 all_messages |
| deception_detector.py:913 person_id 空串 | ❌ 仍存在且在涨 | line 913 `str(m.get("person_id",""))`；DB 6,193 行全空（第 2 轮 5,907） |
| 生日提取 3 细节 | ⚠️ 部分 | "我X号过生日"月份误取（:234-240）仍在；"你生日"白收集（:225-231）仍在；跨月进位已修但新增 month=12 不回卷 → 产"13月"（新 bug 见下） |
| persons.soul_path 绝对盘符 | ❌ 仍存在 | 蛋卷行 soul_path=`F:\LoveAI_Portable\LoveAI-v2\data\persons\0d3d74cd\SOUL.md`（DB 子代理核实） |
| retention keep_per_person=0 全删 | ⚠️ 未修全 | chat_retention.py:182 参数化正确，但 application.py:244 `_get_cfg("chat_retention.keep_per_person", 0)` 默认值仍 0 |
| llm_gateway 4 链序测试 | ❌ 仍失败 | 本轮 4 failed 全在 llm_gateway_v2.py + test_model_gaps.py |

- **[P1] "明天我生日" month=12 不回卷 → 非法"13月"（第 2 轮跨月进位的强化变体，本轮给具体复现）** | `services/chat_importer.py:194-196` | `if next_day > 30: next_day=1; next_month=month+1` 无 `next_month>12 回卷`。复现：`_extract_birthday_smart([{"direction":"received","content":"明天我生日","created_at":"2024-12-31 10:00"}])` → birthday="13月1号"。修复：`datetime + timedelta(days=1)` 或 month 回卷。

### 需求对照差异（第 2 轮之外）

- **[P1] R3.3-78 文档标"已完成"但实际未落地** | `docs/功能需求文档.md:4043` 状态行 | DB 证据：无 loyalty 表、loyalty 仅 20 维之一恒为 50.0、无独立衰减/回涨、无路线分流存储。文档状态与实现不符。建议：状态回退为"部分落地/未完成"。
- **[P1] R3.3-81（指标函数化）审计链缺失** | `data/loveai.db` affection_events + `services/affection_engine.py` | 需求要求"禁止字面关键词直接加分"+"每个维度变化带证据链"，DB 高分维（emotional_value=89.96 等）无对应事件记录（见新 bug #9）。
- R3.3-80/82/83 交付文档存在，未发现缺交付。

### 非 bug 说明（附证据）

- **PRAGMA integrity_check = ok**，DB 无损坏；蛋卷 11,608 条未被 retention 删。
- **current_affection total_score 62.1→68.0 是正常写入**（updated_at=2026-11-02 18:49:08，早于 R1 修复），非 retention 误删。
- **dual_track.py / affection_engine 写库链路 / emotion_analyzer**：审查无 bug（纯函数/正确读写）。
- **GUI stderr WARNING**（免费渠道 local_scan/ollama 超时、llm7 model_unavailable、pollinations FREE_LIMIT）：外部服务不可用的正常降级，非代码 bug。
- **324 persons 大多 wx_* 骨架行（occupation/birthday=null）**：微信联系人同步正常；全库仅 2 行有 occupation（蛋卷 + 演示·林小晚）。

## 汇总（第 3 轮）

- 本轮新增：**P1×3 + P2×6 + P3×1 = 10 条**（新 bug）+ R1 回归审查 5 条（P1-7/P2-8 暴露新问题）+ 遗留项 8 条核实
- 最紧急：**微信导出格式解析失效（P1）**——R1 轮 P1-7 刚接通的 GUI 导入功能实际不可用；**occupation 第三人称误安（P1）**
- 数据层新问题：**蛋卷 15.1% 消息是二进制垃圾（P2）**——建议 P0-1 恢复后清理这批脏数据
- 已修确认：P1-5 探活 ✅ / P1-6 retention cfg ✅（keep 默认值未改）/ P1-7 导入链路 ✅（暴露格式3 bug）/ P2-8 occupation DB ✅（规则有漏洞）/ P2-9 单测 ✅

---

## [第4轮] 2026-11-03 04:00

> 第 3 轮清单由修复循环组织者处理中，本轮以代码实测核实修复状态 + 找第 3 轮之外的新 bug + 回归审查。

### 测试结果

- **2543 passed / 2 skipped / 0 failed**（795s）——上轮 4 failed **全部转绿**（llm_gateway 4 链序测试已修）
- 2 skipped 为 C 编译链路未接入（test_ai_detect_c / test_multi_factor_c），非回归

### 第 3 轮清单修复状态核实（逐条，代码实测）

| 第 3 轮项 | 状态 | 证据 |
|---|---|---|
| 微信导出格式解析（格式3合并成1条） | ✅ 已修 | chat_importer.py:39-41 三个正则（_WX_TS_ONLY/_WX_TS_TAIL/_WX_NICK_TS），:549-579 三分支处理，:558 _join_ts 完整拼接日期+时间不再丢秒 |
| GBK 编码回退（import_file utf-8 硬编码） | ✅ 已修 | chat_importer.py:456-469 _read_text_auto：utf-8 严格失败→gb18030→utf-8+replace 三层兜底 |
| 学生自述误报（场景词） | ✅ 已修 | chat_importer.py:73 「我在上课(?![的时间])」否定前瞻 |
| "明天我生日"跨月进位（13月） | ✅ 已修 | chat_importer.py:211-216 `date(y,m,d)+timedelta(days=1)`，自动处理 31→1、12→1 |
| occupation 第三人称漏洞 | ✅ 已修（有副作用） | chat_importer.py:95-98 _FAMILY_SUBJECT_WORDS，:123-125 整句含亲属词即 return False——过度过滤见新 bug #2 |
| OCR 硬编码 F:\ 路径 | ✅ 已修 | ocr_auto_router.py:21-31 改用 models_local_dir() |
| deception risk_level="未知" 枚举 | ❌ **未修** | deception_detector.py:740,1265,1297,1381 仍写"未知"；data_pool.py:42 枚举仅 低/中/高/观察；GUI 日志（gui_stderr_r1.log:1426）持续刷 DAL 枚举校验 WARNING |
| 蛋卷 1,755 条二进制垃圾 | ❌ **未修（登记未修/待触发）** | DB 实测仍 1,755 行，样本 id=20919 content 仍 `b'(\xb5/\xfd...` |
| 侧卡 JSON 与 DB 不一致 | ⚠️ 部分修 | persona_extraction_full.json（mtime 03:42）已含 occupation=学生（专升本在读）/birthday/user_birthday；旧 persona_extraction.json（01:25）仍 null，双文件并存未清理 |
| 好感度 +6 跳变无事件审计 | ❌ **未修（登记未修/待触发）** | 蛋卷 affection_events 仍 7 行全 decay，无正向事件；全局唯一 bonus 在 prod_demo |
| deception_events person_id 空串 | ✅ 代码已修，历史部分回填 | deception_detector.py:919-922 权威来源修复，:935-940 空串 continue 不入库；DB 空 person_id 从 6,193 降至 619（≤2026-10-05 历史数据） |
| persons.soul_path 绝对盘符 | ✅ 已修 | DB 现值 `persons\0d3d74cd\SOUL.md`、`persons\0d3d74cd\personality.json`（相对路径） |
| R3.3-78 loyalty 无独立持久化 | ⚠️ 代码已修，迁移不完整 | 新建 loyalty 表（dual_track.py:203-228），蛋卷已迁移（source=migrate_r2）；但其余 28 个 wx_ 账号 scores_json 仍内嵌 loyalty:50.0 且 loyalty 表无行（见新 bug #1） |
| user_birthday 无列 | ✅ 已修 | persons 表 cid=17 新增 user_birthday TEXT；蛋卷值=10月5号 |
| llm_gateway 4 链序测试 | ✅ 已修 | pytest 全绿 2543 passed / 0 failed |

### 新 bug（第 4 轮新增）

- **[P1] loyalty 双写路径迁移不完整：28 个 wx_ 账号 scores_json 仍内嵌 loyalty，与 loyalty 表默认值静默漂移** | `services/affection_engine.py:399-410,608-615` + DB `current_affection`/`loyalty` 表 | 新代码读 loyalty 走 `dual_track.read_loyalty()`（查 loyalty 表），写时把 scores['loyalty'] 转到 `upsert_loyalty()` 并从 scores_json 剥离；但 DB 29 个 current_affection 行中 28 个 wx_ 账号 scores_json 仍含 `"loyalty":50.0`（20 维），loyalty 表仅蛋卷 1 行（id=1, score=50.0, source=migrate_r2）。复现：`SELECT person_id, scores_json FROM current_affection`——蛋卷 19 维，其余 28 行 20 维含 loyalty。若这些账号触发旧路径读 scores_json['loyalty']，与 loyalty 表默认 50.0 漂移；触发 read_loyalty() 则 scores_json 里的 50.0 成死数据。修复：批量迁移剩余 28 行（scores_json 剥离 loyalty + 写 loyalty 表）。

- **[P2] `_FAMILY_SUBJECT_WORDS` 过度过滤，误杀同句中的蛋卷自述职业** | `services/chat_importer.py:123-125` | `_occupation_candidate_ok` 检查整句是否含任何亲属词（我爸/我妈/我对象…），含即 return False。蛋卷同句先说家人再说自己（如"我爸是医生，我在专升本"）时，隐式学生信号 `我在专升本` 被整体否决 → occupation=None（显式"我是学生"不过滤，仍能提取）。复现：`_extract_occupation_birthday(["我爸是医生，我在专升本"])` → None。修复：过滤应在亲属词出现在自述模式匹配位置之前时触发，而非整句子串匹配。

- **[P2] persona 画像层被二进制垃圾文本污染** | `data/persons/0d3d74cd/persona_extraction_full.json:23` | layers[1].notes=`"你已添加了强制四爱过猛成零，以上是打招呼的消息。 大傻逼 b'(\xb5/\xfd..."`——提取器把 DB 里 1,755 条二进制 repr 垃圾当成正常消息读进六层画像。复现：直接读该 json 第 23 行。修复：先清理 1,755 条垃圾再重跑画像。

- **[P2] 侧卡双文件并存且内容不一致，运行时代码读旧文件会拿到 null 画像** | `data/persons/0d3d74cd/persona_extraction.json`（mtime 01:25，occupation/birthday=null，msg_count=500）vs `persona_extraction_full.json`（mtime 03:42，occupation/birthday 有值，total_messages=11608） | 需确认运行时代码读哪个文件；若读旧路径则画像为空。修复：删除旧文件或统一读 full 文件。

- **[P3] chat_retention 日期分隔符不一致（T vs 空格），边界日消息漏删** | `services/chat_retention.py:66`（`strftime("%Y-%m-%d %H:%M:%S")` 空格分隔）vs `services/chat_importer.py:628`（`datetime.isoformat()` T 分隔） | SQLite 字符串比较位置 10 "T"(0x54) > " "(0x20)，同日 T 格式消息被判定比 threshold 新 → B 策略漏删 threshold 当天 00:00-03:00 的消息（保守方向不丢数据，但 retention 执行不彻底）。复现：threshold="2026-05-07 03:00:00"，消息 created_at="2026-05-07T01:00:00" → `last_ts < threshold` 为 False（应为 True）。修复：统一分隔符或 datetime 比较。

- **[P3] `_WX_NICK_TS` 误匹配短消息正文（结尾带时间）** | `services/chat_importer.py:41,562-569` | 正则 `^([^\s:：]{1,20})\s+(?:date\s+)?time\s*$` 会匹配"好的 12:30"这类消息正文，把"好的"当昵称、整行当时间戳头，content 丢失。复现：import 文本含独立一行"好的 12:30" → 解析为 received 消息 at 12:30，content 空。概率低但存在。修复：昵称行需上下文佐证（如下一行确实是内容）。

- **[P3] `build_persona_6layer` 读 `m.get("text")`，脚本直传 DB 行（只有 content）时画像全空** | `services/persona_analyzer.py:4621` | `texts = " ".join(str(m.get("text","")) for m in msgs[:200])`；chat_importer 调用时 :715 塞了 text+content 双 key 生产路径无问题，但 `_rerun_persona_full.py:37`、`_verify_and_rerun.py:75` 直接传 DB 行（只有 content）→ 六层画像全空。修复：`m.get("text") or m.get("content") or ""`。

- **[P3] `models/database.py` 未设 busy_timeout，多线程并发写可能 `database is locked`** | `models/database.py:360-376` | `_install_sqlite_pragmas` 只设 journal_mode=WAL + synchronous=NORMAL，无 `PRAGMA busy_timeout`（默认 0，立刻报锁）。GUI + analyze_chat 后台线程 + 外部脚本并发访问同一 DB 时偶发锁冲突。修复：connect 事件里加 `cur.execute("PRAGMA busy_timeout=5000")`。

- **[P3] loveai_gpt 子模块硬编码旧开发机路径（当前机器不存在）** | `services/loveai_gpt/c/auto_compare.py:25-28`（3 处 F:\ 路径）+ `services/loveai_gpt/python/analyze_corpus.py:10-12`（3 处）+ `services/loveai_gpt/pipelines/daily_retrain_workflow.json:26,40,54,68`（硬编码 `C:\Users\87433\Doubao\chats\2026-10-04\new-chat-28\LoveAI-v2\...`，该路径在 F:\LoveAI_Portable 下不存在） | loveai_gpt 被 app/application.py:323、services/codex_adaptation.py:400,437 运行时引用；auto_compare/analyze_corpus 是独立通宵脚本不在启动链，但 daily_retrain_workflow.json 若被调度执行会直接失败。修复：路径改 runtime_paths 或相对路径。

- **[P3] config.json 明文存储 OpenRouter API key** | `data/config.json:62` | `"openrouter_key": "sk-or-v1-725d0fb...` 明文，无加密/无环境变量兜底。修复：key 移环境变量或加密存储。

- **[P3] config.json 首跑状态矛盾** | `data/config.json:5`（app.first_run=true）与 `:147`（onboarding_done=true）同时为 true | 逻辑矛盾，可能触发重复 onboarding 引导。修复：对齐状态。

### 修复回归审查（第 4 轮）

| 改动文件 | 回归检查结果 |
|---|---|
| deception_detector.py (+26/-8) | ✅ person_id 权威来源修复（:919-922 调用方传入>消息自带>空串跳过）逻辑正确，空串 continue 不落库，不影响已有事件查询。无回归 |
| chat_retention.py (+68) | ✅ keep≤0/max_age≤0 双短路（:126-127）正确，两策略独立禁用；ROW_NUMBER 分批删除正确。无回归（日期分隔符为既有设计不一致，非本轮引入） |
| chat_importer.py (+181) | ⚠️ 微信三行格式 group 编号正确；timedelta 正确；GBK 三层回退正确；唯一副作用 _FAMILY_SUBJECT_WORDS 过度过滤（新 bug #2） |
| affection_engine.py (+130) | ✅ pytest 全绿（test_affection_engine 61 warnings 无 failed） |
| game_system.py (+78) / ocr_auto_router.py (+6) / dual_track.py (+127) | ✅ 全绿，无回归 |

### 需求对照差异（第 4 轮）

- **[P1] R3.3-81 文档声称"已完成"但 DB 证据不支持** | `docs/功能需求文档.md:4161` 状态行"已完成（2026-10-10，交付见 docs\交付_R3.3-81_指标函数化.md）" | 交付文档存在（10,314 bytes），但蛋卷 affection_events 7 行全 decay，无任何 message/bonus/正向事件——"好感/忠诚/任务进度由分析结论驱动"的事件审计链在真实主人物上完全没有正向写入。文档说完成，数据不支持已落地。
- R3.3-78 验收点 3（reward_loyalty 进目标函数）：文档 :4288 已如实登记"decision_contract.py OBJECTIVE_KEYS 七维仍无 loyalty，与 boost_glide_planner.py 只读勿改铁律冲突，需用户拍板"——非新发现，确认仍未解决。
- R3.3-32 模型冷却已实现（free_model_router.py:1501 cooldown_snapshot / :1511 get_cooldown_status / :1514-1529 429 分级冷却），无差异。

### 非 bug 说明（附证据）

- **deception "未知"枚举校验只 WARNING 不阻断**：data_pool.py:84-86 枚举失败仅 logger.warning 仍写入 profile，不崩溃但持续刷日志。修法明确：把"未知"改"观察"（枚举内合法值）。
- **build_persona_6layer 生产路径无 bug**：chat_importer :715 归一化 text+content 双 key，GUI 导入流程六层画像正常工作；仅脚本直传 DB 行时失效（新 bug #6）。
- **_norm_ts 1900 年回退**：:626-627 纯时间戳（"12:00"）解析 year=1900 后 replace 当前年，正确。
- **chat_retention VACUUM 时机**：:257-267 仅 not dry_run 时 VACUUM，dry_run 强制跳过，正确。
- **calibration_runner.py（764 行）**：multiclass_brier/ece_from_records/murphy_decomposition 数值正确，try/except 完善，无 bug。
- **collectors/base.py / store.py**：Message 标准格式 + 去重逻辑（wechat_msg_id 优先，content+direction 兜底）正确，revokemsg 标记正确，无 bug。
- **deception_events 剩 619 空 person_id 是历史遗留**：detected_at 集中在 2026-09-22 与 2026-10-05（修复前），新数据不再产生空行。
- **wx_brandprivatemsg@hardcode 僵尸 person**：is_active=0，8 条 chat_messages，公众号消息自动注册产物；P0微信解密接线报告已登记 content 乱码问题。非新 bug。
- **affection_engine.py:121 注释过时**：注释仍写"loyalty 并列存储在 scores_json 顶层"，但代码已改走 dual_track.loyalty 表；注释与代码不一致，代码行为正确。

## 汇总（第 4 轮）

- 本轮新增：**P1×1 + P2×3 + P3×7 = 11 条**
- 修复状态：第 3 轮 10 条中 7 条已修（微信格式/GBK/学生前瞻/跨月/亲属过滤/OCR/soul_path/user_birthday/deception person_id）+ 1 条部分修（侧卡）+ 2 条未修（二进制垃圾 1,755、好感度审计，登记待触发）+ 1 条未修（deception "未知"）+ 1 条未修全（loyalty 迁移，升级 P1）
- pytest 全绿 2543 passed / 0 failed（llm_gateway 链序测试已修）
- 遗留项（切人单例/record_interaction 不回写/user_birthday 已修/R3.3-78 部分）按上轮登记持续跟踪，本轮无新进展

---

## [第5轮] 2026-11-03 05:00

> 基线 = R3 完成（commit d8efee1 + tag fix_20261103_r3）。修复组织者已落地 R2 遗留 3 项 + 第 4 轮 11 条。本轮核实 R3 修复结果（代码+DB 实测）+ 回归审查 + 找新 bug。

### 测试结果

- pytest 子集 `-k "memory or chat_assist or wechat or deception or compass or preference"` = **243 passed / 0 failed**（55.9s）
- 5 条 warning：pyweixin 语言检测（环境性）+ 2 条 `datetime.utcnow()` DeprecationWarning（affection_engine.py:444，非本轮回归）
- 上轮全量口径 2543 passed/2 skipped/0 failed 已由 R3 验证轮确认（本轮子集全绿）

### R3 修复回归审查（逐文件）

| 改动 | 回归审查结果 |
|---|---|
| chat_importer.py:121-130 分句级亲属过滤 | ✅ 逻辑确认：「我爸是医生，我是学生」→学生；「我爸职业是医生」→排除；边缘：同职业词跨句重复时误删自述（新 bug #2，P3） |
| persona_analyzer.py:4621 b'\x' 过滤 | ✅ 正则锚定行首 `^b'[^']*\\x`，正常中文消息不以 b' 开头不误伤；text/content 双兜底正确 |
| loveai_gpt 40 文件 parents[3] | ✅ 实跑 python/wechat_db_export.py parents[3]=项目根；vendor 深层未波及 |
| chat_retention.py:150 REPLACE('T',' ') | ✅ 仅 B 策略 GROUP BY 查询；A 策略用 COUNT 不涉日期；dry_run 统计复用 cnt 不受影响；确定性字符串变换不影响索引 |
| game_system.py:232 _writeback_affection_delta | ✅ BEGIN IMMEDIATE+busy_timeout=5000 并发安全；min/max 钳制；增量语义正确；异常路径 rollback+raise 外层吞掉不影响主流程 |
| deception risk_level "观察" 下游 | ✅ 4 处产出已改；下游 task_engine/strategy_advisor/digital_twin 无 `== "未知"` 特判，仅 .get() 默认值 |
| persona_analyzer "未知"（data_sufficient=False 路径） | ✅ 有意设计：test_architecture_consistency.py:175 断言 DAL 枚举 WARNING 不阻塞；"观察"≠"未知"语义不同，非回归 |

### 第 4 轮清单修复状态核实（DB+代码实测，全部通过）

| 项 | 结果 |
|---|---|
| loyalty 双写迁移 | ✅ loyalty 28 行 ↔ current_affection 28 行一一对应；scores_json 无 loyalty 残留 28/28 行全 19 键 |
| deception 空 person_id | ✅ 0（NULL+'' 双口径）；总 5,574 行 |
| chat_messages | ✅ 24,489（蛋卷 11,608 未动） |
| deception "未知"→"观察" | ✅ 4 处全改，下游无残留特判 |
| _FAMILY_SUBJECT_WORDS 分句级 | ✅ 用例正确 |
| persona b'\x' 过滤 + text/content | ✅ 4621 确认 |
| 侧卡双文件 | ✅ 已归档（目录无 persona_extraction.json 本体仅 .bak） |
| retention REPLACE('T',' ') | ✅ 149-151 确认 |
| _WX_NICK_TS 守卫 | ✅ 565-577 确认 |
| busy_timeout | ✅ game_system 回写 + models/database.py connect listener |
| loveai_gpt parents[3] | ✅ 实跑=项目根 |
| config first_run | ✅ first_run=false / onboarding_done=true |
| recalc 审计 id=62 | ✅ id=62 recalc，delta=+5.9，68.0→73.9，stage 6→7，reason='历史重算：11608条消息' |

### 新 bug（第 5 轮新增）

- **[P2] financial_analyzer LLM 路径不校验消费等级/建议上限，下游 gift 检查恒判 dangerous** | `services/financial_analyzer.py:148-159`（LLM 结果直接采用）+ `:238-242`（下游消费）| LLM 被要求输出 low/mid/mid_high/high 但可返回 unknown、suggested_amount_limit=0，代码仅 json.loads 无 schema 校验直接落库 financial_reports；下游 `:238` limit=0 → `:241` ratio=inf → `:262` 恒判 dangerous，该人物所有礼物/大额支出全被否决。生产日志实锤：gui_stderr_r1.log:1425 `消费水平=unknown, 建议上限=0`（person=wx_nimapi766492069）。对比兜底路径 `_estimate_from_signals():586` 有 max(500,...) 保底而 LLM 路径绕过。修复：LLM 结果做枚举/范围校验，非法回退兜底路径。

- **[P3] chat_importer 分句级亲属过滤：同职业词跨句（亲属句+自述句）时误删自述职业** | `services/chat_importer.py:124-129` | c 同时命中两个分句（如「我爸和我妈都是老师，我也是老师」），`any(fam in cl for cl in cand_clauses)` 因亲属句存在返回 True → 自述「我也是老师」被连坐丢弃。复现：`_occupation_candidate_ok("我爸和我妈都是老师，我也是老师", "老师")` → False（期望 True）。修复：改「所有分句都含 fam_word 才排除」或优先保留不含 fam_word 分句。

- **[P3] mood_service 置信度 None 解引用** | `services/mood_service.py:321` | `int(current['confidence'] * 100)` 若 DB mood_records.confidence 为 NULL → None*100 TypeError；外层 `if current:` 不保护字段级 None。修复：`(current.get('confidence') or 0) * 100`。

- **[P3] affection_events 审计链 +6.0 无日志跳变** | `services/affection_engine.py`（recalculate 路径）| id=30（16:32 total_after=62.1）→ id=33（18:49 total_before=68.1→68.0 decay）中间 +6.0 涨分无事件行——R3 开发期间一次未留痕的中间写入；最终 recalc id=62 total_before=68.0 衔接正确，不影响 73.9 终值，但审计链断档。属"好感度审计"登记范畴补充证据。

- **[P3] `_startup_probe` 空表残留** | `data/loveai.db` | 单列 id、0 行的一次性探针表，schema 迁移未清理。无害但属垃圾 schema。

- **[P3] affection_stage_log 未记录蛋卷 6→7 跃迁** | `services/affection_engine.py` | 蛋卷 stage 6→7 在 affection_events id=62 有审计（stage_before/after 已记），但 affection_stage_log 表仅 demo_linwan_001 6 行，蛋卷无 stage_log 行，两表口径不一致。

### 需求对照差异（第 5 轮）

- **[P3] R3.3-82 立绘路径文档写错但代码正确** | `docs/功能需求文档.md:4197` 写 `assets\models\cybergf\character.png`，实际文件在 `desktop-pet-electron\assets\models\cybergf\`（frames/、character_final.png、character_fullbody.png 齐全）；代码 `app/widgets/immersive_mode.py:304-307` 用 os.path.join(root, "desktop-pet-electron", ...) 正确解析 + `assets/pet_portrait/master_keyed.png` fallback。仅文档笔误，非运行时 bug。建议改文档。
- R3.3-84 成就勋章素材全部在位（medal_master_source.png 2.08MB / medal_slots.json / compose_medal.py / achievement_medal_template_v3.png），无差异。
- R3.3-30 三层故障分级路由已落地（free_model_router.py:24-39 docstring：5xx 熔断 / 429 同模型退避+24h 冷却 / 401·403 不进重试链），无差异。

### 非 bug 说明（附证据）

- **DB 核实 18 项全 PASS**：integrity=ok；chat_messages 24,489（蛋卷 11,608 不动）；deception 5,574 空串 0；loyalty 28 行 score 全 50.0（双轨反制线未自然积累，R3.3-81 已知待办）；persons 323（=324−僵尸主行）；is_active=1 仅蛋卷；僵尸 wx_brandprivatemsg 各表残留 0；蛋卷 scores_json 19 维与 R3 日志:95 重算结果分毫不差（trust/emotional_value/future_alignment/romance/intimacy 触顶 100、chat_resonance=0.0、respect=46.7、security=59.77、humor=51.0）。
- **loyalty source 分布 27×migrate_r2_unify + 1×migrate_r2**（蛋卷行 R2 遗留，R3 剥离循环因蛋卷本就无 loyalty 键跳过，fix_20261103_r3_data_cleanup.md:48,88 自述"原样未动"）：功能无影响，仅 source 标签不统一。
- **sqlite_sequence 滞后**（deception_events seq=6193>5574、loyalty seq=29>28）：DELETE 后未重置自增序列，纯 cosmetic。
- **GUI WARNING 均为外部渠道**（ollama 桥超时、pollinations 402 FREE_LIMIT、llm7 model_unavailable、[bg] 人物处理超 30.0s 超时保护），非代码 bug。
- **event_bus / bridges（10 座桥）/ cycle / medal / stats / portrait / tutorial / tray / shortcuts**：防御性 try/except 完善，medal float(target) 全部包异常，无崩溃路径。
- **硬编码路径扫描（services/+app/）**：仅 a5_emulator.py:36-39（BlueStacks/Nox/MuMuPlayer/LDPlayer，冻结采集器非运行时）、pet_launcher.py:324-325（npm.cmd PATH 兜底，可接受）、train_d512_l8_cont.py:7（注释）——R3 修的 loveai_gpt 无漏网运行时硬编码。
- **persona_extraction_full.json:23 notes 二进制垃圾**：登记项同例复现，非新增。
- **config.json 无 chat_retention 段**：chat_retention.py:30 内置默认，config 覆盖为可选，非 bug。

## 汇总（第 5 轮）

- 本轮新增：**P2×1 + P3×5 = 6 条**（无 P0/P1）
- R3 修复核实：第 4 轮 11 条 + R2 遗留 3 项**全部落地验证 PASS**（DB 18 项 + 代码回归逐文件）
- pytest 子集 243 passed / 0 failed；R3 验证轮全量 2543 passed/2 skipped/0 failed
- 最值得修：**financial_analyzer LLM 路径无 schema 校验（P2）**——生产已出现 unknown/0 落库，gift 检查恒 dangerous；修法明确（非法值回退兜底路径）
- 登记待人工（不重复报）：OpenRouter key 明文、二进制垃圾 1,755（提取侧已缓解）、workflow JSON 引用独立脚本不存在

---

## [第6轮] 2026-11-03 06:00

> 基线 = R4 完成（commit 82e41ce + tag fix_20261103_r4，工作树干净）。R4 已闭环第 5 轮 6 条 + 文档笔误。本轮核实 R4 修复结果 + 回归审查 + 找新 bug。

### 测试结果

- pytest 子集 `-k "memory or chat_assist or wechat or deception or compass or preference"` = **243 passed / 0 failed**（22.2s）
- 唯一 warning：affection_engine.py:444 `datetime.utcnow()` DeprecationWarning（非本轮回归）

### R4 修复回归审查（逐文件）

| 改动 | 回归审查结果 |
|---|---|
| financial_analyzer.py:453-503 _validate_llm_report | ✅ 校验逻辑正确（dict 类型→consumption_level strip+lower 查枚举→limit float+NaN+[1,1e6] 区间→stress 0-100）；兜底真被调用（:145 校验→:152-153 失败回退 _estimate_from_signals）；合法值透传无误判（test 用 mid_high/5000/40 通过）；consumption_level 下游不读（check_demand_feasibility:244-250 只读 limit 算 ratio，枚举仅展示字段）——**但存量脏数据未清，见新 bug #1（P1）** |
| chat_importer.py:129 any→all | ✅ 逻辑正确；回归用例手算：「我爸职业是老师，我职业也是老师」→保留老师 ✓；「我爸是医生」→排除 ✓；「我爸是医生，我在专升本」→医生排除/专升本保留 ✓——**但无测试覆盖，见新 bug #2（P2）** |
| mood_service.py:321 or 0 | ✅ 正确；其余字段级 None 排查：emoji/name 来自 MOOD_TAGS.get 恒存在、source 有 DEFAULT 'manual'（DB 51 行 0 NULL）、context 有 or 守卫——无其他 None 风险 |
| affection_engine _maybe_log_stage_up + recalc 补记 | ✅ 幂等（:686-687 sb != sa 才 INSERT；recalc 二次跑 before==after 不插）；4 处调用点（:825/:1078/:1516/:1535）全走同一守卫；DB 实测 id=13 在档——**但无 UNIQUE 约束，见新 bug #3（P3）** |
| persona_extraction_full.json 重跑 | ✅ 1,921B / SHA256 454f0aa5… / 零 b'\x / total=11,608 / 三字段有值 |
| docs:4196 desktop-pet-electron 前缀 | ✅ 已修（R3.3-82 文档笔误） |

### R4/第 5 轮清单修复状态核实

| 项 | 状态 |
|---|---|
| W5-1 financial_analyzer schema 校验（新写入） | ✅ 已修（存量数据问题见新 bug #1） |
| W5-2 分句连坐 any→all | ✅ 已修 |
| W5-3 mood NULL confidence | ✅ 已修 |
| W5-4 +6.0 跳变（game_system 直 UPDATE 不写 events） | ⏳ 已登记仍在（game_system.py:270-274 仍直 UPDATE current_affection 无 INSERT events；62.1→68.1 断链证据见下方） |
| W5-5 _startup_probe DROP | ✅ 已 DROP（sqlite_master 无此表，表数 39） |
| W5-6 stage_log 补记 id=13 | ✅ 已补（DB 行 13, 0d3d74cd, 6→7, 73.9） |
| R4-补1 config first_run 外部回写 | ⏳ 已登记仍在（main_window.py:334 写顶层 onboarding_done；config_service.py:110 每次 set() 全量覆写，settings_dialog 约 30 次 set=30 次全量写盘） |
| R4-补2 侧卡 JSON 零垃圾重跑 | ✅ 已重跑 |
| R3.3-82 文档笔误 | ✅ 已修 |

### 新 bug（第 6 轮新增）

- **[P1] R4 只修新写入未清理存量脏数据 → 4 个 person 需求可行性恒判 dangerous** | `services/financial_analyzer.py:244-248`（get_latest_report 直接读行不重校验）| DB 实测 financial_reports 最新行 `suggested_amount_limit=0` 的 person 有 4 个：person_4308df538e92（level='无'）、wx_YONG692282836（level='low'）、wx_Lee512769（level='无'）、wx_nimapi766492069（level='unknown'）。check_demand_feasibility :247 `limit<=0 → ratio=inf` → :268-272 恒 dangerous，任何金额需求全被否决。另有 12 个 person 最新行 consumption_level 为中文枚举（'中'×8/'中高'×1/'低'×1/'无'×2），limit 合法不触发 ratio=inf 但与 R4 新约定不一致。复现：对上述 4 人任一创建需求任务必返回 dangerous。修复：迁移脚本清理旧行（标记/删除/读时重校验触发重算）。

- **[P2] R4 两个核心修复均无单元测试覆盖** | `tests/test_financial_analyzer.py` + `tests/` 无 test_chat_importer* | test_financial_analyzer.py:99-118 只测合法 LLM（mid_high/5000）与 LLM=None 兜底，无 consumption_level="unknown"/limit=0/-100/NaN/1e9 的 invalid 用例验证 _validate_llm_report 返回 None 走兜底；chat_importer any→all 修复无任何测试文件（Get-ChildItem tests -Filter "*chat_importer*" 空）。风险：后续重构静默回退 any() 或放过非法枚举。修复：补 invalid 用例 + 分句过滤参数化测试。

- **[P3] affection_stage_log 无 UNIQUE 约束，幂等纯靠应用层** | `services/affection_engine.py:689-694` | schema 无 UNIQUE(person_id, stage_to)；recalculate_from_history 与 game_system._writeback_affection_delta（直 UPDATE current_affection）并发交错时 total_before 可能读到被改写值，同一次跃迁被两条路径各插一条 stage_log。当前串行调用不触发，无 DB 层兜底。修复：加 UNIQUE 约束或守卫原子化。

- **[P3] Onboarding 双写标记不一致** | `app/widgets/onboarding.py:40`（写 `data/onboarding_done.json`）vs `app/widgets/main_window.py:321,334`（读/写 config.json 顶层 onboarding_done）| main_window 只查 config.json，从不读 data/onboarding_done.json；config.json 被重置/删除但 marker 文件仍在 → 引导再次弹出（反向亦然）。两套标记无同步逻辑。修复：统一单一标记源。

- **[P3] affection_snapshots 无蛋卷快照** | `affection_snapshots` 表 | 14 行全部为 demo_linwan_001（2026-09-27~10-10），真实活跃 person 0d3d74cd 0 行快照——每日快照任务从未对真人对象跑过。复现：`SELECT count(*) FROM affection_snapshots WHERE person_id='0d3d74cd'` = 0。修复：快照任务接真实 person。

- **[P3] focr.exe 运行时硬编码绝对路径** | `services/loveai_gpt/python/ocr_franken.py:37-38` | DEFAULT_FOCR_CANDIDATES 含 `F:\LoveAI_Tools\franken_ocr\focr.exe` 与 `G:\Portable\franken_ocr\focr.exe`；该候选被 `services/vision_collector.py:279` 在 rapidocr 失败时 from ocr_franken import FrankenOCR 真调用（Path.exists() 兜底不存在则跳过，但属不可移植盘符路径）。修复：改 runtime_paths 或环境变量。

### 需求对照差异（第 6 轮新发现）

- **[P2] R3.3-42 自报矛盾仍未收口** | `gateway/app/providers/registry.py:134-147` | 条目 huggingface_ssh：is_zero_config=True, needs_verify=False, enabled_by_default=**True**, priority=**1**（最高）, default_base_url="ssh chat.hf.co"；而 services/hf_ssh_channel.py 是 disabled 占位（exit=255 不可达），实际实现在 gateway/app/providers/ssh_chat.py。文档自注"两处口径矛盾，待统一"——截至本轮仍未统一；priority=1+enabled_by_default=True 可能让网关优先路由到不可达端点。

- **[P3] R3.3-46 文档/实现命名漂移** | `services/superstition_playalong.py` | 需求写"新增 services/superstition_handler.py"+"话术库在 knowledge/superstition_scripts.md"；实际模块为 superstition_playalong.py（detect_superstition/generate_playalong_response/maybe_playalong 三函数齐全），knowledge/superstition_scripts.md 不存在，话术载体实为 knowledge/belief_bridge.json（已存在）。功能在、命名漂移。建议改文档。

- R3.3-33（scam_patterns.py 六模式+SCAM_CHAINS 时序链+detect_scam_stage）、R3.3-45（persona_analyzer.py:4606 PERSONA_LAYERS+:4616 build_persona_6layer）、R3.3-60（task_engine.py:1917/:2072/:2142 三上游）均落地无差异。

### 非 bug 说明（附证据）

- **DB 核实 20 项全 PASS**：表数 39（_startup_probe 已 DROP）；integrity=ok；chat_messages 24,489（蛋卷 received 4,190/sent 7,418=11,608 不动）；deception 5,574 空串 0；loyalty 28↔28 集合相等；scores_json 19 键无 loyalty；蛋卷 total=73.9/recalc id=62（68.0→73.9 stage 6→7）/stage_log id=13（6→7@73.9）；persons 323 is_active 唯一；17 张 0 行空表未碰；persona JSON 1,921B SHA256 454f0aa5 零 b'\x；孤儿行 0（chat/affection/loyalty/ca/deception 的 person_id LEFT JOIN 全空）；WAL=0B 已 checkpoint。
- **sqlite_sequence 落差**（chat seq=1,089,422 vs 24,489 等）：历史 purge/删除所致（bak_20261102_before_groupchat_purge 佐证），非异常。
- **W5-4 补充证据（已登记范畴）**：affection_events 蛋卷 id=30（16:32 total_after=62.1）→ id=33（18:49 total_before=68.1）中间 +6.0 无轨迹；唯一 recalc id=62 是 68.0→73.9。即 62.1→68.1 与 68.0→73.9 两段中前者完全无审计。登记项同源，不重复报。
- **config.json**：mtime=2026-11-03 04:23:15（01:02:46 异常 mtime 已被后续回写覆盖）；first_run=false / onboarding_done=true；无 chat_retention 段（走模块内默认 keep 500/max_age 180）；openrouter_key 在 llm.free.openrouter_key（人工项）。
- **persona 目录**：persona_extraction_full.json=1,921B（mtime 05:26:15）；persona_extraction.json.bak_20261103_r3_sidecard=1,461B 仍在（R3 备份未删）。
- **硬编码路径扫描**：除 ocr_franken.py（新 bug #6）外命中均为 vendored/build 文件或注释（rag_service.py:268、utils.py:500-502），非 LoveAI 业务运行时路径。
- **GUI WARNING 均为外部渠道**（free_model_router 超时/model_unavailable/pollinations 402），无 Traceback。
- **emotion_analyzer / voice_pipeline**：.get() 带默认值 + except 兜底，无 None/枚举问题。

## 汇总（第 6 轮）

- 本轮新增：**P1×1 + P2×2 + P3×4 = 7 条**（新 bug 6 条 + 需求差异 P2×1/P3×1 计 2，合计 7）
- R4 修复核实：6+2 项**全部落地验证 PASS**（DB 20 项 + 代码回归逐文件）；pytest 子集 243 passed / 0 failed
- 最值得修：**financial_reports 存量脏数据（P1）**——R4 修了新写入但 4 个 person 最新行 limit=0 仍恒判 dangerous；修法明确（迁移清理或读时重校验）
- 登记待人工/跟进（不重复报）：W5-4 +6.0 跳变（已登记，62.1→68.1 补充证据）、config first_run 回写（已登记，settings_dialog 30 次全量写盘确认）、二进制垃圾 1,755 红线、OpenRouter key、workflow JSON 脚本

---

## [第7轮] 2026-11-03 07:00

> 基线 = R5 完成（commit 1e263ae + tag fix_20261103_r5，工作树干净；pytest 全量 2550 passed/2 skipped/0 failed）。R5 已闭环第 6 轮 8 条。本轮核实 R5 修复结果 + 回归审查 + 找新 bug + 外部并发 mtime 复核。

### 测试结果

- pytest 子集 `-k "memory or chat_assist or wechat or deception or compass or preference"` = **243 passed / 0 failed**（22.1s）
- 补充 `test_financial_analyzer.py + test_chat_importer_occupation.py` = **19 passed / 0 failed**（2.7s，R5 新增/修改测试全绿）
- 无失败 traceback

### R5 修复回归审查（逐文件）

| 改动 | 回归审查结果 |
|---|---|
| financial_analyzer 存量迁移（37 行+report_json 同步） | ✅ 列与 report_json 在 consumption_level/limit 上 0 mismatch；枚举 low32/mid41/mid_high2 无中文/unknown；4 原坏 person limit=6765（=5500×1.5×0.82 精确吻合）/ratio(500)=0.074；get_latest_report(:428 update) 与 _save_report(:763) 同源同步——**但 stress_index 列 vs JSON 有 2 处残留不一致，见新 bug #3（P2）** |
| game_system interaction_writeback 审计 | ✅ 事务位置正确（BEGIN IMMEDIATE :249 → UPDATE :270 → INSERT :278 → commit :297，同事务；异常 rollback+raise 无半写）；列对齐 affection_engine._log_event——**但暴露既有双写问题，见新 bug #1（P2）** |
| affection_engine INSERT OR IGNORE + 唯一索引 | ✅ CREATE UNIQUE INDEX IF NOT EXISTS 幂等重复跑不报错；库 3 行无重复（蛋卷 6→7@73.9 + demo 4→5/5→6） |
| onboarding/main_window first_run 收口 | ✅ 收口真实有效：main_window 经同一存活 ConfigService 读(:321)/写(:338-339)；settings_dialog set_all 是 merge 不替换，onboarding_done 不被回写；onboarding.py is_first_run 现仅单测注入缝 |
| affection_snapshots 接真实 person | ✅ take_daily_snapshot 接 apply_daily_decay:1243-1246（DELETE+INSERT 当日幂等）；蛋卷快照 id=29（2026-11-03/73.9）在档 |
| ocr_franken 四层路径 | ⚠️ 半修：app_root 冻结感知正确、随包路径与 DEFAULT_FOCR_MODEL_DIR 一致——**但解析优先级反转，见新 bug #2（P2）** |
| registry huggingface_ssh 收口 | ✅ enabled_by_default=False/priority=80；zero_config top3 仍 llm7/pollinations/ollama 未被破坏；main.py:136 只注册 verified_ok（huggingface_ssh 本就不进路由表）——**同类矛盾未收口，见新 bug #5（P3）** |
| 新测试质量 | ✅ test_financial_analyzer:120-147 真断言 invalid 全回退 None + " HIGH "→"high" 归一；occupation 5 例独立 test 函数覆盖到位 |

### 第 6 轮清单修复状态核实

| 项 | 状态 |
|---|---|
| W6-1 financial 存量迁移（枚举全标准+limit 重算+report_json 同步） | ✅ 已修（stress_index 残留见新 bug #3） |
| W6-2 单测补齐（financial invalid + occupation 5 例） | ✅ 已修（19 passed） |
| W6-3 huggingface_ssh 注册表收口 | ✅ 已修（同类矛盾见新 bug #5） |
| W5-4 interaction_writeback 审计行 | ✅ 代码已修（生产库行=0=前向路径，重启后真实交互自然产生） |
| W6-4 stage_log UNIQUE 索引 | ✅ 已修（3 行+唯一索引在位） |
| W6-5 Onboarding 双写统一+first_run 根因 | ✅ 已修（收口有效）——**但根 config.json 侧 first_run=true 未被覆盖，见新 bug #4（P2）** |
| W6-6 affection_snapshots 接真实 person | ✅ 已修（蛋卷快照在档） |
| W6-7 ocr_franken 四层路径 | ⚠️ 半修（env 优先级被 PATH 抢占，见新 bug #2） |
| W6-8 R3.3-46 文档标注 | ✅ 已修（仅文档） |
| A3 外部并发 mtime 复核 | ✅ 冻结区 20 文件全部 ≤ R5 提交 06:47:08，无 AFTER_R5；shm/wal 晚于提交系只读打开 WAL 触碰（-wal=0 字节），非外部并发 |

### 新 bug（第 7 轮新增）

- **[P2] game_system 与 affection_engine 双写 current_affection，随机增量泄漏进权威 scores_json** | `app/service_facade.py:1203` + `:1209`；`services/game_system.py:270-296` | 同一轮 analyze_chat 中 service_facade 先 `_update_affection_from_analysis`（→affection_engine.update_from_message 对 current_affection 绝对重算 INSERT OR REPLACE），紧接着 game_system.record_interaction 又 `UPDATE total_score=旧值+random(1~3)` 并 `scores_json.intimacy/trust += di/dt`。两套打分模型写同一行：game_system 随机增量会泄漏进 affection_engine 的权威 scores_json 维度。复现：任意一轮 analyze_chat 后查 current_affection.scores_json，intimacy/trust 比推理层应得值多随机 2~5。非 R5 引入（F-R2-2 既有），R5 加的 interaction_writeback 审计行使其重启后显性化。修复：两路径合并打分或隔离写域（game_system 只写内存侧分，持久化归 affection_engine）。

- **[P2] ocr_franken env 优先级被 PATH 抢占（R5 四层解析半修）** | `services/loveai_gpt/python/ocr_franken.py:120-128` | `_find_focr()` 第一行 `shutil.which("focr")` 命中即 return，早于 DEFAULT_FOCR_CANDIDATES 循环（env OCR_FOCR_EXE 在循环首位 :55-57）。docstring :48-53 承诺"env 最高优先"，实际顺序为 PATH → env → 随包 → F:/G:。复现：设 OCR_FOCR_EXE=D:\custom\focr.exe 且 PATH 内有旧版 focr → 用 PATH 旧版而非 env 指定版。修复：先查 env 再 which。

- **[P2] 双 config.json 的 first_run/onboarding_done 矛盾（R5 只修了 data/config.json 侧）** | `config.json:5`（根，first_run=true 无 onboarding_done）vs `data/config.json:5,147`（first_run=false + onboarding_done=true）；`services/config_service.py:16` 默认 `config_path="config.json"`（相对路径，从项目根启动加载根 config.json） | is_first_run()（config_service.py:122-123）从根目录启动返回 True → 已完成新手引导的用户再次进入 onboarding。复现：从项目根 `python -c "from services.config_service import ConfigService; print(ConfigService().is_first_run())"` → True（应 False）。修复：统一单一 config 源或根 config.json 同步 first_run=false。

- **[P2] financial_reports report_json 与列 stress_index 不一致（R5 迁移残留）** | `data/loveai.db` financial_reports id=63/65 | 列 stress_index=88（取整），report_json 内嵌 "stress_index": 88.53（浮点原值）——R5 迁移把列取整但未同步 JSON 键。消费侧若读 report_json 拿 88.53、读列拿 88，两口径不一致。复现：`SELECT id, stress_index, report_json FROM financial_reports WHERE id IN (63,65)`。修复：同步重建这两行 report_json 的 stress_index 键。

- **[P3] registry 同类矛盾未收口：free_llm_com/ovhcloud_anon/nvidia_build 仍 enabled_by_default=True 但 verified_bad** | `gateway/app/providers/registry.py:167,181,337` | 与 R5 修的 huggingface_ssh 同类（enabled_by_default=True 但 _PROBE_RESULTS :1387-1390 标 404/DNS/404）；main.py:136 只自动注册 verified_ok 故不实际路由，但 dashboard 展示/手动开启时误导。修复：同 huggingface_ssh 收口。

- **[P3] 根 config.json 的 wechat.monitor_enabled 仍为 true（R3.3-70 决策要求 false）** | `config.json` wechat 段 | data/config.json 已 false 且 config_service.py:60 兜底默认已改 false，但根 config.json 文件里 "monitor_enabled": true 未同步。若从根目录启动加载根 config.json，微信监听闸仍打开。修复：同步根 config.json。

- **[P3] financial_reports summary 字段类型不一致** | `data/loveai.db` financial_reports id=6/61 | 73 行 summary 为字符串，2 行（prod_demo/wx_Lee512769）report_json 内 "summary": 0（整数）。类型不统一可能触发下游 JSON schema 校验或字符串拼接报错。修复：统一为字符串。

- **[P3] scam_patterns total_hits 实为加权和却按"信号数"措辞** | `services/scam_patterns.py:353,360,385` | `total_hits=int(round(top_raw))` 而 top_raw=Σ(n*weight)（:322）非原始信号条数；advice 写"聚集了 N 个信号"会高估；阈值 MIN_SIGNALS=3 作用于加权和（2 个 1.5 权重信号即达 3）。设计偏差非崩溃。修复：措辞改"信号强度"或阈值用原始计数。

### 需求对照差异（第 7 轮）

- **R3.3-86~90 不存在**：docs/功能需求文档.md 最后一条为 R3.3-85（L4252），其后无条目，对照区间为空。
- **R3.3-61~76 逐条核对无新差异**：61（话术 264 条/12 场景在冻结区 script_library.py）✅ / 62（output_normalizer+quality_check）✅ / 63 ✅ / 64 ✅ / 65（87 条 provider 注册表）✅ / 66（OpenRouter eligible=2<3 已知登记）✅ / 67（仅 Cherry Studio 已知登记）✅ / 68（未开发如实登记）✅ / 69（暂缓）✅ / 71 ✅ / 72（部分落地如实登记）✅ / 73（桌宠视觉部分完成已登记）✅ / 74（技术债已登记）✅ / 75（OBJECTIVE_KEYS 六维无 loyalty 已确认，与 R3.3-78 待拍板一致）✅ / 76（桌宠打包已登记）✅。所有遗留均已在文档状态行如实登记，无未登记差异。

### 非 bug 说明（附证据）

- **DB 核实 R5 修复整体 PASS**：integrity=ok、表数 39、chat_messages 24,489（蛋卷 11,608 received 4,190/sent 7,418 不动）、deception 5,574 空=0、loyalty 28↔current_affection 28、scores_json 19 键无 loyalty、蛋卷 total=73.9/stage 7、stage_log 3 行+唯一索引、snapshot 蛋卷 2026-11-03/73.9/19 键、interaction_writeback=0（前向路径）、persons 323 is_active 唯一、蛋卷三字段非空+soul_path 相对路径。
- **deception_events 蛋卷 5,430 行（97.4%）非异常**：微信历史导入回填数月前对话，检测器对回填消息逐批跑批产生事件，时间戳跟随消息原始时间（最早 2026-04-14），event_type 分布（late_night 4,594/interest_reaction 561/thirdparty_badmouthing 419）为正常产出。
- **sqlite_sequence 落差**（affection_events seq=62 vs 57 等）：历史删除所致，无异常。
- **冻结区 mtime 复核**：knowledge\ 代表文件 ≤2026-10-04、wechat_*.py 最新 services\loveai_gpt\python\wechat_db_export.py=04:25:54、boost_glide_planner.py=2026-10-30，全部 ≤ R5 提交 06:47:08，无 AFTER_R5；loveai.db=06:20:06 符合先改库后提交时序。
- **loveai.db-shm/wal 晚于 R5 提交非外部并发**：-wal=0 字节无页写入，-shm 为只读 mode=ro 打开 WAL 库自动触碰共享内存索引所致。
- **config 备份齐全**：loveai.db.bak_20261103_r5_financial_data(06:18) / bak_20261103_r5_snapshots(05:24) / bak_20261103_r4_startup_probe(05:24)。
- **GUI WARNING 均为外部渠道**（llm7 model_unavailable 400、pollinations 402 FREE_LIMIT 45s/IP），free_model_router 正确熔断 fallback，非代码 bug。
- **vision_collector move_offscreen**（:165 移 (-32000,0)/:181 复位 (0,0)）：文档化离屏抓屏权衡，覆盖原窗口坐标属设计取舍。
- **persona_extraction_full.json 健康**：1,921B、UTF-8 零垃圾、三字段有值、layers 0~5 有内容、family_context（双亲/离婚中/弟姐哥）、total=11,608 与 DB 吻合；persona_profile.json 78,463B / SOUL.md 3,132B / personality.json 2,095B 在位。
- **scam_patterns next()**（:368-370）：stage_stats 与 SCAM_CHAINS 同源不会 StopIteration。

## 汇总（第 7 轮）

- 本轮新增：**P2×4 + P3×4 = 8 条**（无 P0/P1）
- R5 修复核实：8+1 项**整体 PASS**（DB 全项 + 代码回归逐文件；ocr_franken 半修、financial stress_index 残留、根 config.json 未覆盖 3 个角落见新 bug）
- pytest 子集 243 + 补充 19 = 全绿 0 failed；R5 验证轮全量 2550 passed/2 skipped/0 failed
- 最值得修：**双写 current_affection（P2）**——service_facade 里 affection_engine 权威重算与 game_system 随机增量写同一行，scores_json 维度被污染，且 R5 审计行重启后显性化；**根 config.json first_run=true（P2）**——R5 只修了 data/config.json 侧，从根启动 is_first_run() 仍 True 会重复 onboarding
- 登记待人工/跟进（不重复报）：二进制垃圾 1,755 红线、workflow JSON 脚本、OpenRouter key、R3.3-78、微信两开关（data/config.json 侧已 false，根 config.json 侧见新 bug #6）、E2E 只读、冻结区只登记、外部并发 mtime（本轮复核无新异常）
