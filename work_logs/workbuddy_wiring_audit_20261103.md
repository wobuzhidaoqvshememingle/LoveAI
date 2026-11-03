# WorkBuddy 全工程接线孤岛盘点（2026-11-03）

> 任务：回答"多少东西没接上线"。只读盘点，未改任何工程文件。
> 盘点范围：services\（顶层 191 + bridges 20 + collectors 36 + evidence_engine 8 + mini_love_model 9 + wechat_adapters 5 + archived_dead 1 = 270）、app\ 48、gateway\ 50、scripts\ 66 = **核心工程 434 模块**；services\loveai_gpt\ 自有代码 **95 模块**（vendor 镜像 1396 另计，非自有）。
> 方法：Python 全量扫描 543 生产文件 + 240 tests 文件的六类 import 引用图，重点结论全部人工 Read 调用点确认。所有结论带 grep 证据（文件:行号）。
> 历史报告对账：docs\P2死代码归因分析报告.md、docs\接线缺口逐个核对_20261031.md、docs\代码筛查报告_20261030.md。

---

## 一、总汇总数字

| 域 | 总模块 | 已活✅ | 孤岛⚠️ | 死代码❌ | 备注 |
|---|---|---|---|---|---|
| 核心工程（services 顶层+bridges+collectors+evidence+mini_love+wechat_adapters+app+gateway+scripts） | 434 | 381 | 20 | 33 | 详见 partA |
| loveai_gpt 自有代码 | 95 | 2（运行时）+78（离线脚本） | — | 15 | vendor 镜像 1396 第三方库另计 |
| **合计（自有代码）** | **529** | **461**（含离线脚本） | **20** | **48** | 另离线脚本 78 个不在启动链 |

**用户要的答案：529 个自有模块里，运行时真接上线的核心工程 381 + loveai_gpt 2 = 383；明确孤岛 20 + 死代码 48 = 68 个没接上线；另有 78 个 loveai_gpt 离线脚本不在生产启动链。**

## 二、核心结论（按优先级）

### P0（运行时接线断裂，影响主流程）
1. **nontext 整条死链**：nontext_processing.py / nontext_analysis.py / voice_emotion.py 三个模块互相引用但整条链无生产调用方——画像/好感度分析对红包、转账、语音消息持续"看不见"（nontext_annotations 表是唯一写入方且从未被调 → 生产空表）。
2. **微信语音消息从不转写**：transcribe_voice 函数存在，但微信消息链路零调用——收到语音消息直接丢弃，语音情绪识别（voice_emotion）也随之死。
3. **gateway key_router.py 整条 key 路由链未被 engine import**：gateway/app/providers/key_router.py 写了但 engine 不引用，API key 路由悬空。

### P1（登记但零调用 / 历史假报）
- ALL_SERVICE_MODULES 153 个登记名，至今零直接 import 的 7 个：character_file_renderer / digital_human / realtime_digital_human / portrait_generator / nontext_analysis / nontext_processing / hf_ssh_channel（自标 deprecated）。注意：get_module() 全工程仅 service_facade.py:566 一处业务自调——**登记≠接线**。
- **历史"已实现"声明复核（验收基准线，6 项）**：
  - ✅真接 1：speech_service 麦克风链路（application.py:1029 + shortcuts.py:121）
  - ⚠️半接 1：transcribe_voice（函数在但微信链路零调用）
  - ❌假报 4：voice_emotion（唯一引用方 nontext_processing:288 自身也是孤岛）、nontext_processing（表生产空表）、nontext_analysis（persona_analyzer.py:4635 自己写 raw SQL join 不走模块）、merge_emotion_hint（emotion_analyzer 零调用）

### P2（历史仍孤岛 / 新冒出孤岛）
- 旧报告 33 个孤岛：14 个已接上（G7d 接线波：action_panel/interaction_rhythm/superstition_playalong/psych_catalog/attribution_registry/realtime_feedback/tts_emotion 全在 analysis_orchestrator.py:682-782；baseline_surprise/proactive_outreach 在 background_scheduler.py:385/388；model_race 在 llm_gateway.py:585；level_clearing 在 game_system.py:324；commitment_model 在 orchestrator:215；onboarding.py 已被 main_window.py:34/333 真接）、**17 个仍孤岛**、2 个 disabled/已归档。
- 新冒出（旧报告未登记）：affection_engine_v4.py（31.7KB 带 5 测试）、cold_start、ocr_node_aware_merger、uia_desktop_bridge、gateway core/catalog.py（被 main.py 内联重写成死重复）、providers/dsh_free.py 未登记进 catalog。

### P3（边缘死代码 / 子项目孤岛）
- loveai_gpt：运行时真接线仅 2 个（python\safe_wechat_listener.py ← app\application.py:196→327 默认关 daemon；python\vision_collector.py ← services\codex_adaptation.py:403,440 MCP 工具后端）；~15 个死文件（daily_review/deep_analysis/dual_ai_evolution/online_learning/race_gateway/self_improve 等实验模块零引用）。
- **daily_retrain_workflow.json 是死流程**：3 条命令（python\crawl_love_content.py、python\clean_and_append.py、c\train.exe）全部不存在——JSON 路径写错层级（指向工程根，实际在 services\loveai_gpt 下），且 "active": false。
- R3 修过路径的 39 个文件，仅 ~10 个真接线，其余路径修好仍是孤岛。

## 三、验收基准线说明

本清单第"历史✅声明复核"节是后续主修复会话接线成果的验收基准线：修复方说接了哪个模块，本清单里那个模块就该从⚠️/❌挪到✅并给出调用方证据文件:行号；对不上就是假接。

---

# Part A：核心工程盘点（services 顶层 + bridges/collectors/evidence/mini_love/wechat_adapters + app + gateway + scripts）

> 以下为 partA 完整报告（434 模块逐行清单 + 历史报告对账 + 复核基准线）。

# LoveAI-v2 核心工程接线孤岛盘点（partA）

> 盘点时间：2026-11-03 ｜ 模式：只读，未改任何工程文件
> 范围：services 顶层 191 + bridges 20 + collectors 36 + evidence_engine 8 + mini_love_model 9 + wechat_adapters 5 + _archived_dead 1 + app 48 + gateway 50 + scripts 66 = **434 个 .py**
> 排除：services/loveai_gpt/（另一子代理）、vendor_lightrag/、.venv/、backups/、skills_archive/、__pycache__/
> 方法：Python 全量 AST 式 import 扫描（543 个生产文件 + 240 个 tests 文件），提取 `from/import/get_module/import_module/同包裸import/相对import` 六类引用，逐模块交叉比对；重点结论再人工 Read 调用点确认。
> 状态图例：✅已活（有真实生产调用方）｜ ⚠️孤岛（有测试或仅非生产引用）｜ ❌死代码/未接线（零引用）

## 〇、总览数字

- 覆盖模块总数：**434**
- ✅已活：**381**
- ⚠️孤岛：**20**
- ❌死代码/未接线：**33**

---

## services/ 顶层（191 个）

