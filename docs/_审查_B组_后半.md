# B组 后半需求符合性审查（行871-1695）

> 审查范围：需求日志行 871-1695（十三章 灵魂质感 + 十四章 C47~C67）
> 方式：只读审查，未改任何代码；`desktop-pet-electron/` 未动。
> 审查时间：2026-10-31

## 一、逐条核对表

| 编号 | 需求摘要 | 日志声明状态 | 实际代码状态 | 证据（文件:行号/函数名） | 判定 |
|---|---|---|---|---|---|
| 13.4-模块1 | 感受定义层 affect_definer.py（记忆写入时自动打 affect_tag/intensity/reason，纯规则不调LLM，long_term_memory加3列） | 🚧进行中 | 纯规则判定完整实现；每次 add_memory 时跑 define_affect；3列经 ALTER TABLE 补列；短期连锁 record_reaction/current_reaction 已接主流程 | services/affect_definer.py:230 define_affect；services/memory_service.py:427-432 写入时判定、:159-163 ALTER TABLE 补列；app/service_facade.py:1325-1326 record_reaction、:1495-1496 current_reaction | ✅ 真落地 |
| 13.4-模块2 | 反思记忆层 reflective（第五层；affect_intensity≥7自动生成反思；prompt权重最高） | 🚧进行中 | VALID_LAYERS 含 reflective；≥7 自动 _insert_layer("reflective")；注入顺序 authors_note 后、world_info 前（次高权重） | services/memory_service.py:39 VALID_LAYERS、:469-483 自动写反思、:1464-1467 reflective 块次高权重注入 | ✅ 真落地 |
| 13.4-模块3 | 感受加权遗忘衰减（≥7衰减减半0.5x；负面再打0.7折） | 🚧进行中 | apply_decay 用 SQL CASE 一行一策：普通90天×0.7/30天×0.9；高情绪≥7 ×0.85/0.95（衰减幅度恰为0.5倍）；高情绪+负面 ×0.895/0.965（再×0.7）；由后台调度调用 | services/memory_service.py:1553-1623 apply_decay（_mult_case）；app/background_scheduler.py:254 memory.apply_decay(person_id) | ✅ 真落地 |
| 13.4-模块4 | 连续性/身份感 identity_state.py（记录她是谁/关系状态/上次聊到哪；重启加载；注入 system prompt 开头） | 🚧进行中 | IdentityState 持久化 .state/identity_state.json；inject(person_id) 产出身份块；service_facade 把身份块 join 后前置拼到 system_prompt 最前 | services/identity_state.py:70 class IdentityState、:125 载入；app/service_facade.py:1487-1490 inject、:1569 `system_prompt = "\n".join(_inject_parts)+"\n"+system_prompt` | ✅ 真落地 |
| 13.9 | 状态：🚧进行中（子代理执行中）；落地报告"待产出" | 🚧进行中 | 4模块已全部落地且接线；落地报告文件已存在（日志行1040写"待产出"已过时） | docs/灵魂质感落地报告_20261028.md（14819 bytes）已存在 | ⚠️日志过时（代码超前） |
| C47 | 微信/QQ实时接入（实时监听对方消息→AI收；一键发送；扩QQ/飞书/钉钉） | ⬜登记待评估 | 窗口检测(wechat_detector) + 截图OCR监控(wechat_vision_monitor，ctypes FindWindow+后台线程)已实现并注册为导入法 B01；但"实时新消息→触发AI回复"闭环未接线；"自动填入微信输入框"是 stub | app/wechat_detector.py:60 get_wechat_window；services/wechat_vision_monitor.py:42 start_monitoring；services/wechat_access_manager.py:139-141 注册B01；services/batch7_group1.py:19-22 fill_wechat_input 返回 ready:False | 🟡 部分落地 |
| C48 | 防封号策略（频率限制/行为模拟/多账号轮换/异常告警） | ⬜登记待评估 | grep 不到任何微信侧限频/行为模拟/轮换代码 | — | ⬜ 未实现 |
| C49 | RAG知识库体系（导入记录做成可对话KB；回答时自动召回；多平台服务） | ⬜登记待评估（日志称"知识图谱还没真正用起来"） | RAG召回已真接线：self._rag.build_context(chat_text, max_chars=1500) 5s硬超时，注入生成 knowledge=rag_context，并在回执标记 rag_context_used；knowledge_graph 表存在。多平台KB服务未做。**日志"还没真正用起来"已过时** | app/service_facade.py:1350-1367 build_context、:1479 注入 knowledge=rag_context、:1961 rag_context_used；models/database.py:644 knowledge_graph 建表 | 🟡 部分落地 |
| C50 | 微信远程桌面转发+OCR（BilldDesk 转发→OCR读→AI回复→填入输入框） | ⬜登记待评估 | 本地窗口截图+OCR读已做（wechat_vision_monitor，非远程桌面）；但远程桌面转发未部署；检测新消息自动触发回复未做；自动填入输入框 stub | services/wechat_vision_monitor.py:12-60（本地FindWindow截图）；services/batch7_group1.py:19-22 发送stub | 🟡 部分落地 |
| C51 | 微信AI自动回复防封多方案对比（企业微信API/远程桌面OCR/Hook/网页协议） | ⬜登记待评估 | 纯方案对比表，无任何对应代码实现 | — | ⬜ 未实现 |
| C52 | 数字生命内核12层（energy/内分泌/执念池/自主唤醒/生命监护仪/休眠恢复/顿悟/注意力倾斜/旧记忆退役/编译器） | ⬜登记待评估 | grep energy_level/autonomous_wake/dopamine/cortisol/obsession/life_core 均无生产代码命中（仅心理学词典/affection_engine 无关命中） | — | ⬜ 未实现 |
| C53 | 命理/星座"万能适配"（12×12星座配对理由矩阵本地写死；LLM只润色；分场景话术） | ⬜登记待评估 | 有旧模块 superstition_playalong.py（R3.3-46，顺势接住迷信话题），但**无** 12×12 两两"配的理由"矩阵，无分场景话术层 | services/superstition_playalong.py（仅识别+playalong话术，无兼容矩阵） | ⬜ 未实现 |
| C54 | 话术受控文件生命周期（正本存档/版本流转不覆盖/受控章发送前确认/显式状态机/SSOT） | ⬜登记待评估 | record_reply_choice 只写 training_collector.collect_interaction + train_engine.ab_learning，不写 strategy_history、不标"批准版正本"；strategy_history 仅 record_choice/update_outcome 日志，无草稿→批准→作废状态机、无版本号。与日志自评一致 | app/service_facade.py:5801-5817 record_reply_choice；services/strategy_history.py:45 record_choice、:90 update_outcome（无 approved/作废/换版字段） | ⬜ 未实现 |
| C55 | 模块"加载≠生效"保障体系（接线快照自动diff报警/链路探针/每模块self_check/降级可见性/混沌演练） | ⬜登记待评估 | 已有 startup_probe（R3.3-31 启动全量探活，ok/degraded/fail 分级）+ wiring_trace_20261030.md 静态基线；但新增要求的 def self_check() 全services无（仅打包脚本一个无关self_check）、接线快照启动自动diff/链路探针模拟消息/混沌演练均未实现 | services/startup_probe.py:3-16（R3.3-31探活）；grep `def self_check` 仅 scripts/build_dh_pack.py:475（打包用）；docs/wiring_trace_20261030.md（静态基线4183 bytes） | 🟡 部分落地 |
| C56 | 狗头军师四机制引擎层（dogmaster_orchestrator.py：承接→三分法→分支→语料兜底，接 chat_assist 出口） | ✅已落地 | 模块完整实现（check_emotion/three_way_split/classify_msg_type/build_branch/pattern_fallback/run）；chat_assist generate_replies 内调用 get_dogmaster_orchestrator().run()，to_prompt_block() 拼进 system_prompt（L707）；单测文件存在且正好 20 个 test_ 方法（与"20/20"声明一致；按约束未跑 pytest） | services/dogmaster_orchestrator.py:190 class、:372 run；services/chat_assist.py:408-416 调用、:707 `{dogmaster_block}` 注入prompt；tests/test_dogmaster_orchestrator.py（20个test_） | ✅ 真落地 |
| C57 | 朋友感军师人设（军师/朋友唠嗑/跨话题三模式切换；情绪感知回流；桌宠神态；损友TTS音色） | ⬜登记待评估 | grep friend_mode/advisor_mode/三模式切换 无生产代码；纯人设层规范 | — | ⬜ 未实现 |
| C58 | 高配8G pipeline（Silero VADv5 / Faster-Whisper Small / Qwen3 4B / Qwen3-TTS / MuseTalk） | ⬜登记待评估（设备升级后启用） | 全双工管线骨架存在（R3.3-14，VAD/ASR/LLM/TTS抽象接口+barge-in状态机）；stt_service 是真 faster-whisper 本地实现（base模型CPU int8，属现有轻量路线）；但 Silero VAD/SenseVoice/Qwen3-TTS/MuseTalk 高配后端均为可插拔抽象桩，未接真实模型 | services/voice_pipeline.py:1-31（骨架+离线桩）；services/stt_service.py:38 WhisperSTT（真faster-whisper base） | 🟡 部分落地 |
| C59 | 配置自适应+全双工实时对话（同一份代码按显存高/中/低自动分档） | ⬜登记待评估 | 全双工状态机+智能轮次已有（voice_pipeline + smart_turn + chinese_eot）；但"启动自检硬件按显存自动选高/中/低档位"的分档逻辑未实现 | services/voice_pipeline.py:63-70 PipelineState；services/smart_turn.py；services/chinese_eot.py | 🟡 部分落地 |
| C60 | 认知偏差破除模板（破除直线幻觉/社会时钟/祛魅未选路/断裂vs磨损；接入任务系统+方向罗盘） | ⬜登记待评估 | 话术素材参考，grep 无对应模板代码 | — | ⬜ 未实现 |
| C61 | 角色定义分离架构（人设Markdown写一次跨宿主适配；小模型分诊路由） | ⬜登记待评估 | 架构参考，无对应适配层代码 | — | ⬜ 未实现 |
| C62 | 本地数字人技术点（Silero VADv5 ONNX直上/SenseVoiceSmall替换whisper/待机预渲染+说话才激活状态机/CosyVoice3） | ⬜登记待评估（技术选型参考） | 技术选型参考；无 Silero ONNX / SenseVoice / 待机-激活显式状态机的生产实现 | — | ⬜ 未实现 |
| C63 | FreeLLMAPI免费模型网关对标（限流账本RPM/RPD/TPM/TPD预判、会话粘滞30min、20次故障转移链、Analytics面板） | ⬜登记待评估（日志称free_model_router"缺限流预判、会话粘滞、路由日志可追溯"） | **日志描述已过时**：free_model_router 已有 R3.4 路由内核——RateLimitLedger + RateLimiter 四维限流(RPM/RPD/TPM/TPD任一触顶跳过)、StickySessionStore 会话粘滞(_resolve_session_key/_sticky.set/get)、Cooldown429 分级冷却(2min/10min/1h/24h)、动态惩罚路由、snapshot 暴露 routed_via/tried/sticky/penalty。FreeLLMAPI 网关本身（Node服务/635模型池）未接入 | services/free_model_router.py:563 RateLimitLedger、:564 RateLimiter四维、:568 StickySessionStore、:567 Cooldown429、:1602-1667 sticky命中与回写、:1795-1869 snapshot指标 | 🟡 部分落地 |
| C64 | ECC智能体操作系统借鉴（持续学习v2置信度/验证循环pass@k/记忆钩子/子代理编排/AgentShield安全层） | ⬜登记待评估 | 外部框架参考，无对应新代码 | — | ⬜ 未实现 |
| C65 | jailbreaks越狱提示词借鉴（角色设定模板优化/safety_filter不过度过滤/prompt结构） | ⬜登记待评估 | 外部提示词库参考；safety_filter.py 真实存在（24108 bytes，与日志"24KB"一致）且已接 chat_assist.encode，但无基于jailbreaks仓库的新改造 | services/safety_filter.py（24108 bytes）；services/chat_assist.py:386-391 self.safety.encode | ⬜ 未实现 |
| C66 | AI记忆过载警示（记忆注入预算控制/艾宾浩斯近期高权重+历史触发加权/重要性加权截断/不做复杂场景分类） | ⬜登记待评估 | 记忆召回有固定 top_k（k=5/10 截断）；但无显式"system prompt 记忆长度预算/超预算截断最旧"、无艾宾浩斯近期高权重+历史触发频率加权。与行动项"记忆预算控制⬜"一致 | app/service_facade.py:1535 注释 recall k=5；services/memory_service.py:607 search_memories top_k=10（固定条数，非长度预算） | 🟡 部分落地 |
| C67 | 个微机器人完整形态（消息收集→指令解析→知识库/数据库增删改查→自动回复） | ⬜登记待评估（借鉴框架） | 外部项目参考；现有微信相关代码均为导入/OCR监控，无"指令解析→数据库增删改查→自动回复"的机器人闭环 | — | ⬜ 未实现 |

