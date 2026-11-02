# 分片A 代码双向对账结果

> 对账时间：2026-10-28
> 范围：日志 1.1 游戏系统 G1-G14（L64-81）+ 1.2 聊天分析 C1-C31（L83-117）
> 搜索范围：`services\*.py`（第一方顶层）+ `services\bridges\` `services\collectors\` `services\evidence_engine\` + `app\**\*.py`
> 排除：node_modules / .venv / dist / _archive / isolated / *.bak / backups / __pycache__ / vendor

## 分片A 对账结果（共 45 项）

| 日志位置 | 声称(摘要) | 结论 | 证据(文件:函数:行号) | 建议 |
|---|---|---|---|---|
| G1 L68 | 11级闯关，未到阶段不能跳步 | 已实现 | services\level_clearing.py:11级_LEVEL_GATES字典 L12-24; level_clear_status() L33; stage_to_11 复用自 batch7_group1 | — |
| G2 L69 | 18维加权好感, trust=15最高, 单日±10上限, 沉默7天向50回归0.5% | 已实现 | services\affection_engine.py: L13"维度保持18维"; L61 trust=15; L41"单日单维±10上限"; L113-114 高分维度每天向50回归0.5% | — |
| G3 L70 | 三类任务: 主线+阶段+限时; 奖励源自现实承诺 | 已实现 | services\task_engine.py(2333行, 日志标2151行已过时); services\commitment_model.py(405行) | 行号需更新为2333 |
| G4 L71 | 7类关键事件检测触发±20~50好感跳跃 | 已实现 | services\event_bus.py(107行); services\affection_engine.py: add_bonus() L1489 | — |
| G5 L72 | 勋章墙25枚分5类+立绘图鉴; 永久成长记录 | 已实现 | services\medal_service.py(814行); _DEFAULT_MEDALS L28共25枚; 5类=新手/关系/社交/任务/特殊 | — |
| G6 L73 | 英雄立绘墙 | 已实现 | services\portrait_service.py(385/441行); portrait_generator.py(254行)配套 | — |
| G7 L74 | 5档反馈驱动进度(对/错/存疑)+随机波动 | 已实现(档数有偏差) | services\feedback_service.py: feedback_records表 L17; right/wrong/doubt三值 L55-57; judgment_type含compass/strategy/task/emotion四类 | 日志"5档"与代码3反馈值+4判断类型不完全对应, 建议核实口径 |
| G8 L75 | 密钥链式工作流: 完成当前步→输出密钥→解锁下一步 | 已实现 | services\task_engine.py: L161 reasoner(AffectionReasoner)注入; 各任务步 complete_keywords 即"密钥" L108-128 | — |
| G9 L76 | XP+Streak系统 | 已实现 | services\batch6_growth.py: XPStreak类 L72 (login/add/unlocked三方法) | — |
| G10 L77 | 倒刺陷阱规则: 每个动作必须写退路(数字诚实规范) | 已实现(规范级) | services\confidence_cap.py L215"禁用的确定性措辞"; services\consult_engine.py L524"数字诚实"条款; services\direction_compass.py L102 confidence_cap封顶 | 无独立模块, 以规范散布于多处, 建议日志注明"规范级" |
| G11 L78 | onboarding.py 新手引导6步 | 已实现-文件名需更正 | onboarding.py 仅存在于 backups\code-v2.2-webengine-20261005-202941\app\(旧版); 当前"引导闭环六步: 目的→任务→教程→执行→反馈→推进"在 services\task_engine.py L4 | 日志引用的 onboarding.py 文件名已失效, 建议更正为 task_engine.py 引导闭环 |
| G12 L79 | boost_glide_planner.py 681行(SMDP+CMDP+MORL+POMDP+HTN五合一) | 已实现(只读验证) | services\boost_glide_planner.py(684行, 日志标681行略过时) | 行号681→684, 可更新 |
| G13 L80 | crisis_gender_panel.py + facade auto_detect_gender | 已实现 | app\widgets\common\crisis_gender_panel.py(127行); SHA1=A89EECB4038F74A3635CB277BF76373619E0D2B1 (与日志 A89EECB4...0D2B1 完全匹配) | — |
| G14 L81 | TimelineWidget main_window.py:709 | 已实现-行号需更正 | app\widgets\main_window.py: import L27; 实例化 L710(self._timeline_widget = TimelineWidget()) | 日志行号709→710, 可更新 |
| C1 L87 | ReplySuggestionBuilder task_engine.py:2615-2660 | 已实现-行号需更正 | services\task_engine.py: ReplySuggestionBuilder类 L2654 | 行号范围2615-2660→2654起, 可更新 |
| C2 L88 | strategy_advisor.py 1275行(6矩阵+8层叠加) | 已实现 | services\strategy_advisor.py(1275行首测, 实测1376行已扩展); 文件存在 | 行号1275→1376, 可更新 |
| C3 L89 | AnalysisOutputCard 单轮分析悬浮卡 | 已实现(🟡) | app\widgets\analysis_output_card.py(185行) | 保持🟡状态 |
| C4 L90 | emotion_analyzer + relation_metrics (Gottman 5:1) | 已实现 | services\emotion_analyzer.py(564行); services\relation_metrics.py(868行) | — |
| C5 L91 | personality_strategy 主观滤镜vs客观事实分离 | 已实现 | services\personality_strategy.py 存在 | — |
| C6 L92 | analysis_orchestrator.py 960行(10场景→模块矩阵→3s超时) | 已实现 | services\analysis_orchestrator.py(960行) | — |
| C7 L93 | direction_compass.py 三重闸门+漂移检测+结局倒推 | 已实现 | services\direction_compass.py(557行) | — |
| C8 L94 | direction_compass north_star + consensus_signal.py | 已实现 | services\direction_compass.py; services\consensus_signal.py(278行) | — |
| C9 L95 | consensus_signal.py 评估集v2校准 Precision=1.0/Recall=0.812 | 已实现(模块存在; 评估集文件缺失见C22) | services\consensus_signal.py(278行) | 校准数值无法独立验证(评估集文件缺失) |
| C10 L96 | affection_engine loyalty 独立日限8/衰减0.012 | 已实现 | services\affection_engine.py: LOYALTY_DAILY_CAP=8.0 L127; LOYALTY_DECAY_RATIO=0.012 L130; loyalty独立键 L124-125 | — |
| C11 L97 | safety_filter.py ~50组敏感词+6类操纵红线 | 已实现 | services\safety_filter.py(355行) | — |
| C12 L98 | persona_analyzer.py 4032行(三层校准+7信号双向校准) | 已实现 | services\persona_analyzer.py(实测4478行, 日志标4032行已过时) | 行号4032→4478, 可更新 |
| C13 L99 | progressive_probe.py PsyDI 3阶状态机 | 已实现 | services\progressive_probe.py(196/227行) | — |
| C14 L100 | suspicion_chain.py 683行 Δ×(1+S/100)^1.5 半衰期180天 | 已实现 | services\suspicion_chain.py(683行首测, 实测741行) | 行号683→741, 可更新 |
| C15 L101 | deception_detector.py 1261行 CUSUM第六维 | 已实现 | services\deception_detector.py(1290行, 日志标1261行略过时) | 行号1261→1290, 可更新 |
| C16 L102 | scam_patterns.py 六种杀猪盘模式+时序链 | 已实现 | services\scam_patterns.py(346/382行) | — |
| C17 L103 | superstition_playalong.py 识别→接住→顺势引导 | 已实现 | services\superstition_playalong.py(202/225行) | — |
| C18 L104 | aita_diagnosis.py AIta关系卡点诊断 | 已实现 | services\aita_diagnosis.py(164行) | — |
| C19 L105 | relationship_graph_widget.py Fruchterman-Reingold力导向 | 已实现 | app\widgets\common\relationship_graph_widget.py(251行); 后端 services\relationship_graph.py(551行)配套 | — |
| C20 L106 | baseline_surprise.py 基线意外度(香农信息量) | 已实现 | services\baseline_surprise.py(110行) | — |
| C21 L107 | proactive_outreach.py 四类建议+门控(静默0-7点/冷却24h/基线偏移) | 已实现 | services\proactive_outreach.py(83/98行) | — |
| C22 L108 | 评估集_v2.md/.json 52条真实事件 | 缺口 | 全项目递归搜索"评估集_v2*"无结果; 仅找到 docs\交接与需求\_stage3_评估167812_section.md(格式不同) 及 docs\_deepdig_parts\ 下第三方 ADJUDICATOR_EVAL 系列(非本项目评估集) | 评估集v2文件可能已被移动/删除/改名; 建议确认是否在其他分支或未提交 |
| C23 L109 | review_loop.py 预测落库→实际结算→Wilson 95%校准 | 已实现 | services\review_loop.py(327/362行) | — |
| C24 L110 | HTNPlanner task_engine.py:2490-2550 | 已实现-行号需更正 | services\task_engine.py: HTNPlanner类 L2514 | 行号2490-2550→2514起, 可更新 |
| C25 L111 | DynamicReplanner task_engine.py:2555-2610 | 已实现-行号需更正 | services\task_engine.py: DynamicReplanner类 L2580 | 行号2555-2610→2580起, 可更新 |
| C26 L112 | data_pool.py SCHEMA:25/write:50/read:106/reset_audit:125 | 已实现(行号精确匹配) | services\data_pool.py: SCHEMA L25; write() L50; read() L106; reset_audit() L125 | — |
| C27 L113 | relationship_complexity.py 恋爱现实复杂度盲区 | 已实现 | services\relationship_complexity.py(518/581行) | — |
| C28 L114 | R3.3-81 指标函数化(650行实质) | 已实现 | services\affection_reasoning.py(分析→delta推理层); services\affection_engine.py L350 注释"R3.3-81: 分析→delta推理层"; services\task_engine.py L161 reasoner注入 | — |
| C29 L115 | event_bus.py 12事件+深度限制3+单轮去重 + BridgeBus | 已实现 | services\event_bus.py: 12事件常量 L26-37; DEFAULT_MAX_DEPTH=3 L46; 单轮去重_fired_this_pass L77/113; BridgeBus在 services\bridges\bus.py L25 (非event_bus.py内) | BridgeBus独立于event_bus.py, 日志表述可更精确 |
| C30 L116 | 吵架模块: 记录原因+解决方案+不翻旧账 + 情绪银行 | 部分已实现 | "情绪银行"=emotional_bank: services\persona_analyzer.py L2271 _analyze_emotional_bank() L256; "吵架修复"无独立模块(仅散布于 batch8_harness.py L26 "吵架修复"场景标签, batch6_tasks.py L59 repair_task字段) | 无独立"吵架修复"模块文件; 情绪银行功能存在但与"吵架修复"是两个独立功能点, 建议拆分登记 |
| C31 L117 | adversarial_engine.py SHA1 5E56E5EB... | 已实现 | services\adversarial_engine.py(388行); SHA1=5E56E5EB1302687E...(与日志前缀完全匹配) | — |

## 统计汇总

- **总项数**: 45 (G1-G14 = 14项, C1-C31 = 31项)
- **已实现**: 41项 (含"已实现-文件名需更正"4项: G11/G14/C1/C24/C25; 含"部分已实现"1项: C30)
- **缺口**: 1项
  - **C22** 评估集_v2.md/.json — 全项目递归搜索无此文件, 52条真实事件评估集缺失
- **已实现但行号/文件名需更正**: 5项
  - G11: onboarding.py → task_engine.py 引导闭环六步
  - G14: main_window.py:709 → L710
  - C1: ReplySuggestionBuilder task_engine.py:2615-2660 → L2654
  - C24: HTNPlanner :2490-2550 → L2514
  - C25: DynamicReplanner :2555-2610 → L2580
- **部分已实现**: 1项
  - C30: 情绪银行(emotional_bank)存在于persona_analyzer; 吵架修复无独立模块

## 分片A 日志遗漏候选

以下为 services\ 下第一方业务模块, 在 G1-G14 / C1-C31 中未登记, 建议补登:

- **services\affection_reasoning.py** — R3.3-81 核心推理层(分析→delta), 替代关键词机械打分; 建议补登至 C28 或独立条目
- **services\confidence_cap.py** — 数字诚实规范执行层(确定性措辞封顶); 与 G10 倒刺陷阱/数字诚实直接相关, 建议补登 G10
- **services\person_state_snapshot.py** (238行) — 人物状态快照中心池; 建议补登至基础设施/数据层章节
- **services\relationship_graph.py** (551行) — 关系图后端引擎(配合 C19 widget); 建议补登 C19
- **services\psychology_laws.py** (1785行) — 心理学定律库(含 emotional_bank_account L633); 体量大, 建议独立条目
- **services\six_dim_strategy.py** (505行) — 六维策略模块; 建议补登至策略类章节
- **services\six_layer_persona.py** (315行) — 六层画像(配合 C12 persona_analyzer); 建议补登 C12
- **services\tutorial_engine.py** (639行) — 攻略引擎/分步教程展开; 与 G11 引导闭环功能相关, 建议补登
- **services\twin_sim_pipeline.py** (643行) — 数字孪生模拟管线; 建议独立条目
- **services\stress_attribution.py** (452行) — 压力归因模块; 建议补登
- **services\rag_service.py** (1185行) — RAG知识检索服务; 建议补登
- **services\script_library.py** (716行) — 话术库; 建议补登
- **services\style_learner.py** (459行) — 风格学习; 建议补登
- **services\training_engine.py** (793行) — 训练引擎; 建议补登
- **services\evidence_engine\** (8个py文件) — 证据引擎子系统; 建议补登
- **services\bridges\** (18个py文件) — BridgeBus桥接子系统(含complexity_publisher/events等); C29仅提BridgeBus, 整个bridges子系统未展开登记
- **services\collectors\** (36个py文件) — 采集器集合子系统; 建议补登