| 模块名 | 字节数 | 功能一句话 | 接线状态 | 证据（唯一调用方 文件:行号，或 grep 零结果） |
|---|---|---|---|---|
| __init__.py | 81 | LoveAI v2.0 服务层 - 纯Python，不import PySide6（除Signal定义） | ✅ | 包标记文件（非业务模块，不算孤岛） |
| action_panel.py | 7311 | R3.3-47 行动面板：把识别→策略→任务→话术→风险汇总成一个用户可直接看的输出。 | ✅ | services/analysis_orchestrator.py:682 |
| adversarial_engine.py | 30445 | 模拟对抗引擎（内核）——需求日志 8.1#1 真实实现（2026-10-27）。 | ✅ | services/chat_assist.py:723 |
| affect_definer.py | 16063 | LoveAI v2.0 - 感受反应链（Affect Definer）· 纯规则模块 | ✅ | app/service_facade.py:1472 |
| affection_engine.py | 120133 | LoveAI v3.0 - 好感度引擎（游戏化重构版） | ✅ | app/application.py:714 |
| affection_engine_v4.py | 31742 | LoveAI v4.0 - 好感度引擎（双重保险一体化架构） | ⚠️ | 有测试 5 个但生产零接线 |
| affection_reasoning.py | 28923 | LoveAI v3.3 - R3.3-81 指标函数化改造：分析→delta 推理层。 | ✅ | services/affection_engine.py:424 |
| aita_diagnosis.py | 9135 | R3.3-08 AIta 关系卡点诊断（Aita = am I the asshole / r/relationship… | ✅ | services/direction_compass.py:55 |
| analysis_orchestrator.py | 69939 | LoveAI v3.0 - 统一分析编排器（AnalysisOrchestrator） | ✅ | app/service_facade.py:1756 |
| attribution_registry.py | 5347 | services/attribution_registry.py — 外部来源登记簿（B6）。 | ✅ | services/analysis_orchestrator.py:751 |
| auth_helper.py | 27973 | LoveAI v3.0 - 验证码自动识别与会话保活助手（AuthHelper） | ✅ | app/application.py:1135 |
| auto_strategy_pipeline.py | 24281 | LoveAI v2.0 - 识别后自动出策略+任务+话术完整链路（R3.3-47）。 | ✅ | services/analysis_orchestrator.py:282 |
| backup_service.py | 18731 | 备份服务：自动备份、数据导出、数据导入、备份管理。 | ✅ | app/application.py:1088 |
| baseline_surprise.py | 6855 | LoveAI - 基线意外度（Shannon Surprise / 香农信息量）回复特征 | ✅ | app/background_scheduler.py:385 |
| batch4_enhance.py | 6455 | LoveAI v3.0 - 第四批架构增强（战略层/执行轨迹/情绪动力学/状态变化日志/护栏闸口） | ✅ | app/service_facade.py:2756 |
| batch6_data.py | 2231 | 第六批第四批：关系时间线/隐私模式/多目标隔离/A-B回复学习。纯函数向后兼容。 | ✅ | app/service_facade.py:2718 |
| batch6_growth.py | 3967 | LoveAI v3.0 - 第六批第一批：用户成长系统/复盘/情景模拟/XP+Streak | ✅ | app/service_facade.py:2680 |
| batch6_personalize.py | 2572 | 第六批第三批：性能监控/话术库个性化/非线性攻略风格/个人资料优化。纯函数向后兼容。 | ✅ | app/service_facade.py:2734 |
| batch6_tasks.py | 2989 | 第六批第二批：任务链/每日任务+限时挑战/截图分析/关系危机预警。纯函数向后兼容。 | ✅ | app/service_facade.py:2710 |
| batch7_group1.py | 2126 | 第七批第一批(1-5)：11级闯关/代聊填微信框架/Q版立绘/双数字分身/双咨询模块。纯函数向后兼容。 | ✅ | app/service_facade.py:2889 |
| batch7_group2.py | 1712 | 第七批第二批(6-10)：后果概率/通知设置/敏感词替换/数据备份/快捷键。纯函数向后兼容。 | ✅ | app/service_facade.py:2838 |
| batch7_group3.py | 1651 | 第七批第三批(11-15)：主题字体/性别自动识别/四档窗口/TOP一TOP二/微信自动切换对象。纯函数向后兼容。 | ✅ | app/service_facade.py:2862 |
| batch7_group4.py | 2431 | 第七批第四批(16-21)：代理配置/微信多版本UI适配器/密钥全盘扫描/学科挂载/放权机制/数据统计面板。纯函数向后兼… | ✅ | app/service_facade.py:2795 |
| batch8_harness.py | 2676 | 第八批第一批：API额度/工作流模板/结构化OCR/长截图/任务看板接口。纯函数，向后兼容。 | ✅ | app/service_facade.py:2951 |
| batch8_intent.py | 1570 | 第八批第三批：带意图截图/上下文仪表盘/多模块并行。纯函数，向后兼容。 | ✅ | app/service_facade.py:3006 |
| batch8_workflow.py | 2040 | 第八批第二批：Token统计/会话恢复/分析断点/分析历史/分身管理接口。纯函数，向后兼容。 | ✅ | app/service_facade.py:2990 |
| batch9_admin.py | 1312 | 第八批剩余第三批：模块权限控制/配置备份还原。纯函数，向后兼容。 | ✅ | app/service_facade.py:3058 |
| batch9_report.py | 1593 | 第八批剩余第二批：关系可视化/报告导出/上下文压缩/微信网页框架/登录态管理。纯函数，向后兼容。 | ✅ | app/service_facade.py:3048 |
| batch9_ui.py | 1920 | 第八批剩余第一批：快捷面板/主题/插件/流式接口/多平台导入。纯函数，向后兼容。 | ✅ | app/service_facade.py:3018 |
| boost_glide_planner.py | 46289 | 助推-滑翔长期决策核心（B 组策略）。 | ✅ | services/chat_assist.py:590 |
| browser_ai_hub.py | 35569 | 浏览器 AI 中枢（BrowserAIHub）——LoveAI v3.2.0 需求 R3.2-02（方案1 + 方案2）… | ✅ | app/service_facade.py:775 |
| calibration_runner.py | 37366 | services/calibration_runner.py — 校准闭环演示/批处理包装模块（自有，不改共享源码）。 | ✅ | app/application.py:1072 |
| character_file_renderer.py | 16436 | CHARACTER FILE 角色档案页渲染器 | ❌ | 全工程 grep 零结果，无测试无引用 |
| chat_assist.py | 77341 | LoveAI v2 - 代聊服务模块 | ✅ | app/service_facade.py:3786 |
| chat_importer.py | 40220 | 聊天记录导入器（不依赖微信密钥的数据进门路径） | ✅ | app/widgets/settings_dialog.py:1027 |
| chat_retention.py | 13336 | chat_retention.py — chat_messages 保留策略模块（P1-7）。 | ✅ | app/application.py:265 |
| chat_style_enhancer.py | 10463 | LoveAI v2.0 - 聊天风格增强器（真人聊天质感）· 纯规则模块 | ✅ | app/service_facade.py:1669 |
| chat_summarizer.py | 6465 | LoveAI v2 - 聊天记录自动整理器 | ⚠️ | 仅根目录散落脚本 test_all_new_modules.py:6 引用 |
| chinese_eot.py | 4637 | LoveAI v2.0 — 中文 EoT（End of Turn）二次判断（R3.3-36） | ✅ | services/voice_pipeline.py:46 |
| codex_adaptation.py | 60057 | LoveAI v2.0 - Codex 八大核心功能恋爱场景适配（CodexAdaptation） | ✅ | app/application.py:1143 |
| cold_start.py | 4844 | services/cold_start.py — R7-G6a / 7.4 冷启动 5 关键问题 + 「训练中」标注。 | ⚠️ | 有测试 1 个但生产零接线 |
| combination_playbook.py | 15948 | LoveAI v3.0 - 心理学效应「组合协同方案」（Combination Playbook） | ✅ | services/analysis_orchestrator.py:210 |
| commitment_model.py | 24675 | LoveAI v3.3 — 承诺结构层（Rusbult 投资模型落地 · 零 LLM） | ✅ | services/analysis_orchestrator.py:215 |
| commitment_tracker.py | 19583 | LoveAI v2.0 - 对方履约跟踪模块（CommitmentTracker） | ✅ | services/analysis_orchestrator.py:190 |
| confidence_cap.py | 17607 | services/confidence_cap.py — P-01 证据量→置信上限硬封顶 + P-04 高压降档策略。 | ✅ | app/widgets/analysis_output_card.py:28 |
| config_service.py | 5435 | LoveAI v2.0 - 配置服务 | ✅ | app/application.py:19 |
| consensus_signal.py | 17677 | 共识 vs 顺从（Consensus Signal）：从"她"(direction=received) 的消息里识别 | ✅ | services/task_engine.py:2518 |
| consult_engine.py | 35581 | LoveAI v2.0 - 情感咨询三轮引擎 | ✅ | app/application.py:960 |
| critic_loop.py | 2735 | Critic 打回重做闭环。 | ✅ | services/chat_assist.py:926 |
| cycle_service.py | 18060 | 生理周期服务 | ✅ | app/application.py:875 |
| data_pool.py | 6214 | 数据访问层（Data Access Layer, DAL） | ✅ | services/affection_reasoning.py:33 |
| deception_detector.py | 85515 | LoveAI v2.0 - 反伪装审计系统（DeceptionDetector / 行为一致性审计） | ✅ | services/analysis_orchestrator.py:195 |
| decision_contract.py | 11679 | 决策契约（frozen contract）——算法核心层 与 合成数据 benchmark 共享的数据结构与接口。 | ✅ | services/adversarial_engine.py:44 |
| degrade_counter.py | 2083 | P2-8：静默降级统一计数器。 | ✅ | app/pet_launcher.py:251 |
| desktop_ai_connector.py | 39986 | DesktopAIConnector：本机 AI 桌面软件连接器（零成本 AI 能力中枢 · 路线④）。 | ✅ | services/free_model_router.py:625 |
| diagnostic_report.py | 58085 | LoveAI v2 - 18 部分详尽人物诊断报告组装器（鉴别引擎 C 输出层） | ✅ | app/service_facade.py:1292 |
| difficulty_router.py | 6053 | R3.3-03 难度分级路由（对标 UncommonRoute 的轻量难度分层） | ✅ | services/llm_gateway.py:1185 |
| digital_human.py | 3718 | LoveAI-v2 数字人（P3）可选模块 | ❌ | 全工程 grep 零结果，无测试无引用 |
| digital_twin.py | 102507 | LoveAI v2.0 - 数字分身（Digital Twin） | ✅ | app/application.py:996 |
| direction_compass.py | 35574 | 方向罗盘（结局对齐，防"步步对、结局错"）。 | ✅ | app/application.py:362 |
| distortion_diagnosis.py | 2956 | 信息传递失真三层诊断。 | ✅ | app/service_facade.py:1533 |
| dogmaster_orchestrator.py | 19683 | 狗头军师四机制前置编排器（窄垂直切片，20261030）。 | ✅ | services/chat_assist.py:473 |
| dual_track.py | 11558 | LoveAI v3.3 - R3.3-78 双轨情感指标：路线分流纯函数模块。 | ✅ | app/service_facade.py:3423 |
| edge_tts_service.py | 2461 | edge-tts 语音合成服务封装。 | ✅ | services/tts_emotion.py:226 |
| eight_disciplines.py | 4468 | 八荣八耻工作准则（可调用检查）。 | ✅ | app/service_facade.py:2107 |
| emotion_analyzer.py | 33106 | LoveAI v2.0 - 情感分析服务 | ✅ | app/application.py:695 |
| error_translator.py | 9440 | 错误信息转译器（ErrorTranslator）。 | ✅ | services/chat_assist.py:1274 |
| event_bus.py | 5620 | LoveAI v3.0 - 同步事件总线（Synchronous Event Bus） | ✅ | app/service_facade.py:859 |
| evidence_level.py | 4604 | 证据等级与溯源台账。 | ✅ | app/service_facade.py:2070 |
| fault_router.py | 13735 | R3.3-30 三层故障分级路由（FaultRouter） | ✅ | services/llm_gateway.py:389 |
| feedback_service.py | 14007 | LoveAI v3.0 - 判断/推荐反馈服务（点“对 / 错 / 存疑”数据飞轮，P0） | ✅ | services/strategy_advisor.py:942 |
| fight_record_service.py | 10715 | LoveAI v2.1 - 吵架记录与防翻旧账服务（P2 缺口补建） | ✅ | app/service_facade.py:2060 |
| financial_analyzer.py | 30857 | LoveAI v2.0 - 财务分析引擎 | ✅ | app/application.py:952 |
| first_principles.py | 3360 | 第一性原理总闸（动手前三问）。 | ✅ | app/service_facade.py:1546 |
| five_ring_gate.py | 3335 | 五环检查（交付前必过）。 | ✅ | services/chat_assist.py:1182 |
| fourier_outline.py | 8908 | 傅里叶可视化模块 | ⚠️ | 仅根目录散落脚本 test_fourier.py:3 引用 |
| free_channel_catalog.py | 39047 | LoveAI v2 - R3.3-43 免费 AI 通道全景清单（结构化导出） | ⚠️ | 仅根目录散落脚本 _audit_free_channels.py:4 引用；service_facade:63 字符串登记 |
| free_key_channels.py | 34461 | 免费路由「需 Key 渠道」描述符（纯数据模块） | ✅ | services/free_model_router.py:105 |
| free_model_router.py | 107462 | 免费模型路由层（FreeModelRouter） | ✅ | services/llm_gateway.py:555 |
| free_router_kernel.py | 36892 | 免费模型路由内核（free_router_kernel） | ✅ | services/free_model_router.py:83 |
| game_system.py | 15990 | LoveAI v2 - 游戏系统模块（地球online恋爱小游戏） | ✅ | app/service_facade.py:1065 |
| hf_ssh_channel.py | 8861 | .. deprecated:: 2026-11-03 (G7d) | ❌ | 模块自标 deprecated 2026-11-03(G7d)；docstring 写明 HF SSH exit 255 不可用，disabled 占位 |
| identity_state.py | 8170 | LoveAI v2.0 - 身份连续性 / 身份感模块（IdentityState） | ✅ | app/service_facade.py:1640 |
| indicator_bus.py | 6461 | 指标总线（#43）——把所有情感/关系指标统一成函数式调用。 | ✅ | services/chat_assist.py:508 |
| interaction_rhythm.py | 5061 | interaction_rhythm.py — 波1 交互节奏三机制（#35/#38/#41）· C2 改造版 | ✅ | services/analysis_orchestrator.py:693 |
| jev_judge.py | 20723 | LoveAI v2.0 - Jev 轻量判断层（JevJudge） | ✅ | app/application.py:1128 |
| knowledge_graph.py | 4769 | 知识图谱记忆 —— 知识点之间的关系网。 | ✅ | services/wiring_hooks.py:199 |
| level_clearing.py | 4113 | 24.1.1 11级闯关系统：在好感度段位映射（batch7_group1.stage_to_11）之上， | ✅ | services/game_system.py:324 |
| llm_gateway.py | 86700 | LoveAI v2.0 - 大模型 L1/L2/L3 三级路由网关 | ✅ | app/application.py:687 |
| llm_providers.py | 8274 | LoveAI-v2 对话 LLM Provider 抽象 | ⚠️ | 仅 scripts/pet_voice_bridge.py:75 引用（桌宠语音桥脚本），主程序零引用 |
| local_ai_scanner.py | 33057 | LocalAIScanner：只读地探测本机已安装的 AI 客户端 / 本地引擎 / 聚合器。 | ✅ | app/application.py:1170 |
| local_model_manager.py | 12101 | LoveAI - 本地模型管理器（local_model_manager） | ✅ | app/application.py:574 |
| local_statistical_fallback.py | 9771 | LoveAI v3.1 加固补丁 P-10：无 LLM 纯本地韧性末级兜底。 | ✅ | services/llm_gateway.py:761 |
| loss_aversion.py | 7680 | LoveAI v3.0 - 损失厌恶 / 沉没成本分析（LossAversion）· 相对代价比例版 | ✅ | app/service_facade.py:2451 |
| manipulation_coach.py | 21521 | LoveAI v3.0 - 操控识别后的反制 + 引导变好教练（ManipulationCoach） | ✅ | services/analysis_orchestrator.py:549 |
| medal_service.py | 39812 | LoveAI v2.0 - 勋章服务 | ✅ | app/application.py:971 |
| memory_distiller.py | 4557 | 记忆蒸馏触发器 —— 把反复出现的操作模式「提议」固化为技能。 | ✅ | services/wiring_hooks.py:145 |
| memory_gate.py | 14702 | LoveAI v2.0 - R3.3-34 记忆闸门（校准数据去噪） | ✅ | services/memory_service.py:1422 |
| memory_recall.py | 6865 | 预步骤自动召回器 —— 记忆系统「读出侧」补丁。 | ✅ | app/service_facade.py:1691 |
| memory_service.py | 78865 | LoveAI v2.0 - 长期记忆服务 | ✅ | app/application.py:1060 |
| milestone_task_templates.py | 15259 | R3.3-80 B 类：关系里程碑事件链（纯服务层，不 import PySide6）。 | ✅ | services/bridges/milestone_task_bridge.py:20 |
| model_race.py | 11119 | P1 需求 C38：多模型竞速（天下武功唯快不破）。 | ✅ | services/llm_gateway.py:585 |
| model_version_manager.py | 15044 | LoveAI v3.0 - LoRA 模型版本管理器（ModelVersionManager） | ✅ | app/application.py:1109 |
| mood_service.py | 18882 | 心情状态服务 | ✅ | app/application.py:883 |
| next_step_predictor.py | 19994 | next_step_predictor.py —— "预测下一步行为"薄门面（P0-2，2026-10-28）。 | ✅ | app/service_facade.py:2017 |
| no_reply_detector.py | 42780 | LoveAI v2.0 - 已读不回 / 不回复场景处理体系（NoReplyDetector） | ✅ | services/analysis_orchestrator.py:185 |
| nontext_analysis.py | 6565 | LoveAI v2.0 - 非文本标注读取接口 (nontext_analysis) | ⚠️ | 有测试 1 个但生产零接线 |
| nontext_processing.py | 29201 | LoveAI v2.0 - 非文本消息高深度处理流水线 (nontext_processing) | ⚠️ | 有测试 1 个但生产零接线 |
| ocr_auto_router.py | 6508 | OCR 跨页融合自动路由：能跑 VLM 就走 SR-SWA，不能就退回规则后处理。 | ✅ | services/collectors/thirdparty/t4_screenshots.py:66 |
| ocr_cross_page.py | 8697 | LoveAI v2.0 - OCR 跨页上下文融合模块（轻量版 SR-SWA） | ✅ | services/ocr_auto_router.py:119 |
| ocr_cross_page_sr_swa.py | 5237 | 用 SR-SWA 注意力层做跨页 OCR 融合（算法演示 / 离线模拟）。 | ✅ | services/ocr_auto_router.py:135 |
| ocr_node_aware_merger.py | 5731 | 节点感知跨页融合：不按页数切，按"事情节点"切。 | ⚠️ | 有测试 1 个但生产零接线 |
| ocr_service.py | 18027 | LoveAI v2.0 - OCR服务 | ✅ | app/application.py:1036 |
| output_normalizer.py | 10018 | LoveAI v2.0 - 模型效果对齐层 + 质量底线校验（R3.3-49 / E22-E23）。 | ✅ | services/consult_engine.py:578 |
| pattern_library.py | 5884 | 模式库（Pattern Library）——蛋卷真实事件归纳的案例库。 | ✅ | services/dogmaster_orchestrator.py:320 |
| person_state_snapshot.py | 11557 | LoveAI v3.0 - 人物状态快照（Person State Snapshot · 中心数据池 + 阀门机制） | ✅ | app/service_facade.py:2516 |
| persona_analyzer.py | 266090 | 人物心理画像分析器 | ✅ | app/application.py:944 |
| persona_simulator.py | 17282 | 人物说话方式模拟器（P0-1，数字分身基础模块） | ⚠️ | 仅根目录散落脚本 test_persona_simulator_real.py:26 引用（非 tests/ 正式测试） |
| personality_strategy.py | 37912 | LoveAI v2.0 - 人格倾向识别与策略适配（14 种） | ✅ | services/action_panel.py:116 |
| pet_animator.py | 8759 | LoveAI v2.0 - 桌宠 2D 序列帧动画控制器（R3.3-51） | ✅ | app/widgets/immersive_mode.py:292 |
| plugin_service.py | 30929 | LoveAI v2.0 - 插件服务 | ✅ | app/application.py:1052 |
| portrait_generator.py | 11124 | LoveAI v2.0 - AI 立绘生成器（R3.3-50） | ⚠️ | 有测试 1 个但生产零接线 |
| portrait_service.py | 19036 | LoveAI v2.0 - 画像服务 | ✅ | app/application.py:979 |
| proactive_outreach.py | 6916 | LoveAI - 主动发起建议线（Proactive Outreach） | ✅ | app/background_scheduler.py:388 |
| problem_solver.py | 6393 | 问题解决补足闭环（通道库）。 | ✅ | services/chat_assist.py:1290 |
| progressive_probe.py | 12983 | R3.3-06 PsyDI 渐进式人格探测（live 实现，替代已移除的死服务 psydi_probe.py）。 | ✅ | services/persona_analyzer.py:345 |
| proxy_service.py | 7734 | LoveAI v2.0 - 代理服务 | ✅ | app/application.py:867 |
| psych_catalog.py | 12076 | LoveAI v2.0 - 心理学全维度参考体系筛选清单（结构化导出）。 | ✅ | services/analysis_orchestrator.py:717 |
| psychology_laws.py | 131010 | LoveAI v2.0 - 恋爱/人际关系心理学定律注册表（策略化数据层） | ✅ | services/analysis_orchestrator.py:200 |
| qa_gates.py | 8358 | 护栏质检四闸口。 | ✅ | services/chat_assist.py:1027 |
| r7_safety_privacy.py | 32319 | R7 组 G6b：需求安全 / 隐私 / 数据接通 11 条落地服务层。 | ✅ | app/service_facade.py:566 |
| rag_service.py | 64039 | LoveAI v2.0 - RAG 检索服务 | ✅ | app/application.py:891 |
| realtime_digital_human.py | 5974 | LoveAI v2.0 - 实时数字人服务（R3.3-56 模式B） | ⚠️ | 有测试 1 个但生产零接线 |
| realtime_feedback.py | 11389 | LoveAI v2.0 - P1 需求 C41：实时语气反馈引擎 | ✅ | services/analysis_orchestrator.py:769 |
| refusal_downgrade.py | 11910 | LoveAI v3.1 加固补丁 · P-07 拒绝信号自动降级（红线） | ✅ | services/digital_twin.py:896 |
| relation_metrics.py | 44879 | LoveAI v3.3 — 关系指标确定性计算层（外部算法借鉴落地 · 零 LLM） | ✅ | services/adversarial_engine.py:47 |
| relationship_complexity.py | 25488 | R3.3-80 关系复杂度画像引擎（A/C/D/E/F 五类检测）。 | ✅ | services/bridges/complexity_publisher.py:13 |
| relationship_graph.py | 36814 | 关系网络图（光遇风格网状图）数据模型+自动提取。纯服务层，不 import PySide6。 | ✅ | app/application.py:364 |
| review_loop.py | 16956 | 复盘回流引擎（预测 vs 实际）。 | ✅ | app/service_facade.py:2228 |
| route_backfill.py | 6307 | 路由结果回填学习（RouteBackfill）。 | ✅ | services/chat_assist.py:1203 |
| runtime_paths.py | 18686 | LoveAI v3.0 - 随包运行时路径解析（runtime_paths） | ✅ | app/application.py:46 |
| safety_filter.py | 24108 | LoveAI v2.1 - 安全词库多层绕过模块（2026-10-28 升级） | ✅ | app/application.py:703 |
| scam_patterns.py | 17196 | LoveAI v2.0 - R3.3-33 六种杀猪盘模式枚举 + 时序链检测 | ✅ | services/analysis_orchestrator.py:424 |
| script_library.py | 51940 | LoveAI v2.0 - 大话术库（R3.3-48 / D19-21）。 | ✅ | app/application.py:365 |
| six_dim_strategy.py | 22881 | LoveAI v3.0 - 六维战略评分（Six-Dimension Strategy Scorer） | ✅ | app/service_facade.py:5246 |
| six_layer_persona.py | 13922 | LoveAI v2.0 - 六层人格画像结构（R3.3-45）。 | ✅ | app/application.py:363 |
| smart_turn.py | 10348 | LoveAI v2.0 — Smart Turn 全双工状态机（R3.3-35） | ✅ | services/voice_pipeline.py:45 |
| speech_service.py | 26263 | LoveAI v2.0 - 语音识别服务 | ✅ | app/application.py:1028 |
| sr_swa_attention.py | 13465 | SR-SWA (Sparse Reference Sliding Window Attention) 视觉注意力层。 | ✅ | services/ocr_cross_page_sr_swa.py:20 |
| startup_probe.py | 13995 | R3.3-31 启动时全量探活（probe_all_services） | ✅ | app/application.py:1251 |
| stats_service.py | 33352 | LoveAI v2.0 - 数据统计服务 | ✅ | app/application.py:1044 |
| strategy_advisor.py | 85247 | LoveAI v2.0 - 策略适配矩阵（因人施策 · 因时制宜） | ✅ | app/application.py:924 |
| strategy_history.py | 4618 | LoveAI v2 - 用户选择历史记录 | ✅ | app/widgets/chat_overlay.py:424 |
| strategy_recommender.py | 23910 | LoveAI v2 - 策略推荐器（整合版） | ✅ | services/chat_assist.py:503 |
| strategy_utility.py | 5325 | LoveAI v3.0 - Utility AI 策略评分（替代部分硬编码） | ✅ | services/analysis_orchestrator.py:448 |
| stress_attribution.py | 25882 | 压力源归因引擎（Stress Attribution）：把对方压力下的行为（服软/狠话/冷战） | ✅ | services/persona_analyzer.py:503 |
| stt_service.py | 7301 | LoveAI-v2 本地语音识别（STT）服务 | ✅ | services/nontext_processing.py:162 |
| style_learner.py | 22067 | LoveAI v3.0 - 用户说话风格学习服务（StyleLearner） | ✅ | app/application.py:1096 |
| superstition_playalong.py | 11354 | LoveAI v2.0 - 迷信借力打力模块（R3.3-46）。 | ✅ | services/analysis_orchestrator.py:705 |
| suspicion_chain.py | 43352 | 怀疑链（Suspicion Chain）：人设基线 × 事件校验 → 怀疑度累积 → 分级应对 → 人设联动。 | ✅ | services/persona_analyzer.py:483 |
| task_engine.py | 145204 | LoveAI v2.0 - 任务引擎（引导闭环版） | ✅ | app/application.py:933 |
| task_state_machine.py | 5507 | 运行时任务状态机（TaskStateMachine）。 | ✅ | services/wiring_hooks.py:62 |
| training_data_collector.py | 13935 | LoveAI v3.0 - 本地训练数据自动收集器（TrainingDataCollector） | ✅ | app/application.py:1107 |
| training_engine.py | 39208 | 训练AI：从聊天学习/A/B回复学习/情景模拟/成长系统。 | ✅ | app/application.py:1108 |
| tts_emotion.py | 10595 | LoveAI-v2 P1-C37: TTS 语音生成（不同战术配不同语气） | ✅ | services/analysis_orchestrator.py:782 |
| tts_providers.py | 4974 | LoveAI-v2 语音合成（TTS）Provider 抽象 | ⚠️ | 仅 scripts/pet_voice_bridge.py:76 引用，主程序零引用 |
| tutorial_engine.py | 28137 | LoveAI v2.0 - 攻略引擎（TOP二私教咨询） | ✅ | app/application.py:914 |
| twin_sim_pipeline.py | 36500 | twin_sim_pipeline.py — 拟真增强 E9-E13：事件驱动连续模拟流水线。 | ✅ | services/adversarial_engine.py:43 |
| uia_desktop_bridge.py | 11123 | uia_desktop_bridge.py — 通用 Windows UIA 无障碍树桥接层 | ⚠️ | 有测试 1 个但生产零接线 |
| user_ability.py | 28071 | LoveAI v3.0 - 用户能力评估系统（个性化任务难度） | ✅ | services/task_engine.py:31 |
| voice_emotion.py | 19367 | LoveAI v2.0 - 语音情绪融合诊断服务（P1 / C35） | ⚠️ | 唯一生产引用方 services/nontext_processing.py:288 自身也是孤岛（见下），链路整体未接入 |
| voice_pipeline.py | 44559 | LoveAI v2.0 — 全双工实时语音管线骨架（R3.3-14） | ✅ | services/speech_service.py:464 |
| web_search_service.py | 20560 | WebSearchAutoFill —— 零成本 AI 能力中枢「联网搜索与知识不足自动补全」 | ✅ | services/free_model_router.py:637 |
| wechat_access_manager.py | 6754 | 统一接入管理器：5种微信接入方式的注册/优先级/去重/合并。 | ✅ | app/application.py:779 |
| wechat_advanced_reader.py | 879 | F类：高级/有风险（默认禁用，用户确认后才启用）。 | ✅ | app/application.py:785 |
| wechat_auto_importer.py | 14862 | 微信一键自动导入器（在原骨架上完善） | ✅ | app/application.py:778 |
| wechat_cache_reader.py | 5582 | C类：缓存读取（图片dat异或/视频/语音faster-whisper/文件/头像表情/小程序/公众号）。 | ✅ | app/application.py:781 |
| wechat_config_parser.py | 5010 | 微信PC端配置/日志分析（只读）。 | ✅ | app/application.py:783 |
| wechat_db_decryptor.py | 19315 | 微信数据库解密器（纯 Python 实现，不依赖外部 sqlcipher 命令行） | ✅ | services/collectors/oracle.py:62 |
| wechat_db_reader.py | 33934 | 多版本微信数据库读取器（4.x SQLCipher4 / 3.x wxSQLite3） | ✅ | app/application.py:791 |
| wechat_importer.py | 45539 | 微信聊天记录导入器（增强版） | ✅ | app/application.py:769 |
| wechat_key_controller.py | 79018 | 微信密钥「一键获取」控制器 —— 路线 C：Python ctypes 直调控制器 DLL。 | ✅ | app/application.py:857 |
| wechat_key_extractor.py | 32841 | 微信密钥多方法提取器（低风险优先，自动尝试） | ✅ | app/application.py:792 |
| wechat_login_window_monitor.py | 6975 | 微信登录窗口监视器（只读，不注入）。 | ❌ | 全工程 grep 零结果，无测试无引用 |
| wechat_mobile_reader.py | 15521 | E类：手机端读取（ADB 退路）。 | ✅ | app/application.py:784 |
| wechat_oneclick.py | 106629 | 微信聊天记录「一键导入」后端总控 | ✅ | app/application.py:840 |
| wechat_realtime_monitor.py | 8659 | 微信实时消息监听器 | ✅ | app/application.py:828 |
| wechat_service.py | 69928 | LoveAI v2.0 - 微信监听 + 自动输入服务 | ✅ | app/application.py:730 |
| wechat_system_reader.py | 2662 | D类：系统级读取（剪贴板/通知/输入法/DNS/网络/文件传输助手/收藏）。 | ✅ | app/application.py:782 |
| wechat_vision_monitor.py | 11528 | 视觉监控+省token5层策略（本地OCR/L1预处理/增量/批量/本地规则优先）。 | ✅ | app/application.py:780 |
| wiring_hooks.py | 8850 | Group C 聚合挂载钩子（wiring hooks）。 | ✅ | services/strategy_history.py:92 |

