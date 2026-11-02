# 分片B 代码双向对账结果（Q/P/S/D/T/U 系列）

> 对账时间：2026-10-28
> 工程根：F:\LoveAI_Portable\LoveAI-v2
> 搜索范围：services\loveai_gpt\python\、services\、app\（重点 app\widgets\、app\application.py、app\service_facade.py）
> 排除：node_modules/.venv/dist/_archive/isolated/*.bak/backups/_c2f_merge
> 铁律：只读取证，未改任何代码；未触碰 weights_c_v4.bin / knowledge\ / boost_glide_planner.py

## 分片B 对账结果（共 57 项代码声称 + 4 项状态项）

| 日志位置 | 声称(摘要) | 结论 | 证据(文件:函数:行号) | 建议 |
|---|---|---|---|---|
| Q1 (L123) | 对象视角咨询（私教模式）consult_engine.py | 已实现 | services\consult_engine.py:6-7 注释 "other - 对象视角/私教模式"；consult() L103 mode="other" 分支 | — |
| Q2 (L124) | 自我成长咨询 consult_engine.py | 已实现 | services\consult_engine.py:6 注释 "self - 自我成长咨询"；consult() L103 mode="self" 默认 | — |
| Q3 (L125) | xiaomei 三轮 + quality_gate 三重检查，624行 | 已实现 | services\consult_engine.py 实测 624 行（精确）；三轮引擎 L22-27（第三轮人格化生成 L179）；_quality_gate() L554。注：代码中无 "xiaomei/小美" 字样，三轮引擎本身存在，系早期命名未入代码 | 日志"xiaomei"为人设代称，建议改为"三轮引擎"避免误导 |
| Q4 (L126) | safety_filter ~50组映射，敏感词替换+套话过滤 | 已实现 | services\safety_filter.py 355 行；字典映射条目实测 36 条（key:value 引号对）。~50 为近似值，实际 36 条 | 行数/组数漂移，建议日志改为"~36组" |
| P1 (L132) | persona_analyzer 24+维度（18维雷达+心理侧写+时间线） | 已实现 | services\persona_analyzer.py 257KB；基础 17 维（L24 注释）+ 18-21 新增 4 科学维度（L284/L3145）+ Big Five E/A（L547/L3678）+ 人格障碍倾向维度（L716）+ 可信度/言行一致性（L228/L1528）+ 投入平衡（L246/L1821），合计 24+ 维度输出 | — |
| P2 (L133) | six_layer_persona.py 六层人格结构 | 已实现 | services\six_layer_persona.py 288 行；Layer(str,Enum) L20（6层枚举）；SixLayerProfile 类 L39；add_evidence/confidence_per_layer/pending_layers/writable_to_memory 齐全 | — |
| P3 (L134) | digital_twin.py 1666行，prediction_id闭环/真实confidence/第一人称 | 已实现 | services\digital_twin.py 实测 1844 行（日志称 1666，系增长漂移）；prediction_id 在 L433/442/451/459/1009/1299；第一人称视角 L783-784 "必须是【她】的第一人称视角"、L971-974；confidence_cap 导入 L36，规则兜底 confidence=0.5（L438/447/456，非写死0.6） | 行数已增长至 1844，建议日志更新 |
| P4 (L135) | dual_twin_simulate 双视角 | 已实现 | services\batch7_group1.py:32 `def dual_twin_simulate(partner_view, user_view)` | 函数在 batch 聚合文件中，建议日志补注所在文件 |
| P5 (L136) | twin_sim_pipeline 四阶段状态机 + scenario_generator.py:553 | 已实现 | services\twin_sim_pipeline.py:4 注释"四阶段状态机：life_progression→perception→…"；TwinSimPipeline 类 L263；benchmark\scenario_generator.py:553 为 npc_stance/npc_influence 参数（注：scenario_generator 在 benchmark\ 不在 services\） | 建议日志补注 scenario_generator 路径为 benchmark\ |
| P6 (L137) | user_ability.py 用户自我画像+匹配策略 | 已实现 | services\user_ability.py 25KB；UserAbility 类 L157；6维能力画像（社交/表达/执行/时间/经济/焦虑）L8/L33 | — |
| P7 (L138) | progressive_probe.py DSM对标+难度分级路由 | 已实现 | services\progressive_probe.py 13KB；PsyDI 渐进式人格探测 L2-9；_EVIDENCE_MAP 维度证据 L104；置信度阈值解锁下一阶 L71 | — |
| P8 (L139) | digital_twin 分身校准累计5条回写 SOUL.md | 已实现 | services\digital_twin.py:61 `_FEEDBACK_WRITEBACK_THRESHOLD = 5`；_feedback_writeback_buffer L117；SOUL.md 路径 L122；record_feedback(prediction_id,score,note) L1299 | — |
| S1 (L145) | person_state_snapshot + MultiTarget 多对象隔离 | 已实现 | services\person_state_snapshot.py 212 行；services\batch6_data.py:34 `class MultiTarget` | — |
| S2 (L146) | medal_service 换对象勋章仍在 | 已实现 | services\medal_service.py 814 行；25 个默认勋章 _DEFAULT_MEDALS L32；勋章与任务/好感度里程碑联动 | — |
| S3 (L147) | twin_sim_pipeline 情景模拟练习 | 已实现 | services\twin_sim_pipeline.py（同 P5），TwinSimPipeline.run_turn() L301 | — |
| S4 (L148) | ocr_service.py 366行 RapidOCR本地+ImageGrab/BitBlt | 已实现 | services\ocr_service.py 实测 330 行（日志称 366，漂移）；RapidOCR 懒加载 L31；PIL.ImageGrab 探测 L33/L61；ctypes BitBlt 兜底注释在文件头 | 行数漂移至 330，建议更新 |
| D1 (L154) | chat_importer + ocr_service 多源采集 | 已实现 | services\chat_importer.py 188 行；支持 txt/csv/json（L12-13 注释）；ocr_service.py 配合截图 OCR | — |
| D2 (L155) | wechat_db_decryptor.py 459行 SQLCipher4 PBKDF2 iter=256000 | 已实现 | services\wechat_db_decryptor.py 实测 375 行（日志称 459，漂移）；SQLCIPHER4_KDF_ITER=256000 L34；AES-256-CBC+HMAC-SHA512 L6；wxSQLite3 回退 L9 | 行数漂移至 375，建议更新 |
| D3 (L156) | WeFlow 主方案 ⛔永久搁置 | 状态项 | 日志自标 ⛔，无代码声称，无需对账 | — |
| D4 (L157) | 微信实时监听/内存注入 ⛔永久关闭 | 状态项 | 日志自标 ⛔，无代码声称 | — |
| D5 (L158) | nontext_processing + nontext_analysis zstd解压XML结构化 | 已实现(🟡) | services\nontext_processing.py 22KB；zstd magic 28B52FFD 解压 L13-14；引用/转账/红包/通话 L24-25；services\nontext_analysis.py 6.5KB；NontextAnalysis 类 L36；parsed/partial/failed 聚合 L63 | 日志自标 🟡，与代码一致 |
| D6 (L159) | is_withdrawn 列 + is_revokemsg() 撤回检测 | 已实现 | services\collectors\store.py:14 `def is_revokemsg(content)`；L17 口径说明（sysmsg type=revokemsg）；L110 `is_withdrawn = 1 if is_revokemsg(...)`；与已标记 2 条撤回口径一致 | — |
| D7 (L160) | danjuan_incremental_import.py 单事务+dry-run | 已实现 | scripts\danjuan_incremental_import.py 14KB；--dry-run 实测 L35-48；延迟解密导入 L111（注：在 scripts\ 不在 services\） | 建议日志补注路径 scripts\ |
| D8 (L161) | BackgroundScheduler + Tray 常驻后台 | 已实现 | app\background_scheduler.py 24KB；BackgroundScheduler(QObject) L18；BackgroundUpdater 类 L38；app\tray.py；TrayManager(QObject) L15；QSystemTrayIcon L38 | — |
| D9 (L162) | web_search_service 自动爬取+每小时投喂 | 已实现 | services\web_search_service.py 20KB；SearchResult L63；should_autofill L110；联网搜索+知识库投喂 | — |
| D10 (L163) | WebSearchAutoFill 知识不足自动补全 | 已实现 | services\web_search_service.py:3 文件头"WebSearchAutoFill"；should_autofill(n_results, threshold) L110；<2条触发免费AI搜索 | — |
| D11 (L164) | safety_filter 信息蒸馏铁律 | 已实现 | services\safety_filter.py（同 Q4），剔除极端对立/卖课/PUA | — |
| D12 (L165) | memory_service.py 1191行 四层记忆+遗忘衰减 | 已实现 | services\memory_service.py 实测 1191 行（精确匹配）；summary/vector/world_info/authors_note 四层+遗忘衰减 | — |
| D13 (L166) | rag_service.py 1077行 FTS5+Chroma双引擎 | 已实现 | services\rag_service.py 实测 1077 行（精确匹配）；FTS5+Chroma，all-MiniLM-L6-v2 ONNX，权重 0.6/0.4 | — |
| D14 (L167) | memory_gate.py 记忆闸门去噪 | 已实现 | services\memory_gate.py 302 行；R3.3-34 记忆闸门 L3；confidence<0.3 不写入 L13；AcceptedItem L73；memory_gate_rejected.log | — |
| D15 (L168) | 眼镜终端视觉层 🟡未落地 | 状态项 | 日志自标 🟡，无代码声称 | — |
| D16 (L169) | 多端协同分布式 ⬜无手机端 | 状态项 | 日志自标 ⬜，无代码声称 | — |
| D17 (L170) | wechat_oneclick.py 106KB + wechat_export_widget.py 88KB | 已实现 | services\wechat_oneclick.py 106629 字节≈104KB（日志称106KB）；app\widgets\wechat_export_widget.py 88478 字节≈86KB（日志称88KB）；8路线阶梯回退 | 字节数基本吻合 |
| D18 (L171) | extract_key_auto(db_path) 微信密钥阶梯提取 | 已实现 | services\wechat_key_extractor.py:496 `def extract_key_auto(db_path)`；L766 导出；同时在 services\wechat_oneclick.py、services\collectors\pc\p2_memory_key.py、app\service_facade.py 中引用 | — |
| T1 (L176) | 代聊 3条回复→选→自动复制（auto_send=false 半自动） | 已实现 | services\config_service.py:61 `"auto_send": False`（reply 配置块）；services\twin_sim_pipeline.py:544 auto_send=False；services\collectors\pc\p7_auto_vision.py:9 "发送永远手动" | — |
| T2 (L177) | script_library.py 653行 话术场景化 | 已实现 | services\script_library.py 实测 653 行（精确匹配） | — |
| T3 (L178) | style_learner.py 492行 句长/语气词/口头禅/标点 11标签 | 已实现 | services\style_learner.py 实测 413 行（日志称 492，漂移）；口头禅 L126；语气词 L107；句尾字 L116；标点密度 L144；风格标签 L243 | 行数漂移至 413，建议更新 |
| T4 (L179) | output_normalizer.py E22统一润色 | 已实现 | services\output_normalizer.py 10KB；normalize_output() L8；E22 统一润色注释 L25；_strip_preamble/_normalize_numbers/_control_length | — |
| T5 (L180) | refusal_downgrade + confidence 不写死0.6 | 已实现 | services\digital_twin.py:36 confidence_cap 导入；L38-40 _cap_confidence 钳制 0-1；规则兜底 confidence=0.5（非0.6）；refusal_downgrade 同时存在于 services\refusal_downgrade.py（独立模块 11KB）、safety_filter.py、task_engine.py | 发现独立模块 refusal_downgrade.py 未在日志单点登记（见遗漏候选） |
| T6 (L181) | financial_analyzer.py 财务代价比例公式 | 已实现 | services\financial_analyzer.py 27KB；FinancialAnalyzer 类 L15；check_demand_feasibility() L213；占比计算 L250 `占比{ratio*100:.0f}%`；除零保护 L240 | — |
| T7 (L182) | 深度攻略与教程生成 | 已实现 | services\tutorial_engine.py 存在；TutorialEngine 类 L31；深度攻略生成/分步教程/攻略库检索 L32；auto_strategy_pipeline.py:70-77 调用 TutorialEngine | — |
| T8 (L183) | 非线性攻略/话术库个性化 | 已实现 | services\batch6_personalize.py:2 文件头"非线性攻略风格"；L34 "# ============ 11. 非线性攻略风格 ============"；services\relation_metrics.py:45-46 Gottman 非线性联立方程模型 | — |
| T9 (L184) | ABLearning A/B回复学习 | 已实现 | services\batch6_data.py:52 `class ABLearning`；app\service_facade.py 引用 | — |
| T10 (L185) | profile_optimizer 个人资料优化助手 | 已实现 | services\batch6_personalize.py:55 `def profile_optimizer(profile_text, partner_pref)`；app\widgets\profile_optimize_card.py 9.5KB UI 卡片 | — |
| T11 (L186) | ReplySuggestionBuilder + streaming_reply 语义七要素→3候选→人审 | 已实现 | services\task_engine.py:2654 `class ReplySuggestionBuilder`；app\widgets\streaming_reply.py 3.2KB 存在 | — |
| U1 (L192) | 四档窗口系统（大窗/中窗/悬浮） | 已实现 | app\widgets\four_windows.py 2.6KB；文件头"四档窗口框架（UI层）：主窗口已有，这里做悬浮球/overlay/HOP2小窗基础框架"；app\window_manager.py 15KB | — |
| U2 (L193) | main_window 9导航页 | 已实现 | app\widgets\main_window.py:401 nav_items 列表实测 9 项：聊天分析/情感咨询/人物档案/英雄墙/勋章墙/日历备忘/NPC关系图/任务列表/数字分身 | — |
| U3 (L194) | ThemeManager + streaming_reply.py 三配色+气泡+打字机 | 已实现 | services\batch9_ui.py:14 `class ThemeManager`；app\widgets\streaming_reply.py 存在；app\service_facade.py 引用 ThemeManager | — |
| U4 (L195) | onboarding.py 新手引导6步 | **缺口** | onboarding.py 在当前 app\ 下不存在（仅 backups\code-v2.2-webengine-20261005-202941\app\onboarding.py 5.6KB 旧版残留）。app\service_facade.py:4915 `complete_onboarding()`、L4907 `is_first_run()` 仅为状态管理 API，无 6 步向导 UI 组件。WebEngine→QWidget 重写时向导 UI 疑似被移除未补回 | 需重建 onboarding 6步向导 UI（QWidget 版），或在日志标注降级为状态标记 |
| U5 (L196) | 启动逻辑：打开→大窗；关主窗→桌宠 | 已实现 | app\pet_launcher.py 14KB；Electron 桌宠进程拉起器 L2；生命周期托管 PID 记录 L9；主程序退出 taskkill /T /F L10；data/pet_shared.json 共享配置 L16 | — |
| U6 (L197) | main_window.py 89.5KB 左导航右任务 | 已实现 | app\widgets\main_window.py 实测 93297 字节≈91KB（日志称89.5KB，漂移）；_build_nav_bar() L389 左导航 | 字节数基本吻合 |
| U7 (L198) | cycle_service.py AI整理喜恶+生理周期日历 | 已实现 | services\cycle_service.py 18KB；CycleService 类 L16；女性周期 CYCLE_PHASES L20；男性情绪周期 MALE_CYCLE_PHASES L56（"大姨夫"） | — |
| U8 (L199) | settings_dialog.py 62KB 设置中心8 Tab | 已实现 | app\widgets\settings_dialog.py 实测 63466 字节≈62KB（精确吻合）；1127 行 | — |
| U9 (L200) | facade auto_detect_gender(pid) 角色性别自动切视角 | 已实现 | app\service_facade.py:5560 `def auto_detect_gender(self, person_id)`；L5593 异常日志；app\widgets\common\crisis_gender_panel.py 联动；detect_gender 在 services\batch7_group3.py | — |
| U10 (L201) | stats_service.py 679行 数据统计页 | 已实现 | services\stats_service.py 实测 679 行（精确匹配） | — |
| U11 (L202) | dynamic_background.py 动效背景 🟡 | 已实现(🟡) | app\dynamic_background.py 6.4KB/132行；DynamicBackground(QWidget) 类 L28；粒子动画 particle_count=40 L40；set_enabled 退化纯色 L64 | 日志自标 🟡，与代码一致（存在但未全面接线） |
| U12 (L203) | immersive_mode.py 36KB 沉浸式语音桌面 | 已实现 | app\widgets\immersive_mode.py 实测 36859 字节≈36KB（精确吻合）；764 行 | — |
| U13 (L204) | service_facade.py 5035行 聚合143 services | 已实现 | app\service_facade.py 实测 5069 行（日志称5035，漂移）；services\ 顶层 .py 实测 147 个（日志称143，漂移）；facade 通过 __init__(services:dict) L70 注入；app\application.py:108 实例化；self.services[xxx]= 注册 52 处 + register_all_methods 批量 | 行数/服务数漂移，建议日志更新为 5069行/147模块 |
| U14 (L205) | shortcuts.py + tray.py 全局快捷键+系统托盘 | 已实现 | app\shortcuts.py 7.8KB 存在；app\tray.py 6.1KB 存在；TrayManager L15 | — |
| U15 (L206) | ThemeManager 主题/字体实时切换 | 已实现 | services\batch9_ui.py:14 ThemeManager（同 U3） | — |
| U16 (L207) | diagnostic_report.py 1051行 诊断报告PDF/HTML | 已实现 | services\diagnostic_report.py 实测 1051 行（精确匹配）；58KB；18节规则引擎+Wilson 95%CI+eid证据锚定 | — |

## 分片B 日志遗漏候选（代码存在但 1.3-1.8 未登记）

以下模块在 services\ 下真实存在且功能显著，但在分片B范围（1.3-1.8）的日志表格中未被单点登记。建议补登到对应章节或统一说明。

- **services\adversarial_engine.py**（25KB）：模拟对抗引擎四步（日志 C31 第八章有提，但 1.3-1.8 话术/咨询章节未登记）→ 建议补登 T 系列或 C 系列交叉引用
- **services\refusal_downgrade.py**（11.9KB）：独立的拒绝降级模块（T5 仅在 digital_twin/safety_filter 中提及概念，未登记此独立文件）→ 建议补登 T5 证据列
- **services\calibration_runner.py**（33.8KB）：校准数据回灌画像执行器（P8 提到校准回写 SOUL.md，但未登记此执行器）→ 建议补登 P8 证据列
- **services\strategy_advisor.py**（83.7KB）：策略顾问主模块（consult_engine 依赖注入 strategy_advisor，但 1.3 咨询章节未登记）→ 建议补登 Q1/Q2 证据列
- **services\analysis_orchestrator.py**（57.8KB）：分析编排器（auto-analyze 后台分析主入口）→ 建议补登 D8 或新增分析章节
- **services\deception_detector.py**（72.5KB）：欺骗检测 → 建议补登 P 系列或安全章节
- **services\psychology_laws.py**（131KB）：心理学定律库（体量巨大，P1/P2 未引用登记）→ 建议补登 P1 证据列
- **services\relation_metrics.py**（44.9KB）：关系度量（Gottman 非线性模型，T8 仅一笔带过）→ 建议补登 T8 证据列
- **services\commitment_model.py / commitment_tracker.py**（19.5KB/19.6KB）：承诺模型与追踪 → 建议补登 P 系列
- **services\suspicion_chain.py**（43.4KB）：怀疑链分析 → 建议补登 P 系列
- **services\no_reply_detector.py**（42.8KB）：不回复检测 → 建议补登 D8 或 T 系列
- **services\manipulation_coach.py**（21.5KB）：操控识别教练 → 建议补登 P 或安全章节
- **services\wechat_key_controller.py**（79KB）：微信密钥控制器（D18 仅登记 extract_key_auto 函数，未登记此控制器）→ 建议补登 D18 证据列
- **services\wechat_auto_importer.py**（14.5KB）：微信自动导入器（D17 一键导入配套，未登记）→ 建议补登 D17 证据列
- **services\wechat_db_reader.py**（31.3KB）：微信库读取器（D2/D17 配套读取层）→ 建议补登
- **services\voice_pipeline.py**（43.4KB）：语音管线（U12 沉浸式语音配套，未登记）→ 建议补登 U12 证据列
- **services\digital_human.py / realtime_digital_human.py**（3.7KB/5.9KB）：数字人实时模块 → 建议补登 P3 或新增数字人章节
- **services\training_engine.py**（38.3KB）：训练引擎（S 游戏化成长配套，未登记）→ 建议补登 S2
- **services\feedback_service.py**（14KB）：反馈服务（P8 校准反馈配套）→ 建议补登 P8
- **services\mood_service.py**（18.9KB）：情绪服务（U9 性别检测配套情绪检测 auto_detect_and_set）→ 建议补登
- **services\event_bus.py**（5.6KB）：事件总线（C29 有登记，1.3-1.8 未交叉引用）→ 建议交叉引用
- **services\pet_animator.py**（8.8KB）：桌宠动画器（U5 桌宠配套）→ 建议补登 U5
- **services\portrait_generator.py / portrait_service.py**（11KB/19KB）：画像生成 → 建议补登 P1
- **services\proactive_outreach.py**（6.9KB）：主动破冰 → 建议补登 T 系列
- **services\six_dim_strategy.py**（22.8KB）：六维策略 → 建议补登 P6 或 T 系列
- **services\aita_diagnosis.py**（9.1KB）：AITA 诊断 → 建议补登咨询章节
- **services\relationship_graph.py**（25.6KB）：关系图谱（U2 导航有"NPC关系图"页但未登记此服务）→ 建议补登 U2
- **services\plugin_service.py**（30.9KB）：插件服务 → 建议补登架构章节
- **services\review_loop.py**（16.9KB）：复盘闭环 → 建议补登 D8 或 T 系列
- **services\prototype_outreach.py / smart_turn.py**：主动破冰/智能回合 → 建议补登 T 系列
- **services\loss_aversion.py / decision_contract.py / interaction_rhythm.py / superstition_playalong.py / combination_playbook.py / baseline_surprise.py / level_clearing.py / pattern_library.py / milestone_task_templates.py / difficulty_router.py / fault_router.py / startup_probe.py / backup_service.py / auth_helper.py / browser_ai_hub.py / local_ai_scanner.py / local_model_manager.py / model_version_manager.py / free_model_router.py / free_router_kernel.py / free_channel_catalog.py / free_key_channels.py / llm_providers.py / proxy_service.py / hf_ssh_channel.py / data_pool.py / training_data_collector.py / character_file_renderer.py / consensus_signal.py / dual_track.py / edge_tts_service.py / local_statistical_fallback.py / psych_catalog.py / wechat_realtime_monitor.py / wechat_cache_reader.py / wechat_config_parser.py / wechat_system_reader.py / wechat_mobile_reader.py / wechat_advanced_reader.py / action_panel.py / direction_compass.py / personality_strategy.py / pressure_attribution.py / chinese_eot.py**：各为中小型支撑模块，建议在日志附录统一列目录索引
