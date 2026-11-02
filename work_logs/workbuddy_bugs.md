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