---

## services/bridges/（20 个）

| 模块名 | 字节数 | 功能一句话 | 接线状态 | 证据（唯一调用方 文件:行号，或 grep 零结果） |
|---|---|---|---|---|
| __init__.py | 6998 | R3.3-77 模块间算法桥接层（网状多维交互联动）。 | ✅ | 包标记文件（非业务模块，不算孤岛） |
| affection_pet_bridge.py | 3780 | 桥：好感度引擎 ↔ 桌宠表现（双向）。 | ✅ | services/bridges/__init__.py:25 |
| arbiter.py | 3809 | R3.3-77 冲突指令仲裁器（一致性约束 / 主线不损）。 | ✅ | services/bridges/__init__.py:19 |
| base.py | 4292 | R3.3-77 桥基类（Bridge）。 | ✅ | services/bridges/__init__.py:20 |
| bus.py | 3232 | R3.3-77 共享本地消息总线（BridgeBus）。 | ✅ | services/bridges/__init__.py:17 |
| complexity_publisher.py | 1855 | R3.3-80 复杂度画像发布器（桥接层上游小工具）。 | ✅ | services/bridges/__init__.py:35 |
| events.py | 6723 | R3.3-77 桥接层事件类型 + 载荷 Schema 注册表。 | ✅ | app/service_facade.py:4988 |
| family_system_bridge.py | 7435 | R3.3-80 A 类桥：家庭系统复杂度画像 ↔ 任务线（单向真写入）。 | ✅ | services/bridges/__init__.py:32 |
| gateway_route_bridge.py | 4421 | R3.3-77 桥：LLM 网关 ↔ 桥网（网关路由结果可观测 / 桌宠状态）。 | ✅ | services/bridges/__init__.py:37 |
| loyalty_pet_bridge.py | 4928 | R3.3-78 桥：忠诚度（反制线）↔ 桌宠表现。 | ✅ | services/bridges/__init__.py:30 |
| memory_task_bridge.py | 2804 | 桥：记忆服务 ↔ 任务线（双向）。 | ✅ | services/bridges/__init__.py:26 |
| metrics.py | 3527 | R3.3-77 桥接层指标收集器（每桥可观测）。 | ✅ | services/bridges/__init__.py:18 |
| milestone_task_bridge.py | 4452 | R3.3-80 B/D 类桥：里程碑任务链 ↔ 任务系统（真写入）。 | ✅ | services/bridges/__init__.py:33 |
| pet_sink.py | 1514 | R3.3-77 桌宠表现出口（PetSink）。 | ✅ | app/application.py:361 |
| portrait_script_bridge.py | 4010 | 桥：人物侧写（六层画像）↔ 话术库（双向）。 | ✅ | services/bridges/__init__.py:27 |
| psy_risk_bridge.py | 4481 | R3.3-77 桥：U_psy（心理/欺骗检出）↔ 桥网（杀猪盘风险 → 桌宠警示/提示）。 | ✅ | services/bridges/__init__.py:38 |
| relationship_task_bridge.py | 16735 | 桥：活关系星图/NPC ↔ 任务线（双向）。 | ✅ | services/bridges/__init__.py:28 |
| task_affection_bridge.py | 4069 | 桥：任务线 ↔ 好感度引擎（双向）。 | ✅ | services/bridges/__init__.py:23 |
| task_compass_bridge.py | 4608 | 桥：任务线 ↔ 方向罗盘（双向）。 | ✅ | services/bridges/__init__.py:24 |
| trauma_portrait_bridge.py | 5132 | R3.3-80 F 类桥：创伤驱动画像 ↔ 侧写/话术通道 + 任务线（真写入）。 | ✅ | services/bridges/__init__.py:34 |