## 二、假阳性清单（日志说✅但代码没做）

本半段**唯一**标 ✅ 已落地的条目是 **C56**，经核查为真落地（模块存在 + chat_assist 接线 + prompt 注入 + 20个单测），**未发现"日志虚标✅但代码缺失"的假阳性**。

但发现 **3 处反向过时**（日志状态滞后于代码，主代理汇总时需注意——不是虚标，是"日志说缺/说在做，代码其实已做"）：

1. **13.9 灵魂质感状态行** —— 日志行1038-1040 写"🚧进行中（子代理执行中）""落地报告待产出"，实际 13.4 四个模块已全部落地并接线，且 `docs/灵魂质感落地报告_20261028.md`（14.8KB）已存在。日志状态应更新为✅完成。
2. **C49 RAG** —— 日志行1101 称"已有知识图谱模块，但还没有真正用起来"，实际 `service_facade.py:1350-1367` 已把 RAG build_context 接进实时生成链路并注入 prompt（knowledge=rag_context）。召回已"用起来"，只剩多平台KB服务未做。
3. **C63 free_model_router 缺口描述** —— 日志行1541 称"现有 free_model_router 缺限流预判（只靠429后切）、会话粘滞（多轮对话模型可能跳）、详细路由日志"，实际 R3.4 内核已实现 RateLimitLedger 四维限流预判 + StickySessionStore 会话粘滞 + Cooldown429 + 可追溯 snapshot。该"缺失清单"已不成立；真正未做的只是"直接接入 FreeLLMAPI 网关本身"。