---

## services/collectors/（36 个）

| 模块名 | 字节数 | 功能一句话 | 接线状态 | 证据（唯一调用方 文件:行号，或 grep 零结果） |
|---|---|---|---|---|
| __init__.py | 1254 | LoveAI 微信多通道采集体系。 | ✅ | 包标记文件（非业务模块，不算孤岛） |
| __init__.py | 58 | 安卓采集通道 A1-A7。 | ✅ | 包标记文件（非业务模块，不算孤岛） |
| a1_adb_uia.py | 6801 | A1 adb shell uiautomator dump → pull XML → 按 bounds 几何解析消息方向… | ❌ | 全工程 grep 零结果，无测试无引用 |
| a2_adb_ocr.py | 2948 | A2 adb exec-out screencap 截图 → 本地 OCR → 标准消息。 | ❌ | 全工程 grep 零结果，无测试无引用 |
| a3_accessibility_export.py | 6932 | A3 现成无障碍 App 导出物格式适配解析（不重写 App、不自己跑无障碍服务）。 | ❌ | 全工程 grep 零结果，无测试无引用 |
| a4_root_db.py | 5426 | A4 root 直读安卓微信 EnMicroMsg.db（老版 key 派生 + SQLCipher 1.x 解密）。 | ✅ | services/collectors/android/a7_vendor_backup.py:21 |
| a5_emulator.py | 2950 | A5 模拟器 + 官方迁移 + root 读库（高风险，默认禁用）。 | ❌ | 全工程 grep 零结果，无测试无引用 |
| a6_scrcpy.py | 3399 | A6 scrcpy 投屏 + 复用 PC 视觉采集解析投屏窗口。 | ❌ | 全工程 grep 零结果，无测试无引用 |
| a7_vendor_backup.py | 3714 | A7 厂商备份/换机提取：解包并复用 A4 解密 EnMicroMsg.db。 | ❌ | 全工程 grep 零结果，无测试无引用 |
| base.py | 6218 | 采集体系统一抽象：标准消息、风险等级、可用性结果、SourceAdapter 接口。 | ✅ | services/collectors/__init__.py:14 |
| env.py | 8963 | 采集体系共享环境探测（全部为真实探测，结果进程内缓存）。 | ❌ | 全工程 grep 零结果，无测试无引用 |
| ios_reserve.py | 939 | iOS：本期仅预留 iTunes 备份解析接口，不实现。 | ❌ | 全工程 grep 零结果，无测试无引用 |
| oracle.py | 8248 | 共享密钥验密 oracle 与内存/转储镜像候选扫描（P2/P3/P4/P5/P9 复用）。 | ❌ | 全工程 grep 零结果，无测试无引用 |
| __init__.py | 94 | 官方机制搬运编排通道 O1-O2（不直接出明文）。 | ✅ | 包标记文件（非业务模块，不算孤岛） |
| o1_official_migration.py | 2757 | O1 官方聊天记录迁移/备份编排（不直接出明文）。 | ❌ | 全工程 grep 零结果，无测试无引用 |
| o2_multi_device.py | 2525 | O2 多端同登编排（不直接出明文）。 | ❌ | 全工程 grep 零结果，无测试无引用 |
| __init__.py | 64 | PC Windows 采集通道 P1-P11。 | ✅ | 包标记文件（非业务模块，不算孤岛） |
| p10_downgrade.py | 2723 | P10 降级 PC 微信到可解密旧版 + 官方迁移灌入 + 旧工具解密（高级/脆弱，默认禁用）。 | ❌ | 全工程 grep 零结果，无测试无引用 |
| p11_webwechat.py | 4565 | P11 网页版微信（web.wechat / wx.qq.com）浏览器读取。 | ❌ | 全工程 grep 零结果，无测试无引用 |
| p1_sqlcipher.py | 3648 | P1 已知 key 时离线解密本地微信库（SQLCipher4 / wxSQLite3）。 | ✅ | services/collectors/pc/p10_downgrade.py:53 |
| p2_memory_key.py | 5350 | P2 旧版微信(<4.1.10)进程内存只读提取 key（PyWxDump 式 ReadProcessMemory）。 | ❌ | 全工程 grep 零结果，无测试无引用 |
| p3_minidump_oracle.py | 4261 | P3 全进程 MiniDump + oracle 直接扫描解 message_0.db。 | ❌ | 全工程 grep 零结果，无测试无引用 |
| p4_hiberfil.py | 9286 | P4 休眠全内存镜像取证（hiberfil.sys -> raw 内存镜像 -> oracle 扫 key -> 委托 … | ✅ | services/collectors/pc/p5_bsod_dump.py:19 |
| p5_bsod_dump.py | 2733 | P5 蓝屏完整内存转储取证（MEMORY.DMP -> oracle 扫 key -> 委托 P1 解密）。 | ❌ | 全工程 grep 零结果，无测试无引用 |
| p6_passive_vision.py | 8027 | P6 被动只读视觉采集：用户自己点、自己翻，工具绝不模拟任何点击/滚动。 | ❌ | 全工程 grep 零结果，无测试无引用 |
| p7_auto_vision.py | 10584 | P7 自动视觉遍历：定位窗口 → 点会话/滚动 → 截图 → OpenCV 拼接 → 视觉结构化 → 去重。 | ❌ | 全工程 grep 零结果，无测试无引用 |
| p8_uia.py | 7921 | P8 PC UIA 控件树读取（uiautomation）。 | ❌ | 全工程 grep 零结果，无测试无引用 |
| p9_frida_hook.py | 3841 | P9 Frida / inline hook 取 key 或明文查询（高风险，默认禁用）。 | ❌ | 全工程 grep 零结果，无测试无引用 |
| registry.py | 9770 | CollectorRegistry：枚举全部采集通道、真实可用性检测、推荐排序、统一运行入库。 | ✅ | services/collectors/__init__.py:18 |
| store.py | 5688 | 标准消息入库：对齐现有 chat_messages 表（不改其结构）。 | ✅ | services/collectors/__init__.py:19 |
| __init__.py | 85 | 第三方 / 商业 / 手动产物导入通道 T1-T4。 | ✅ | 包标记文件（非业务模块，不算孤岛） |
| t1_commercial.py | 7905 | T1 商业软件导出导入（楼月等"微信聊天记录导出恢复助手"：HTM / TXT / DOCX）。 | ❌ | 全工程 grep 零结果，无测试无引用 |
| t2_opensource.py | 10201 | T2 开源工具导出导入（chatlog / weflow-cli / PyWxDump / 留痕：JSON / CSV … | ❌ | 全工程 grep 零结果，无测试无引用 |
| t3_manual.py | 5351 | T3 手动粘贴 / 微信导出文本 / JSON / CSV（包装现有 ChatImporter 的解析能力）。 | ⚠️ | 有测试 1 个但生产零接线 |
| t4_screenshots.py | 4210 | T4 任意来源"聊天截图文件夹"批量 OCR → 标准消息（本地 OCR，默认不上传）。 | ⚠️ | 有测试 1 个但生产零接线 |
| vision.py | 4599 | 共享视觉/OCR 解析（本地优先）：把聊天截图 OCR 结果转成标准 Message。 | ✅ | services/wechat_vision_monitor.py:198 |

---

## services/evidence_engine/（8 个）

| 模块名 | 字节数 | 功能一句话 | 接线状态 | 证据（唯一调用方 文件:行号，或 grep 零结果） |
|---|---|---|---|---|
| __init__.py | 927 | 证据锚定的层次序列侧写引擎（六层）。 | ✅ | 包标记文件（非业务模块，不算孤岛） |
| confidence.py | 3481 | 第6层 概率置信层（confidence）。 | ✅ | services/evidence_engine/engine.py:14 |
| dyadic_pattern.py | 5200 | 第5层 二元互动层（dyadic_pattern）。 | ✅ | services/evidence_engine/engine.py:13 |
| emotion_channel.py | 1671 | 第3层 情绪通道层（emotion_channel）。 | ✅ | services/evidence_engine/engine.py:10 |
| engine.py | 6059 | 六层统一入口：EvidenceProfileEngine。 | ✅ | services/evidence_engine/__init__.py:16 |
| evidence_anchor.py | 7625 | 第4层 证据锚定层（evidence_anchor，核心）。 | ✅ | services/evidence_engine/engine.py:12 |
| raw_stream.py | 3679 | 第1层 原始流层（raw_stream）。 | ✅ | services/evidence_engine/engine.py:9 |
| sequence_features.py | 5187 | 第2层 序列特征层（sequence_features）。 | ✅ | services/evidence_engine/engine.py:11 |

---

## services/mini_love_model/（9 个）

| 模块名 | 字节数 | 功能一句话 | 接线状态 | 证据（唯一调用方 文件:行号，或 grep 零结果） |
|---|---|---|---|---|
| __init__.py | 4074 | mini_love_model —— LoveAI 自研轻量恋爱对话小模型。 | ✅ | 包标记文件（非业务模块，不算孤岛） |
| emotion_clf.py | 7442 | 模块1：情感分类器 —— 手写 Multinomial Naive Bayes。 | ✅ | services/mini_love_model/__init__.py:47 |
| io_utils.py | 1412 | 模型参数落盘 / 加载。纯 JSON，不引入 pickle（安全、可读、跨版本）。 | ✅ | services/mini_love_model/learner.py:19 |
| learner.py | 6467 | 轻量学习闭环：tabular Q-learning。 | ✅ | services/mini_love_model/__init__.py:72 |
| lexicon.py | 4251 | 共享种子词典。 | ✅ | services/mini_love_model/reply_predictor.py:15 |
| persona_clf.py | 9407 | 模块2：人格/依恋画像分析器。 | ✅ | services/mini_love_model/__init__.py:54 |
| reply_predictor.py | 6185 | 模块3：回复预测器。 | ✅ | services/mini_love_model/__init__.py:60 |
| task_recommender.py | 6467 | 模块4：动作推荐器。 | ✅ | services/mini_love_model/__init__.py:66 |
| types.py | 6650 | mini_love_model 公共数据契约。 | ✅ | services/mini_love_model/__init__.py:19 |

---

## services/wechat_adapters/（5 个）

| 模块名 | 字节数 | 功能一句话 | 接线状态 | 证据（唯一调用方 文件:行号，或 grep 零结果） |
|---|---|---|---|---|
| __init__.py | 0 |  | ✅ | 包标记文件（非业务模块，不算孤岛） |
| adapter_3x.py | 3773 | 微信3.x适配器 - 使用pywechat127 UIAutomation | ✅ | services/wechat_adapters/factory.py:18 |
| adapter_41.py | 13620 | 微信4.1+适配器 - 截图+OCR+坐标操作 | ✅ | services/wechat_adapters/factory.py:19 |
| base.py | 2770 | 微信多版本UI适配器基类 | ✅ | services/wechat_adapters/adapter_3x.py:10 |
| factory.py | 3550 | 微信适配器工厂 - 根据微信版本自动选择对应适配器 | ✅ | services/wechat_service.py:240 |

---

## services/_archived_dead_20261101/（1 个）

| 模块名 | 字节数 | 功能一句话 | 接线状态 | 证据（唯一调用方 文件:行号，或 grep 零结果） |
|---|---|---|---|---|
| _verify_wiring_20261030.py | 2828 | #38/#43 接线冒烟脚本（2026-10-30）。 | ❌ | 已归档到 _archived_dead_20261101，一次性冒烟脚本 |

---

## app/（48 个）

| 模块名 | 字节数 | 功能一句话 | 接线状态 | 证据（唯一调用方 文件:行号，或 grep 零结果） |
|---|---|---|---|---|
| __init__.py | 28 | LoveAI v2.0 应用层 | ✅ | 包标记文件（非业务模块，不算孤岛） |
| application.py | 73185 | LoveAI v3.0 - 应用主控（原生QWidget桌面端） | ✅ | app/shortcuts.py:134 |
| background_scheduler.py | 28346 | LoveAI v2.0 - 后台定时调度器 | ✅ | app/application.py:115 |
| dynamic_background.py | 6384 | LoveAI v3.0 动态粒子背景（UI层，可 import PySide6）。 | ✅ | app/widgets/main_window.py:44 |
| pet_config.py | 8522 | LoveAI v2.0 - 桌宠共享配置（R3.3-76 验收点3：单点配置全局生效、双端一致） | ✅ | app/application.py:143 |
| pet_launcher.py | 19953 | LoveAI v2.0 - Electron 桌宠进程拉起器（R3.3-76 整体联动生命周期托管） | ✅ | app/application.py:150 |
| pet_ws_server.py | 18672 | LoveAI v2.0 - 桌宠联动 WebSocket 服务端 | ✅ | app/application.py:134 |
| __init__.py | 688 | qt3d_pet - LoveAI-v2 的 Qt3D 3D 骨骼桌宠模块 | ✅ | 包标记文件（非业务模块，不算孤岛） |
| animations.py | 18351 | animations.py - 7种骨骼动画定义与播放控制 | ✅ | app/qt3d_pet/__init__.py:13 |
| gltf_loader.py | 3269 | gltf_loader.py - GLTF/GLB 模型加载接口 | ✅ | app/qt3d_pet/__init__.py:14 |
| pet_view.py | 11093 | pet_view.py - Qt3DWindow 封装：桌宠窗口 | ✅ | app/qt3d_pet/__init__.py:15 |
| skeleton.py | 9411 | skeleton.py - 16骨骼层级定义与可视化人形构建 | ✅ | app/qt3d_pet/__init__.py:12 |
| service_facade.py | 339345 | 服务门面层 - 普通Python类，供UI层直接调用，不继承QObject，不用@Slot。 | ✅ | app/application.py:107 |
| shortcuts.py | 7807 | LoveAI v2.0 - 全局快捷键管理器 | ✅ | app/application.py:1229 |
| signals.py | 2042 | LoveAI v2.0 - 全局信号定义 | ✅ | app/application.py:18 |
| tray.py | 7756 | LoveAI v2.0 - 系统托盘管理器 | ✅ | app/application.py:1215 |
| wechat_detector.py | 6249 | LoveAI v2.0 - 微信窗口检测器 | ✅ | services/wechat_service.py:117 |
| __init__.py | 524 | LoveAI-v2 widgets 包导出 | ✅ | 包标记文件（非业务模块，不算孤岛） |
| analysis_output_card.py | 9416 | R3.3-22 单轮分析输出面板（悬浮卡 / 分析总览卡）。 | ✅ | app/widgets/main_window.py:52 |
| chat_overlay.py | 24117 | LoveAI-v2 代聊悬浮窗（ChatOverlay） | ✅ | app/widgets/__init__.py:11 |
| __init__.py | 347 | LoveAI-v2 通用自定义控件导出 | ✅ | 包标记文件（非业务模块，不算孤岛） |
| affection_ring.py | 4064 | 好感度环控件 | ✅ | app/widgets/common/__init__.py:5 |
| crisis_gender_panel.py | 6592 | 关系危机预警 + 性别自动切换 面板（需求 23.9 / 24.1.13，2026-10-27 子代理167812 真建… | ✅ | app/widgets/main_window.py:29 |
| danmaku_label.py | 2681 | 弹幕标签控件 | ✅ | app/widgets/chat_overlay.py:20 |
| gilded_button.py | 3380 | 按钮控件（视觉风格借鉴 Cherry Studio 深色主题） | ✅ | app/widgets/chat_overlay.py:21 |
| radar_chart.py | 5841 | 18维雷达图控件 | ✅ | app/widgets/common/__init__.py:6 |
| relationship_graph_widget.py | 16965 | R3.3-26 NPC 关系网络图控件（UI层，可 import PySide6）。 | ✅ | app/widgets/main_window.py:1152 |
| states.py | 1433 | 空状态/错误状态辅助控件（UI层，可 import PySide6）。offscreen 安全。 | ❌ | 全工程 grep 零结果，无测试无引用 |
| task_card.py | 4593 | 任务卡片控件 | ✅ | app/widgets/common/__init__.py:9 |
| timeline_widget.py | 13273 | 关系时间线控件（需求 23.8） | ✅ | app/widgets/main_window.py:28 |
| consult_mini.py | 9270 | LoveAI-v2 咨询小窗（ConsultMini） | ✅ | app/widgets/__init__.py:12 |
| digital_twin_panel.py | 10685 | 数字分身管理面板（需求 26.2.10） | ✅ | app/widgets/main_window.py:31 |
| float_ball.py | 16908 | LoveAI-v2 悬浮球（FloatBall）— 双模式 | ✅ | app/application.py:1342 |
| four_windows.py | 2601 | 四档窗口框架（UI层）：主窗口已有，这里做悬浮球/overlay代聊/TOP2小窗基础框架。offscreen 安全。 | ⚠️ | 有测试 1 个但生产零接线 |
| immersive_mode.py | 42609 | LoveAI-v2 沉浸式语音桌面模式（ImmersiveMode） | ✅ | app/window_manager.py:132 |
| immersive_voice_window.py | 8758 | LoveAI v2.0 - 沉浸式语音交互桌面（R3.3-49） | ⚠️ | 有测试 1 个但生产零接线 |
| kanban_widget.py | 10149 | 任务看板控件（需求 26.2.5） | ✅ | app/widgets/main_window.py:30 |
| main_window.py | 135228 | LoveAI-v2 主窗口（PySide6 原生 QWidget 重写版） | ✅ | app/widgets/__init__.py:10 |
| onboarding.py | 10515 | app/widgets/onboarding.py — 新手引导 6 步 QWidget 向导（G11/U4）。 | ✅ | app/widgets/main_window.py:34 |
| profile_optimize_card.py | 9573 | 个人资料优化建议卡片（需求 23.7） | ✅ | app/widgets/main_window.py:33 |
| quick_panel.py | 9927 | 右侧快捷面板（需求 26.3.14） | ✅ | app/widgets/main_window.py:32 |
| settings_dialog.py | 82001 | LoveAI v3.0 - 设置面板（原生QWidget） | ✅ | app/widgets/main_window.py:2182 |
| status_bar.py | 10835 | LoveAI-v2 迷你状态栏（StatusBarMini） | ✅ | app/widgets/__init__.py:14 |
| streaming_reply.py | 3227 | 流式回复控件（UI层，可 import PySide6）。QThread + signal 逐字更新。offscreen… | ⚠️ | 有测试 1 个但生产零接线 |
| training_settings_widget.py | 13065 | LoveAI v3.0 - AI 反哺训练设置面板（TrainingSettingsWidget） | ✅ | app/widgets/settings_dialog.py:1240 |
| wechat_export_widget.py | 90237 | 微信一键导出面板（WechatExportWidget） | ✅ | app/widgets/settings_dialog.py:1259 |
| wechat_preview_panel.py | 12703 | 微信实时预览面板（本地截图 + 本地 OCR，主线程 5s 轮询）。 | ✅ | app/widgets/main_window.py:60 |
| window_manager.py | 15874 | LoveAI v3.0 - 四档窗口管理器（原生QWidget桌面端） | ✅ | app/application.py:1201 |

---

## gateway/（50 个）