## 三、代码→日志遗漏（代码做了但本半段日志没登记）

- **services/chat_style_enhancer.py** —— 真人打字感风格块（按 affect_definer 的8个tag查表出语气词/emoji/节奏），已在 `app/service_facade.py:1515-1531` 接线注入 system_prompt，本半段（十三/十四章）未提及此模块。
- **services/smart_turn.py + services/chinese_eot.py** —— 全双工智能轮次（TurnAction）+ 中文EoT断句检测，已 `voice_pipeline.py:44-54` 接入全双工管线（R3.3-35/36），本半段 C59 只提"全双工要做"，未登记这两个已落地的轮次/断句模块。
- **services/free_model_router.py R3.4 路由内核** —— 限流账本/会话粘滞/429分级冷却/动态惩罚路由均已实现，日志 C63 仍将其记为"缺失待对标"，属于已做未登记（反向遗漏，见上节）。

## 四、统计

- 总条数：25（十三章4模块 + C47~C67共21条）
- ✅ 真落地：5（13.4 模块1/2/3/4、C56）
- 🟡 部分落地：8（C47、C49、C50、C55、C58、C59、C63、C66）
- ⬜ 未实现：12（C48、C51、C52、C53、C54、C57、C60、C61、C62、C64、C65、C67）
- 🚧 半成品（纯stub）：0（注：fill_wechat_input 发送stub已并入 C47/C50 记为🟡部分落地，不单列）

> 备注：按任务约束未运行 pytest / npm install；C56"20/20通过"以测试文件中 `def test_` 计数=20 佐证，未实跑。`desktop-pet-electron/` 全程只读未改；`knowledge/` 冻结区未碰。