| 模块名 | 字节数 | 功能一句话 | 接线状态 | 证据（唯一调用方 文件:行号，或 grep 零结果） |
|---|---|---|---|---|
| __init__.py | 88 | LoveAI Gateway — 多模型聚合网关 (OpenAI 兼容)。 | ✅ | 包标记文件（非业务模块，不算孤岛） |
| config.py | 6816 | 网关配置加载。 | ✅ | gateway/app/core/catalog.py:20 |
| __init__.py | 71 | 核心引擎: 路由 / Fallback / 断路器 / 用量 / 压缩。 | ✅ | 包标记文件（非业务模块，不算孤岛） |
| catalog.py | 6420 | 模型目录自动采集。 | ❌ | 全工程 grep 零结果，无测试无引用 |
| circuit_breaker.py | 5150 | 断路器 (Circuit Breaker)。 | ✅ | gateway/app/core/engine.py:24 |
| compression.py | 4971 | Token 压缩引擎。 | ✅ | gateway/app/core/engine.py:25 |
| engine.py | 11687 | 引擎门面 — HTTP 层只跟这个类打交道。 | ✅ | gateway/app/main.py:28 |
| free_scanner.py | 18139 | OpenRouter 免费模型自动发现与维护 (参考 FreeToken-Bots, fail-closed 设计)。 | ✅ | gateway/scripts_test_scanner.py:9 |
| key_router.py | 6700 | Key 自动识别与探测。 | ❌ | 全工程 grep 零结果，无测试无引用 |
| router.py | 7501 | 路由引擎。 | ✅ | gateway/app/core/engine.py:26 |
| usage.py | 1994 | 用量窗口检查。 | ✅ | gateway/app/core/engine.py:27 |
| db.py | 8415 | SQLite 持久层。 | ✅ | gateway/app/core/catalog.py:21 |
| main.py | 8846 | LoveAI Gateway — FastAPI 应用入口。 | ✅ | FastAPI/uvicorn 入口文件 |
| models.py | 4552 | OpenAI 兼容的请求/响应 Pydantic 模型。 | ✅ | gateway/app/core/compression.py:25 |
| __init__.py | 40 | Provider 适配器插件目录。 | ✅ | 包标记文件（非业务模块，不算孤岛） |
| anthropic.py | 11602 | Anthropic Claude 适配器。 | ✅ | gateway/app/providers/registry.py:24 |
| base.py | 3541 | Provider 抽象基类 + 异常体系。 | ✅ | gateway/app/core/engine.py:28 |
| cherry_loader.py | 6605 | 从 Cherry Studio 提取的 provider 配置加载器。 | ✅ | gateway/app/main.py:31 |
| cherry_studio.py | 3142 | Cherry Studio 桌面端适配器 (参考实现)。 | ✅ | gateway/app/providers/registry.py:30 |
| colibri.py | 15283 | colibri.py — Colibri MoE 推理后端接入（第三批落库 / 调研报告项目3 施工清单） | ✅ | gateway/app/providers/registry.py:31 |
| desktop_base.py | 7384 | 桌面端软件转 API 基类 (RPA 自动化)。 | ✅ | gateway/app/providers/cherry_studio.py:14 |
| desktop_detect.py | 2203 | 检测本机安装了哪些 AI 桌面端软件。 | ✅ | gateway/app/routes/admin.py:388 |
| dsh_free.py | 11453 | dsh_free.py — 零 token DSH 免费池接入（第二批落库/任务3） | ❌ | 全工程 grep 零结果，无测试无引用 |
| gemini.py | 11160 | Google Gemini (Generative Language API) 适配器。 | ✅ | gateway/app/providers/registry.py:25 |
| huggingchat.py | 7563 | HuggingChat (huggingface.co/chat) 网页端匿名会话适配器 (best-effort)。 | ✅ | gateway/app/providers/registry.py:26 |
| key_detect.py | 6419 | Key 自动识别 — 用户只贴一个 Key, 网关按前缀/格式猜出厂商。 | ✅ | gateway/app/core/key_router.py:25 |
| openai_compat.py | 10090 | 通用 OpenAI 兼容协议适配器。 | ✅ | gateway/app/providers/registry.py:27 |
| registry.py | 64115 | Provider 注册中心 + 免费厂商目录。 | ✅ | gateway/app/main.py:30 |
| ssh_chat.py | 9572 | Hugging Face SSH Chat 适配器 (experimental / 零配置兜底)。 | ✅ | gateway/app/providers/registry.py:28 |
| web_to_api.py | 11467 | 网页转 API 适配器基类 (WebToApiProvider)。 | ✅ | gateway/app/providers/registry.py:29 |
| __init__.py | 24 | HTTP 路由层。 | ✅ | 包标记文件（非业务模块，不算孤岛） |
| admin.py | 25152 | 管理 API — /admin/* | ✅ | gateway/app/main.py:32 |
| chat.py | 5292 | POST /v1/chat/completions — OpenAI 兼容对话入口。 | ✅ | gateway/app/main.py:33 |
| models.py | 1037 | GET /v1/models — 汇总所有 provider 支持的模型, 去重后返回 OpenAI 标准列表。 | ✅ | gateway/app/main.py:34 |
| security.py | 2194 | AES-256-GCM 密钥加密存储。 | ✅ | gateway/app/core/key_router.py:30 |
| extract_cherry_providers.py | 2175 | 从Cherry Studio源码批量提取provider配置，转换成Python格式 | ✅ | 一次性探测/诊断脚本（手工运行） |
| probe_cherry.py | 1979 | 探测Cherry Studio窗口结构 | ✅ | 一次性探测/诊断脚本（手工运行） |
| scripts_probe.py | 2436 | 实测每个零配置 provider 的可达性。结果写回 registry.py 的 catalog。 | ✅ | 一次性探测/诊断脚本（手工运行） |
| scripts_probe21.py | 1928 | Probe the 13 anonymous endpoints. | ✅ | 一次性探测/诊断脚本（手工运行） |
| scripts_probe_keyless.py | 4727 | 批量实测 keyless 端点的 chat completions, 真出文本才算数。 | ✅ | 一次性探测/诊断脚本（手工运行） |
| scripts_show_catalog.py | 374 | -*- coding: utf-8 -*- | ❌ | 全工程 grep 零结果，无测试无引用 |
| scripts_test_scanner.py | 1476 | 验证 free_scanner 真能从 OpenRouter 拉免费模型。 | ❌ | 全工程 grep 零结果，无测试无引用 |
| test_cherry_reply.py | 1712 | 改进版：用时间戳对比读取AI回复 | ✅ | 一次性探测/诊断脚本（手工运行） |
| test_cherry_rpa.py | 1577 | 用键盘操作+剪贴板测试Cherry Studio | ✅ | 一次性探测/诊断脚本（手工运行） |
| test_cherry_studio.py | 1429 | 实测Cherry Studio桌面端RPA适配器 | ✅ | 一次性探测/诊断脚本（手工运行） |
| conftest.py | 4629 | 共享 fixtures: 临时 DB / GatewayConfig / 假 provider。 | ✅ | gateway 自带测试文件 |
| test_circuit_breaker.py | 2420 | 断路器三态测试。 | ✅ | gateway 自带测试文件 |
| test_fallback.py | 5333 | Fallback 链: 失败切换 / 退避 / 非流式 + 流式。 | ✅ | gateway 自带测试文件 |
| test_router.py | 3469 | 6 种路由策略的选 provider 正确性。 | ✅ | gateway 自带测试文件 |
| test_usage.py | 2925 | 用量窗口: rpm/tpm/rpd/tpd 超限自动跳过。 | ✅ | gateway 自带测试文件 |

---

## scripts/（66 个）

| 模块名 | 字节数 | 功能一句话 | 接线状态 | 证据（唯一调用方 文件:行号，或 grep 零结果） |
|---|---|---|---|---|
| _free_pool_snapshot.py | 1808 | 免费合格池基线/复测脚本：与 llm_gateway.get_free_router() 同样方式构建 | ✅ | 独立 CLI 脚本入口（设计上不被 import） |
| _inspect_state_db.py | 855 | 读 router_state.db（SQLite），看持久化的禁用/冷却/限流状态，还原运行态 eligible 真相。 | ✅ | 独立 CLI 脚本入口（设计上不被 import） |
| _p2_2_refactor_generate_replies.py | 7998 | P2-2: generate_replies 645行拆四段（前置取数/候选生成/质检/交付）。 | ✅ | 独立 CLI 脚本入口（设计上不被 import） |
| _p2_8_dead_module_scan.py | 4693 | P2-8: services/*.py 可达性统计（死模块扫描）。 | ✅ | 独立 CLI 脚本入口（设计上不被 import） |
| _probe_decisive.py | 2308 | 决定性探活：3 个候选 openrouter :free 模型，max_tokens=8，证明真出文本。 | ✅ | 独立 CLI 脚本入口（设计上不被 import） |
| _probe_llm7_chat.py | 1229 |  | ✅ | 独立 CLI 脚本入口（设计上不被 import） |
| _probe_llm7_models.py | 721 |  | ✅ | 独立 CLI 脚本入口（设计上不被 import） |
| _probe_openrouter_dynamic_free.py | 2820 | 动态拉 OpenRouter 目录，找出当前 pricing 五维全 0 的真免费模型， | ✅ | 独立 CLI 脚本入口（设计上不被 import） |
| _probe_openrouter_free.py | 2347 | 真实健康探测：用 stdlib urllib 打 OpenRouter :free 模型 chat 端点。 | ✅ | 独立 CLI 脚本入口（设计上不被 import） |
| _probe_zero_config_full.py | 1682 | 摸清 llm7 / pollinations 全部内置模型的真实存活，决定 provider 可用性。 | ✅ | 独立 CLI 脚本入口（设计上不被 import） |
| _wire_openrouter.py | 1626 | 把 openrouter 现有凭据（env OPENROUTER_API_KEY）与已验证免费模型钉进 config.j… | ✅ | 独立 CLI 脚本入口（设计上不被 import） |
| audit_claims.py | 3704 | 核对全需求补完报告里点名的 29 项落点是否真在代码里 | ✅ | 独立 CLI 脚本入口（设计上不被 import） |
| audit_doc_test.py | 9284 | 文档/测试一致性审计脚本（只读，不改业务代码） | ✅ | 独立 CLI 脚本入口（设计上不被 import） |
| audit_extra.py | 1744 | 补充：时间戳 bak 计数 + script_library 条数 + 全 docs 模块提及统计 | ✅ | 独立 CLI 脚本入口（设计上不被 import） |
| backtest_runner.py | 18304 | backtest_runner.py — 参数化、可复用的 LoveAI 回测运行器（v1）。 | ✅ | 独立 CLI 脚本入口（设计上不被 import） |
| bench_boost_glide_20261030.py | 5726 | bench_boost_glide_20261030.py — POMDP 规划器延迟奖励/探索优化前后对比。 | ✅ | 独立 CLI 脚本入口（设计上不被 import） |
| bench_compass_adv_rec_20261030.py | 14964 | bench_compass_adv_rec_20261030.py — 罗盘/对抗引擎/推荐器 v3 深度优化前后对比 … | ✅ | 独立 CLI 脚本入口（设计上不被 import） |
| bench_deception_cusum_20261030.py | 4308 | bench_deception_cusum_20261030.py — CUSUM 变点检测优化前后对比。 | ✅ | 独立 CLI 脚本入口（设计上不被 import） |
| bridges_demo.py | 10224 | R3.3-77 算法桥接·网状多维联动 —— 真接线演示（headless）。 | ✅ | 独立 CLI 脚本入口（设计上不被 import） |
| bridges_prod_verify.py | 5154 | R3.3-77 桥接网【真实启动】验证（非 demo）。 | ✅ | 独立 CLI 脚本入口（设计上不被 import） |
| build_dh_pack.py | 30027 | LoveAI 封包基础设施 - 数字人本地轨扩展包构建脚本（build_dh_pack） | ✅ | 独立 CLI 脚本入口（设计上不被 import） |
| capture_screenshots.py | 5066 | 离屏截图 + 挂载自检脚本 | ✅ | 独立 CLI 脚本入口（设计上不被 import） |
| check_c1c18_status.py | 9520 | check_c1c18_status.py — 通宵活A：核实 C1-C18 在正式代码中的现状（零假数据：每个结论带代… | ✅ | 独立 CLI 脚本入口（设计上不被 import） |
| check_contract.py | 4854 | LoveAI 硬规则校验脚本（铁律8：关键环节用硬规则）。 | ✅ | 独立 CLI 脚本入口（设计上不被 import） |
| clean_training_data.py | 6362 | 活E：38122 行训练数据全量深度清洗+统计（通宵任务包） | ✅ | 独立 CLI 脚本入口（设计上不被 import） |
| collect_payload.py | 16595 | LoveAI 封包基础设施 - 运行时与模型归集脚本（collect_payload） | ✅ | 独立 CLI 脚本入口（设计上不被 import） |
| compose_medal.py | 6357 | 成就勋章合成管线（R3.3-84 定稿实现）。 | ✅ | 独立 CLI 脚本入口（设计上不被 import） |
| cybergf_sd_batch_gen.py | 24564 | cybergf 桌宠动作帧批量生成脚本（ComfyUI API 版，img2img 模式） | ✅ | 独立 CLI 脚本入口（设计上不被 import） |
| danjuan_incremental_import.py | 14457 | danjuan_incremental_import.py —— 蛋卷（或任意微信联系人）聊天消息增量导入脚本。 | ✅ | 独立 CLI 脚本入口（设计上不被 import） |
| demo_adversarial_engine.py | 7018 | 演示/验证脚本：模拟对抗引擎端到端五步流程（需求 8.1#1）。 | ✅ | 独立 CLI 脚本入口（设计上不被 import） |
| demo_mini_love_model.py | 4450 | mini_love_model 端到端冒烟 demo。 | ✅ | 独立 CLI 脚本入口（设计上不被 import） |
| demo_r3379.py | 14628 | R3.3-79 活关系星图·NPC次级网络与家庭/伦理关系建模 —— 端到端真接线演示（headless）。 | ✅ | 独立 CLI 脚本入口（设计上不被 import） |
| demo_r3379_deepen.py | 10053 | R3.3-79 深化补充（⑧~⑫）端到端演示：NPC 侧写/可信度/矛盾检测/事件驱动。 | ✅ | 独立 CLI 脚本入口（设计上不被 import） |
| download_stt_model.py | 2930 | 预下载本地语音识别（STT）模型权重 —— 离线/内网分发场景使用。 | ✅ | 独立 CLI 脚本入口（设计上不被 import） |
| e2e_final_20261030.py | 4882 | E2E final acceptance 20261030. | ✅ | 独立 CLI 脚本入口（设计上不被 import） |
| e2e_gui_lifecycle.py | 4028 | R3.3-76 项2：桌宠生命周期 真 GUI（非 offscreen）端到端验证 | ✅ | 独立 CLI 脚本入口（设计上不被 import） |
| e2e_pet_lifecycle.py | 6150 | LoveAI R3.3-76 - 桌宠整体生命周期真实验证 | ✅ | 独立 CLI 脚本入口（设计上不被 import） |
| e2e_pet_test.py | 6676 | LoveAI v2.0 - Electron 桌宠端到端联调测试 | ✅ | 独立 CLI 脚本入口（设计上不被 import） |
| e2e_strategy_history_check_20261030.py | 1544 | Verify strategy_history.json lands on disk after a simulated… | ✅ | 独立 CLI 脚本入口（设计上不被 import） |
| e2e_window_move_uplink.py | 4203 | R3.3-76 项3：桌宠窗口拖动 x/y 走 WS 上行共享验证 | ✅ | 独立 CLI 脚本入口（设计上不被 import） |
| feedback_cli.py | 3861 | LoveAI v3.0 - 判断/推荐反馈 CLI（数据飞轮 · 命令行入口） | ✅ | 独立 CLI 脚本入口（设计上不被 import） |
| fix_h1_fk_orphans.py | 5111 | fix_h1_fk_orphans.py — H1 外键悬空修复迁移脚本 | ✅ | 独立 CLI 脚本入口（设计上不被 import） |
| free_channel_keycheck.py | 19706 | 免费路由「需 Key 渠道」连通性自检（只读、掩码、不伪造） | ✅ | 独立 CLI 脚本入口（设计上不被 import） |
| free_router_diag.py | 7132 | 免费模型路由诊断脚本（R3.4 路由内核的「出口」）。 | ✅ | 独立 CLI 脚本入口（设计上不被 import） |
| free_router_live_probe.py | 6548 | 零配置免费 provider 真实可用性实测（真联网，逐条打印原始响应片段）。 | ✅ | 独立 CLI 脚本入口（设计上不被 import） |
| key_master_portrait.py | 3237 | 绿幕母版色键抠像 → 透明底真人感立绘（沉浸桌面右侧立绘素材）。 | ✅ | 独立 CLI 脚本入口（设计上不被 import） |
| migrate_xml_garbage_20261102.py | 4671 | P0-4: 清洗 chat_messages.content 里的微信 XML 垃圾行。 | ✅ | 独立 CLI 脚本入口（设计上不被 import） |
| _test_engine.py | 632 |  | ✅ | 独立 CLI 脚本入口（设计上不被 import） |
| _test_sched.py | 847 | 1. 调度实测：当前小时即触发（now.hour >= hour 立即触发） | ✅ | 独立 CLI 脚本入口（设计上不被 import） |
| pet_voice_bridge.py | 10739 | LoveAI-v2 系统精灵语音后端桥接（关系分析助手，独立运行，不依赖 Qt 主程序）。 | ✅ | 独立 CLI 脚本入口（设计上不被 import） |
| probe_analysis_card.py | 3947 | 探针：六字段面板数据平铺（问题3） | ✅ | 独立 CLI 脚本入口（设计上不被 import） |
| probe_chinese_eot.py | 5263 | 探针：中文 EoT 开关 + Smart Turn VAD 真触发（问题1 / 问题4） | ✅ | 独立 CLI 脚本入口（设计上不被 import） |
| probe_immersive_layout.py | 1425 | 沉浸桌面新版式离屏截图探针（2026-10-12 参考图整改验证）。 | ✅ | 独立 CLI 脚本入口（设计上不被 import） |
| probe_immersive_recording_tts.py | 4307 | 探针：沉浸式录音走 voice_pipeline/speech_service（问题5） | ✅ | 独立 CLI 脚本入口（设计上不被 import） |
| probe_memory_gate.py | 4817 | 探针：记忆闸门真接通（问题6） | ✅ | 独立 CLI 脚本入口（设计上不被 import） |
| probe_model_gaps.py | 3688 | 探针：四模型缺口真代码兜底（问题9） | ✅ | 独立 CLI 脚本入口（设计上不被 import） |
| probe_npd_production.py | 4313 | 探针：NPD 识别生产链路（问题2） | ✅ | 独立 CLI 脚本入口（设计上不被 import） |
| probe_six_layer.py | 3970 | 探针：六层人格真接入 analyze()（问题7） | ✅ | 独立 CLI 脚本入口（设计上不被 import） |
| r3380_verify.py | 8788 | R3.3-80 桥接层真接线全链路演示（交付核心证据）。 | ✅ | 独立 CLI 脚本入口（设计上不被 import） |
| scripts_gen_pet_sprites.py | 4691 | 一次性脚本：用 PIL 在 assets/pet_sprites/ 下生成占位立绘帧。 | ✅ | 独立 CLI 脚本入口（设计上不被 import） |
| scripts_r3381_sample.py | 4561 | R3.3-81 真实聊天样本验证：走通完整 update_from_message，输出分析结论+证据链+delta。 | ✅ | 独立 CLI 脚本入口（设计上不被 import） |
| seed_demo_data.py | 9080 | LoveAI 演示数据种子脚本（一次性，幂等） | ✅ | 独立 CLI 脚本入口（设计上不被 import） |
| smoke_affect_pipeline_20261028.py | 3865 | LoveAI 感受反应链 + 身份连续性 · 回复管线端到端冒烟（2026-10-28） | ✅ | 独立 CLI 脚本入口（设计上不被 import） |
| smoke_five_modules.py | 4916 | smoke_five_modules.py — 通宵活4：五模块接真实数据 smoke | ✅ | 独立 CLI 脚本入口（设计上不被 import） |
| verify_night_shift.py | 5942 | verify_night_shift.py — 通宵活10：验收脚本（通宵产出全量核验） | ✅ | 独立 CLI 脚本入口（设计上不被 import） |
| write_bugfix_report.py | 7887 | 生成活A最终交付：docs/bugfix_report_C1C18_20261027.md + 全文件 py_compi… | ✅ | 独立 CLI 脚本入口（设计上不被 import） |

---

---

## 十一、【登记但零调用】ALL_SERVICE_MODULES 专项核对

`app/service_facade.py:38-107` 登记 **153** 个模块名（懒加载入口 `get_module()` 在第 176 行）。

- **get_module() 全工程业务调用：仅 1 处** —— `app/service_facade.py:566` 自调 `get_module('r7_safety_privacy')`。
  即：这份「统一模块注册中心」除自身外没有任何 UI/业务代码触发它；登记 ≠ 接线，运行时靠的是各业务文件直接 `from services.X import`。
- 登记名中 **无对应 .py 文件** 的：无

**登记在册、至今生产零接线的模块（grep 全工程直接 import 零结果）：**

| 登记模块 | 字节数 | 证据 |
|---|---|---|
| character_file_renderer | 16436 | grep 全生产区零 import；仅 service_facade.py:71 字符串登记 |
| digital_human | 3718 | grep 零 import；仅 service_facade.py:68 字符串登记 |
| realtime_digital_human | 5974 | grep 零 import；仅 service_facade.py:68 字符串登记 |
| portrait_generator | 11124 | grep 零 import；仅 service_facade.py:71 字符串登记 |
| nontext_analysis | 6565 | grep 零 import；仅 service_facade.py:78 字符串登记 |
| nontext_processing | 29201 | grep 零 import；仅 service_facade.py:78 字符串登记 |
| hf_ssh_channel | 8861 | 模块自标 deprecated 2026-11-03(G7d)，disabled 占位 |

> 注：baseline_surprise / level_clearing / action_panel / interaction_rhythm / superstition_playalong / psych_catalog / attribution_registry / model_race / realtime_feedback / tts_emotion / proactive_outreach / commitment_model 虽曾是登记零调用，但本轮复核均已被业务文件直接 import（见下节对账）。

---

## 十二、【历史报告对账】三份旧报告孤岛清单逐个复核

| 报告登记模块 | 当时状态(报告日期) | 现在状态 | 证据（文件:行号） |
|---|---|---|---|
| action_panel | P2报告 A1 孤岛 / 缺口报告：031晚已接 | ✅已接上 | services/analysis_orchestrator.py:682 `from services.action_panel import build_action_panel`，真实调用并登记 modules_called |
| baseline_surprise | P2报告 A2 孤岛 | ✅已接上 | app/background_scheduler.py:385 import extract_reply_lags/evaluate_reply_surprise；scheduler 由 app/application.py:116 实例化 |
| character_file_renderer | P2报告 A3 孤岛 | ⚠️仍孤岛 | grep 全生产区零 import，仅 service_facade.py:71 字符串 |
| digital_human | P2报告 A4 孤岛 | ⚠️仍孤岛 | grep 零 import，仅 service_facade.py:68 字符串 |
| hf_ssh_channel | P2报告 A5 disabled | ❌仍占位 | 模块 docstring 自标 deprecated 2026-11-03(G7d) |
| interaction_rhythm | P2报告 A6 孤岛 | ✅已接上 | services/analysis_orchestrator.py:693 `InteractionRhythm().on_user_message(...)` |
| level_clearing | P2报告 A7 孤岛 | ✅已接上 | services/game_system.py:324 import level_clearing |
| nontext_analysis | P2报告 A8 孤岛 | ⚠️仍孤岛 | grep 零 import；persona_analyzer.py:4622 用自己的 raw SQL join，不走本模块 |
| nontext_processing | P2报告 A9 孤岛 | ⚠️仍孤岛 | grep 零 import；它是 nontext_annotations 表唯一写入方，从未被调→表从未被生产写入 |
| portrait_generator | P2报告 A10 孤岛 | ⚠️仍孤岛 | grep 零 import，仅 service_facade.py:71 字符串 |
| proactive_outreach | P2报告 A11 孤岛 | ✅已接上 | app/background_scheduler.py:388 import should_recommend_outreach |
| psych_catalog | P2报告 A12 孤岛 | ✅已接上 | services/analysis_orchestrator.py:717 `from services import psych_catalog` |
| realtime_digital_human | P2报告 A13 孤岛 | ⚠️仍孤岛 | grep 零 import，仅 service_facade.py:68 字符串 |
| superstition_playalong | P2报告 A14 孤岛 | ✅已接上 | services/analysis_orchestrator.py:705 `maybe_playalong(chat_text)` |
| attribution_registry | P2报告 B1 测试孤儿 | ✅已接上 | services/analysis_orchestrator.py:751 `with AttributionRegistry() as _reg` |
| model_race | P2报告 B2 测试孤儿 | ✅已接上 | services/llm_gateway.py:585 `racer = get_model_racer(); racer.race(...)`，失败回退单路 |
| realtime_feedback | P2报告 B3 测试孤儿 | ✅已接上 | services/analysis_orchestrator.py:769 `_rf.on_incoming_message(...)` |
| tts_emotion | P2报告 B4 测试孤儿 | ✅已接上 | services/analysis_orchestrator.py:782 `get_tts_emotion_service()` |
| voice_emotion | P2报告 B5 测试孤儿 + 历史声明✅ | ⚠️半接（链路整体断） | 唯一生产引用 services/nontext_processing.py:288，而 nontext_processing 自身零调用→实际未接入 |
| wechat_login_window_monitor | P2报告 B6 演练脚本引用 | ⚠️仍孤岛 | grep 生产区零 import（_wx_verify 演练脚本不计） |
| _verify_wiring_20261030 | P2报告 C1 一次性脚本 | ✅已归档 | 已在 services/_archived_dead_20261101/ 下 |
| app/widgets/common/states.py | P2报告 D1 孤岛 | ⚠️仍孤岛 | grep make_empty_state/make_error_state 全工程仅自身 |
| app/widgets/four_windows.py | P2报告 D2 被 float_ball 替代 | ⚠️仍孤岛 | 仅 tests/test_batch11_features.py 引用 |
| app/widgets/immersive_voice_window.py | P2报告 D3 被 immersive_mode 替代 | ⚠️仍孤岛 | 仅 tests/test_immersive_voice_window.py 引用 |
| app/widgets/onboarding.py | P2报告 D4 重复实现 | ✅已接上（D4解决） | app/widgets/main_window.py:34 import OnboardingWizard，:333 实例化弹 6 页向导 |
| app/widgets/streaming_reply.py | P2报告 D5 测试替身 | ⚠️仍孤岛 | 仅 tests/test_batch11_features.py 引用 |
| commitment_model | 代码筛查报告25死名单 | ✅已接上 | services/analysis_orchestrator.py:215 |
| persona_simulator | 代码筛查报告25死名单 | ⚠️仍孤岛 | 仅根目录散落 test_persona_simulator_real.py:26 |
| fourier_outline | 代码筛查报告25死名单 | ⚠️仍孤岛 | 仅根目录散落 test_fourier.py:3 |
| free_channel_catalog | 代码筛查报告25死名单 | ⚠️仍孤岛 | 仅根目录散落 _audit_free_channels.py:4 |
| llm_providers | 代码筛查报告25死名单 | ⚠️仍孤岛 | 仅 scripts/pet_voice_bridge.py:75 |
| tts_providers | 代码筛查报告25死名单 | ⚠️仍孤岛 | 仅 scripts/pet_voice_bridge.py:76 |
| chat_summarizer | 代码筛查报告25死名单 | ⚠️仍孤岛 | 仅根目录散落 test_all_new_modules.py:6 |

**对账汇总：** 历史登记 33 个孤岛 → 已接上 **14**（含 D4 onboarding 重复实现问题解决）、仍孤岛 **17**、disabled/归档 **2**。

**新冒出的孤岛（三份旧报告均未登记）：**

| 新模块 | 字节数 | 证据 |
|---|---|---|
| services/affection_engine_v4.py | 31742 | grep 全生产区零 import；带 5 个测试文件；现役 affection_engine.py(120KB) 仍是主用 |
| services/cold_start.py | 4844 | 生产零 import，仅 1 个测试 |
| services/ocr_node_aware_merger.py | 5731 | 生产零 import，仅 1 个测试 |
| services/uia_desktop_bridge.py | 11123 | 生产零 import，仅 1 个测试 |
| gateway/app/core/catalog.py | 6420 | gateway 内部零 import（catalog 逻辑已在 gateway/app/main.py:45-130 内联重写，本文件成死重复） |
| gateway/app/core/key_router.py | 6700 | gateway engine.py 未 import 它（engine.py:24-28 只引 circuit_breaker/compression/router/usage/base）；其下游 key_detect/security 随它一起悬空 |
| gateway/app/providers/dsh_free.py | 11453 | registry.py 的 FREE_PROVIDER_CATALOG 未登记它，build_provider 走不到 |

---

## 十三、【历史已实现声明复核】（验收基准线）

> 本节为后续修复会话接线成果的验收基准：修复方说接了哪个，本表那个就该从 ⚠️ 挪走；对不上就是假接。

| 模块 | 历史声明 | 复核结论 | 证据（调用方 文件:行号 或 grep 零结果） |
|---|---|---|---|
| services/voice_emotion.py | ✅语音情绪识别，单测4/4过 | ❌假报 | 生产唯一引用 services/nontext_processing.py:288（该文件自身零生产调用）；grep 其余全工程零结果。单测过≠生产接线 |
| services/nontext_processing.py | ✅非文本高深度处理，1661行注解落库 | ❌假报 | 模块生产零 import（仅 service_facade.py:78 字符串）；它是 nontext_annotations 表唯一 CREATE/INSERT 方（:648/:673/:676），从未被调→表从未被生产写入，落库声明不成立 |
| services/nontext_analysis.py | ✅非文本标注读取，供画像/好感度 join | ❌假报 | 模块生产零 import；persona_analyzer.py:213/4622-4635 是自己写 raw SQL `_join_nontext_annotations`，没走本模块接口 |
| speech_service（语音转文字主链路） | ✅语音转文字 | ✅真接（但仅限麦克风快捷键链路） | app/application.py:1028-1029 实例化 SpeechService；app/shortcuts.py:121 Ctrl+Alt+V 走 SpeechService.get_voice_pipeline()；app/widgets/immersive_mode.py:655 沉浸式录音走它 |
| wechat_importer.transcribe_voice（微信语音消息转写） | ✅语音转文字（隐含微信链路） | ⚠️写了没接 | 定义于 services/wechat_importer.py:950，grep 全工程零调用方；wechat_cache_reader.py:110 同名方法同样零调用；stt_service.WhisperSTT 仅被孤岛 nontext_processing.py:162/276 与 scripts/pet_voice_bridge.py:77 引用 |
| emotion_analyzer.merge_emotion_hint | docstring 说非文本消息处理前该调 | ❌假报 | merge_emotion_hint 定义于 services/nontext_analysis.py:121；grep emotion_analyzer.py 内 nontext 零命中；全工程仅 nontext_analysis.py 自身 docstring 示例（:16/:20） |

**复核小结：** 6 项历史✅声明里，真接 1 项（speech_service 麦克风链路）、半接 1 项（transcribe_voice 函数在但微信链路从不调）、假报 4 项（voice_emotion / nontext_processing / nontext_analysis / merge_emotion_hint——全挂在 nontext 这条死链上）。

---

## 十四、【partA 汇总与优先级】

- 覆盖模块：**434**（services 顶层 191 / bridges 20 / collectors 36 / evidence_engine 8 / mini_love_model 9 / wechat_adapters 5 / archived_dead 1 / app 48 / gateway 50 / scripts 66）
- ✅已活 **381** ｜ ⚠️孤岛 **20** ｜ ❌死代码 **33**
- scripts 66 个与 gateway 探测脚本/入口按「独立 CLI/入口设计」计入已活（不被 import 是常态）；真正的业务孤岛集中在 services 顶层与 app/widgets。

**P0（运行时接线断裂、影响主流程正确性）：**
1. **nontext 整条死链**：nontext_processing（写表唯一方）从未被调 → nontext_annotations 表生产空表 → persona_analyzer.py:4635 的 LEFT JOIN 永远拿不到内容 → 画像语料对红包/转账/语音/位置等非文本消息持续「看不见」。voice_emotion 挂这条链上也一起死。
2. **微信语音消息从不转写**：wechat_importer.transcribe_voice:950 零调用，对方发来的语音消息文本从未进 chat_messages。
3. **gateway key_router 悬空**：gateway/app/core/key_router.py + key_detect.py + security.py 整条 key 路由链未被 engine.py import，gateway 的免费 key 轮换/检测能力未启用。

**P1（登记但零调用 / 历史孤岛仍在）：**
character_file_renderer、digital_human、realtime_digital_human、portrait_generator（登记在册直接 import 零结果）；wechat_login_window_monitor。

**P2（测试孤儿 / 仅非生产引用）：**
voice_emotion（引用方自身也是孤岛）、persona_simulator、fourier_outline、chat_summarizer、free_channel_catalog、llm_providers、tts_providers、affection_engine_v4、cold_start、ocr_node_aware_merger、uia_desktop_bridge、common/states.py、four_windows.py、immersive_voice_window.py、streaming_reply.py。

**P3（边缘死代码 / 待清理）：**
hf_ssh_channel（自标 deprecated 占位）、gateway/app/core/catalog.py（逻辑已被 main.py 内联，成死重复）、gateway/app/providers/dsh_free.py（catalog 未登记）、_archived_dead_20261101 归档件、collectors/ 下 29 个采集诊断脚本（android/pc/thirdparty 演练套件，设计为手工诊断工具）。

> 冻结区遵守声明：knowledge/、wechat_*.py×17、services/boost_glide_planner.py 全程只读未改；本盘点仅产出本报告一个文件。


---

# Part B：loveai_gpt 子项目盘点（自有代码 95 模块 + vendor 1396 另计）

> 以下为 partB 完整报告。

# loveai_gpt 子项目接线孤岛盘点（Part B · 只读）

- 工程根：`F:\LoveAI_Portable\LoveAI-v2`
- 盘点范围：`services\loveai_gpt\` 全部 `.py`（已排除 `vendor_lightrag\`、`__pycache__\`、`backups\`、`skills_archive\`）
- 盘点日期：2026-11-03
- 原则：只读，未改任何工程文件；所有结论附 grep 证据（文件:行号）

---

## 0. 总量与分层

| 层 | 文件数 | 说明 |
|---|---|---|
| **loveai_gpt 在范围 .py 总数** | **1491** | 任务给定口径，实测一致 |
| ├─ `python\vendor\` 第三方 pip 镜像 | 1396 | numpy / PIL / onnxruntime / tokenizers / huggingface_hub / sqlite_vec / click / anyio / tqdm … 非本项目自有代码 |
| ├─ `python\` 顶层自有松散脚本 | 82 | 本次盘点主体 |
| ├─ 根目录 `loveai_gpt\*.py` | 7 | `__init__.py` / dataset.py / generate.py / model.py / tokenizer.py / train.py / smoke_test.py（nanoGPT 原始骨架） |
| ├─ `c\`  | 1 | `auto_compare.py`（同目录另有大量 .c/.exe 非 .py，不在本次统计） |
| └─ `data\` | 5 | `_gen_dialog.py` / `_gen_templates.py` / `_inspect_tok.py` / `_smoke_tok.py` / `validate_with_tokenizer.py` |

> 1491 = 1396(vendor) + 82(python 松散) + 7(根) + 1(c) + 5(data)。
> **vendor 1396 个文件是第三方库镜像，不是 loveai_gpt 自有代码，下文"死文件/孤岛"统计只针对 95 个自有文件。**

---

## 1. 主工程运行时真接线的文件（✅ 已活）

全工程 grep（app/ gateway/ scripts/ tools/ plugins/ services/ tests/ browser_ai/ media_pipeline/，排除 loveai_gpt 自身与 venv/node_modules/dist）命中的所有 `loveai_gpt` 引用，逐条核实后，**真正被主程序运行时 import 的只有 2 个文件**：

| 文件 | 字节数 | 功能一句话 | 接线状态 | 证据（引用方文件:行号） |
|---|---|---|---|---|
| `services\loveai_gpt\python\safe_wechat_listener.py` | 4995 | 截屏+红点+OCR 轮询微信窗口，事件写 events.log.jsonl（零封号 B 类远程镜像链路） | ✅ 运行时已活（config 开关 `safe_wechat_listener.enabled`，默认关） | `app\application.py:196` 启动时调 `_init_safe_wechat_listener()`；`:323-327` 把 `python\` 加进 sys.path 后 `import safe_wechat_listener as _swl`，`:330` 起 daemon 线程 `_swl.listen()` |
| `services\loveai_gpt\python\vision_collector.py` | 19004 | WeChatVisionCollector：按 HWND 抓前台窗口 BGR 帧（MCP 截图/OCR 工具的真实后端） | ✅ 运行时已活（MCP 工具触发，异常静默降级） | `services\codex_adaptation.py:400-403` `_tool_screenshot` 内 `sys.path.insert` 后 `from vision_collector import WeChatVisionCollector`；`:437-440` `_tool_ocr` 同样 import，`:409/:445` 调 `.capture_bgr()` |

**关键定性**：
- safe_wechat_listener 是"默认关"的 daemon——用户在 config.json 打开才真跑，但**代码接线是活的**（启动链上挂着）。
- vision_collector 是 MCP `screenshot`/`ocr` 两个工具的真实实现后端，用户/Agent 调工具即活。
- 其余 grep 命中点均为"路径字符串 / 数据文件 / 验收脚本"，**不构成 import 接线**：
  - `app\widgets\wechat_preview_panel.py:214` —— 只读 `python\events.log.jsonl` 这个**数据文件**（safe_wechat_listener 的产物），不 import 任何 .py。
  - `services\training_engine.py:547` —— 读 `models/loveai_gpt/tokenizer_char.json`（数据文件）。
  - `tools\franken_ocr\make_test_img.py:6` —— `sys.path.insert` 指向 `python\vendor`，但脚本本身只用 PIL，该 insert 是**残留死路径**，未 import 任何 loveai_gpt 自有模块。

---

## 2. 被外部脚本/子进程/测试引用的文件（⚠️ 离线脚本，不在启动链）

| 文件 | 字节数 | 功能一句话 | 接线状态 | 证据 |
|---|---|---|---|---|
| `python\export_weights_v4.py` | 2854 | 把训练后的 .pt 权重导出成 C 侧 `weights_c_v4.bin` | ⚠️ 离线（被 training_engine 子进程拉起，训练本身默认关） | `services\training_engine.py:661-662` `subprocess.run([sys.executable, exp_script])`，exp_script 即此文件 |
| `python\skill_grown.py` | 3403 | 从对话抽取技能、追加 jsonl、按 query recall | ⚠️ 离线 smoke | `scripts\smoke_five_modules.py:13` `from skill_grown import SkillGrown` |
| `python\honcho_user_profile.py` | 5230 | 用户画像/事件记忆，产出 recall_prompt | ⚠️ 离线 smoke | `scripts\smoke_five_modules.py:14` `from honcho_user_profile import HonchoProfile` |
| `python\batch_generate_select.py` | 3959 | 生成 n 条候选回复并打分选优 | ⚠️ 离线 smoke | `scripts\smoke_five_modules.py:15` `from batch_generate_select import BatchGenerator` |
| `python\llm_router.py` | 11858 | 读 providers.toml，按策略选 LLM provider | ⚠️ 离线 smoke | `scripts\smoke_five_modules.py:16` `from llm_router import LLMRouter` |
| `python\clip_dispatcher.py` | 2470 | 按情绪选 clip 片段，可接 honcho 画像 | ⚠️ 离线 smoke | `scripts\smoke_five_modules.py:17` `from clip_dispatcher import ClipDispatcher, ClipPick` |
| `c\auto_compare.py` | 5010 | 对比 C 侧 exe 输出与期望，产出 md 报告 | ⚠️ 离线验收（一次性） | `scripts\verify_night_shift.py:70-71` 仅 `f5.exists()` 判存，不 import |

**测试侧（pytest，非运行时）**：
- `tests\test_ai_detect_c.py:17-24` 校验 `c\chat_analysis\ai_detect.c` 存在 + 函数签名（C 文件，不在本次 .py 范围）。
- `tests\test_multi_factor_c.py:16-23` 校验 `c\rules\multi_factor.c` 存在（同上，C 文件）。
- 两个测试都不 import 任何 loveai_gpt 的 .py。

---

## 3. 子项目内部接线（python\ 82 个松散文件互引）

用脚本抽取全部 import/from 边（排除 vendor/__pycache__/自引用），得到内部调用图：

### 3.1 内部有被调用方的模块（13 个，链条如下）

| 模块 | 字节数 | 被谁 import（内部证据） | 定性 |
|---|---|---|---|
| `four_layer_bridge.py` | 6983 | `honcho_user_profile.py`、`relation_graph.py`、`skill_grown.py`、`full_chain_smoke.py` | 内部桥接中枢 |
| `vector_memory.py` | 9008 | `four_layer_bridge.py` | 被桥调用 |
| `ocr_franken.py` | 9860 | `vision_collector.py`、`_verify_franken_fallback.py` | OCR 后端（vision_collector 内部用） |
| `ui_tree.py` | 1507 | `screen_read.py` | 被屏幕读取用 |
| `wechat_ocr_reader.py` | 6310 | `safe_operation.py` | 被安全操作层用 |
| `cloud_gateway.py` | 2432 | `dual_ai_evolution.py`、`free_token_router.py` | 云网关抽象 |
| `sampler_rpe.py` | 3312 | `train_v4_rpe.py` | RPE 训练专用采样器 |
| `reed_solomon.py` | 5450 | `_selftest_rs_20261028.py` | 纠错编码自测对象 |
| `draft_killer.py` | 6758 | `test_draft_killer.py` | 草稿扼杀器 |
| `four_color_signal_density.py` | 6286 | `test_four_color_signal_density.py` | 四色信号密度 |
| `ioi_iod_detector.py` | 7756 | `test_ioi_iod_detector.py` | IOI/IOD 检测 |
| `no_contact_timer.py` | 6617 | `test_no_contact_timer.py` | 断联计时 |
| `reply_quality_scorer.py` | 7314 | `test_reply_quality_scorer.py` | 回复质量打分 |

> 注：`vision_collector.py` 同时被外部（§1）和内部（`screen_read.py`、`_verify_franken_fallback.py`）import；`skill_grown/honcho_user_profile/batch_generate_select/llm_router/clip_dispatcher` 同时被外部 smoke（§2）和内部 `real_data_smoke.py` import。

### 3.2 内部 smoke/自测入口（手动跑，非启动链）

`real_data_smoke.py`(4844B)、`full_chain_smoke.py`(4748B)、`run_all_tests.py`、`_verify_franken_fallback.py`(2562B)、`_selftest_rs_20261028.py`(2088B) 等——全是 `python xxx.py` 手动执行的验证脚本。

---

## 4. 零接线 / 手动入口文件分组统计

loveai_gpt **自有代码 95 个 .py** 中，除 §1/§2/§3 已点名的 22 个有明确引用方外，剩余 ~73 个按子目录/命名模式分组（代表文件 3-5 个，不逐个列名）：

| 分组 | 数量(约) | 代表文件 | 定性 |
|---|---|---|---|
| `python\` 训练入口脚本 | 9 | `train_v4.py`(6600B)、`train_v3.py`、`train_v2.py`、`train_v4_cont.py`、`train_v4_cont2.py`、`train_v4_rpe.py`、`train_d512_l8_cont.py`、`train_continue.py`、`infer_v3.py` | ⚠️ 手动训练/推理入口（无 importer，但本来就是 `python xxx.py` 直跑） |
| `python\` 导出/蒸馏脚本 | 5 | `teacher_generate.py`(3965B)、`export_weights.py`(776B)、`export_weights_v4_cfg.py`(3598B)、`export_tokenizer_char.py`(567B)、`merge_distill.py` | ⚠️ 手动后处理 |
| `python\` 测试/selftest 脚本 | 12 | `test_draft_killer.py`、`test_ioi_iod_detector.py`、`run_all_tests.py`、`_selftest_consensus_rs_20261028.py`、`_selftest_deception_detector_20261028.py`、`_selftest_direction_compass_20261028.py` | ⚠️ 手动 pytest/自测 |
| `python\` RDP/截屏工具 | 10 | `rdp_server.py`、`rdp_client.py`、`local_rdp_server.py`、`local_rdp_client.py`、`local_rdp_pipe_server.py`、`local_rdp_pipe_client.py`、`local_rdp_pipe_selftest.py`、`screen_mirror.py`、`screen_distill.py`、`verify_named_pipe.py` | ⚠️ 手动工具脚本 |
| `python\` 数据清洗/语料分析 | 8 | `analyze_corpus.py`、`analyze_ocr_template.py`、`analyze_ocr_template2.py`、`inspect_data.py`、`merge_dedup.py`、`clean_legacy_chat.py`、`wechat_db_export.py`、`input_pipeline.py` | ⚠️ 离线数据处理 |
| `python\` 孤立策略/实验模块 | ~15 | `daily_review.py`、`deep_analysis.py`、`dual_ai_evolution.py`、`experience_log.py`、`free_token_router.py`、`image_b_channel.py`、`online_learning.py`、`race_gateway.py`、`reverse_check.py`、`safe_operation.py`、`self_improve.py`、`skill_3d_generate.py`、`skill_auto_distill.py`、`trace_log.py`、`no_contact_timer`(已算§3) | ❌ 疑似死文件（无任何 importer、无 workflow 引用、无外部脚本调用，属实验/遗留模块） |
| 根目录 nanoGPT 骨架 | 7 | `model.py`(8597B)、`train.py`(9936B)、`generate.py`(6354B)、`dataset.py`、`tokenizer.py`(13844B，唯一被 `data\_smoke_tok.py` import)、`smoke_test.py`、`__init__.py`(511B) | ⚠️ 早期 nanoGPT 原始骨架，已被 `python\train_v4*.py` 取代，仅留作历史参照 |
| `data\` tokenizer/数据生成脚本 | 5 | `_gen_dialog.py`、`_gen_templates.py`、`_inspect_tok.py`、`_smoke_tok.py`、`validate_with_tokenizer.py` | ⚠️ 手动数据生成/校验 |
| `python\vendor\` 第三方镜像 | 1396 | numpy / PIL / onnxruntime / tokenizers / huggingface_hub / sqlite_vec … | 📦 vendored 依赖（不是 loveai_gpt 自有代码，靠 sys.path 裸用） |

---

## 5. R3 修过路径的文件现状

grep `Path(__file__).resolve().parents[3]` 命中 **36 个文件**（任务口径 ~40；另有 3 个用 `parents[2]` 变体，合计 39 ≈ 40）。名单：

```
python\teacher_generate.py    python\four_layer_bridge.py    python\train_v2.py
python\infer_v3.py            python\_verify_franken_fallback.py  python\deep_analysis.py
python\ocr_franken.py         python\train_v4_rpe.py         python\export_weights.py
python\train_d512_l8_cont.py  c\auto_compare.py              python\llm_router.py
python\export_weights_v4_cfg.py  python\skill_grown.py       python\daily_review.py
python\train_v4_cont2.py      python\train_v4_cont.py        python\vision_collector.py
python\honcho_user_profile.py python\export_tokenizer_char.py python\full_chain_smoke.py
python\verify_named_pipe.py   python\clip_dispatcher.py      python\experience_log.py
python\wechat_db_export.py    python\train_v3.py             python\train_v4.py
python\export_weights_v4.py   python\analyze_ocr_template.py python\analyze_corpus.py
python\relation_graph.py      python\real_data_smoke.py      python\batch_generate_select.py
python\vector_memory.py      python\analyze_ocr_template2.py python\clean_legacy_chat.py
```

**接线现状定性**：
- 其中真接线的：`vision_collector.py`（§1 ✅）、`export_weights_v4.py`（§2 ⚠️ subprocess）、`skill_grown/honcho_user_profile/batch_generate_select/llm_router/clip_dispatcher`（§2 ⚠️ smoke）、`four_layer_bridge/vector_memory/ocr_franken`（§3 内部链）、`c\auto_compare.py`（§2 验收）。
- 其余 ~25 个 R3 文件属 §4 的离线训练/分析/实验脚本组——路径修好了，但依旧没人调用，仍在孤岛状态。

---

## 6. daily_retrain_workflow.json 引用文件存在性核对

文件位置：`services\loveai_gpt\pipelines\daily_retrain_workflow.json`（`"active": false`，本身已停用）。

| workflow 节点 | JSON 里写死的命令路径（行号） | 实测存在性 | 结论 |
|---|---|---|---|
| step1_crawl (L26) | `F:\LoveAI_Portable\LoveAI-v2\python\crawl_love_content.py` | ❌ **不存在**（工程根无 `python\` 目录，Test-Path=False；全工程递归搜索无此文件） | 死引用 |
| step2_clean (L40) | `F:\LoveAI_Portable\LoveAI-v2\python\clean_and_append.py` | ❌ **不存在**（同上） | 死引用 |
| step3_train (L54) | `F:\LoveAI_Portable\LoveAI-v2\c\train.exe` | ❌ **不存在**（工程根无 `c\` 目录；全工程递归无 `train.exe`） | 死引用 |
| step4_smoke_log (L68) | 写 `logs\daily_retrain.log` | 日志目录存在 | 唯一能跑通的节点 |

**结论**：该 n8n 流程 4 个节点里 3 个命令目标全部不存在（路径还写错了层级——实际文件应在 `services\loveai_gpt\` 下，而 JSON 指向了工程根），且 `"active": false`。**整条 daily_retrain 链是死的，从未真正跑通过。** 真实训练回流走的是 `services\training_engine.py`（config 开关，默认关）。

---

## 7. 汇总数字

| 指标 | 数量 |
|---|---|
| loveai_gpt 在范围 .py 总数 | **1491** |
| └ `python\vendor\` 第三方镜像（非自有） | 1396 |
| └ 自有代码（python 松散 82 + 根 7 + c 1 + data 5） | **95** |
| **✅ 运行时已活**（主程序启动链/MCP 真调） | **2**（safe_wechat_listener、vision_collector） |
| **⚠️ 离线脚本**（外部脚本/subprocess/test/内部链/手动训练入口） | **~78**（含 20 个有引用方 + ~58 个手动入口/数据脚本） |
| **❌ 疑似死文件**（无任何引用、实验/遗留模块） | **~15**（见 §4"孤立策略/实验模块"组） |

**一句话结论**：loveai_gpt 是个以离线训练/实验脚本为主的独立子项目；主工程运行时只真正接了 2 个文件（safe_wechat_listener、vision_collector）；daily_retrain_workflow.json 是三条命令全失效的死流程；R3 修过路径的 ~40 个文件里，只有 ~10 个真正被接线，其余仍在孤岛。

