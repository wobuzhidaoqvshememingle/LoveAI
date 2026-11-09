# LoveAI 需求日志 · 融会贯通权威版

> **版本**：v2026-10-30 五轮整编（需求日志去重/冲突裁定/状态对账版）
> **重写原因**：旧两份日志（全量合并.md 121KB / 合并改写版.md 99KB）为历史逐轮堆叠产物，存在同一需求双编号（R3.3-XX 与 REQ-XXX）、同需求多状态口径、真冲突 6+ 处、主线被核对表埋没。首轮重写：**按功能域组织、每条需求一个编号一个状态、冲突全部给出裁定**。二轮整编（2026-10-26）：**融入智能外置架构讨论成果——模型只当调度员、回复由知识库输出、模型能力边界校准、蒸馏数据配方路线、跨领域新借鉴（缓存/双系统/认知卸载/检索练习）**。三轮整编（2026-10-26）：**用户 2026-10-26 拍板两大主线——①自研模型继续训练（3.4.2 第二轮续训 10000 步→20000 开跑）②Qwen 蒸馏量化专精（L2' 新方向，_do_real_lora 死路径改造为蒸馏量化通道，见 1.12 新路线）**。四轮整编（2026-10-30）：**回复模块整合完成——整合版策略推荐器（从结局倒推+诊断背后目的+三重闸门）已接入主流程，慢变量/快变量区分、用户历史权重、聊天记录自动整理器全部落地；语音闭环（ASR+TTS+情绪识别）、多模型竞速、实时反馈等新方向已登记（C35-C41）**。**五轮整编（2026-10-30）**：**全量 1036 行通读 + 代码实锤对账（抽查 30+ 条✅逐条打开 services/*.py 验证）：去重合并 2 条（G11↔U4 新手引导、C30↔硬需求#17 吵架模块）/冲突裁定 3 处（C31"四步"→"五步"统一、G11✅→🟡 与 U4 对齐、硬需求#17🟡→✅ 与 C30 对齐）/路径修正 2 处（main_window.py 实际在 app\widgets\）/补登缺口 5 条（C42-C46 灵魂工程+对账遗漏）**。详细整理报告见 `docs\需求日志整理报告_20261030.md`。全部以本版为准。
> **正本地位**：本文件为唯一权威需求日志。旧两份（全量合并.md / 合并改写版.md）转为历史归档，**不再作为维护对象**；此后所有需求变更只写本文件（按"机制"节三文件备份流程）。
> **存放位置**：正本位于 **F:\LoveAI_Portable\LoveAI-v2\docs\交接与需求\**（便携版唯一正本）。**操作规范：LoveAI 工程一律在 F 盘操作，C 盘禁止存放/操作工程文件**（用户 2026-10-26 明确要求）。
> **核对规则**：✅代码实锤落地且有测试/接线 / 🟡部分落地（有代码无接线或 stub）/ ⬜未实现 / ⛔暂缓 / 🚧进行中 / ⏳待修复。

---

## 〇·〇、核心硬需求（用户原话 · 最高权威 · 不自行扭曲）

> 来源：`docs\需求日志.md`（v4.0 头部 20 条）——2026-10-28 需求收敛已并入本版（先备份 .bak_需求收敛_20261028 再合并，SHA256 逐位一致）。**此后 20 条硬需求以本表为唯一权威；`docs\需求日志.md` 降级为历史归档，不再作为执行依据。**
> 状态口径：✅=已实现有代码实锤（落点见各模块表）/ 🟡=有出入待处理（按 2026-10-28 对账缺口标注）。

| # | 硬需求（用户原话，不扭曲） | 状态 | 落点/对账结论 |
|---|---|---|---|
| 1 | 独立 Windows exe，双击运行，不依赖豆包客户端，填入兼容 OpenAI 接口的 API Key 即可使用 | ✅ | B13 便携/安装双模式 |
| 2 | 两个核心功能严格分流：①聊天记录分析模式（实时性/连续性/因时制宜给建议+逐字话术）②纯情感咨询模式（无记录直接接诊） | ✅ | Q1/Q2 + C 系列 |
| 3 | 聊天记录导入方式全部支持：自动扫屏/录屏识屏、文件一次性导入、聊天截图上传、实时更新、口头补充 | ✅ | D1/D2/D17/D18 + ocr_service S4 |
| 4 | 好感度评分：有记录优先互动频率/谁主动/回复速度打分，无记录多维综合；波动非固定；Galgame 关卡机制未到阶段绝不跳步 | ✅ | G1/G2（18维加权，单日±10，沉默7天回归0.5%） |
| 5 | 自动学习用户说话风格/表达方式，贴合语气，不用书面词，不写 AI 腔 | ✅ | T3 style_learner（11标签注入） |
| 6 | 每个建议必须附概率预判：明确不同结果、发生概率、对应应对方式 | ✅ | C2 strategy_advisor + C23 review_loop（Wilson 95% 校准） |
| 7 | 账单/消费记录分析：按"付出占自身可承受能力比例"判断真心，不看绝对金额 | ✅ | T6 financial_analyzer |
| 8 | 自动识别对方每句话情绪状态，标注情绪变化曲线 | ✅ | C4 emotion_analyzer + relation_metrics（Gottman 5:1） |
| 9 | 自动扩仓知识库：新场景自动联网检索补充；信息蒸馏剔除男拳女拳/卖课/PUA/过时经验 | ✅ | D9/D10/D11（<2条触发自动补全） |
| 10 | 敏感词自动实时替换，防止平台拦截/撤回 | ✅ | Q4 safety_filter（~36组映射，实测量） |
| 11 | 用户反馈的有效经验自动沉淀回本地知识库，下次直接调用 | ✅ | D12/D13 + 复盘回流（review_loop） |
| 12 | 倒刺陷阱规则：每个教用户做的动作必须写好退路（体面撤回/不尴尬/不被拉黑），不写死教程 | ✅ | G10（confidence_cap/consult_engine 数字诚实条款，规范级无独立模块） |
| 13 | 先写完整操作教程，最后才提注意事项；绝不劝退、绝不教放弃 | ✅ | G11 onboarding 新手引导 6 步（U4 已建未接线：app\widgets\onboarding.py 7985B，2026-10-31 重建完成，待接主窗口启动流程） |
| 14 | 自动区分主观滤镜与客观事实，不把用户猜测当结论，不脑补 | ✅ | C5 personality_strategy |
| 15 | 所有程序文件、备份、数据全部存 D 盘，不占用 C 盘系统盘 | 🟡 | **口径变更：2026-10-26 用户拍板 F 盘便携版唯一正本**（本文件头已注明）；C 盘禁令仍然有效（10-28 已处置 C:\LoveAI_models 违规镜像） |
| 16 | 修改文件前整个文件夹全量备份到 backups/full-时间戳/，根存只读，改坏可整体回滚 | ✅ | 机制九·1（三文件备份流程，本库已落实） |
| 17 | 吵架模块：记录每次吵架原因与解决方案，下次自动提醒别翻旧账，共同解决问题不争输赢 | ✅ | C30 fight_record_service.py（10715B，吵架原因/解决方案落库 data/fight_records.json + 2字词组重合度≥0.25 判同症复发提醒；情绪银行 emotion_bank 已落地）。**五轮整编对账：原🟡"无独立模块"口径已过时，随 fight_record_service 补建升级为✅** |
| 18 | 记忆分层缓存：关键词标签做目录索引，特殊重要事件才存完整原文；本地 memory_cache 不上云 | ✅ | D12/D13（SillyTavern 四层 + 遗忘衰减） |
| 19 | 手段中立：心理学内容全收录只做原理研究和识别防御，绝不教长期伤害性、违法害人的落地教程 | ✅ | C11 safety_filter 6类操纵红线 + 各检测模块（识别防御向） |
| 20 | 本地 skill 为绝对主体：恋爱军师/情圣/情感写作工坊/亲密关系咨询四个本地 skill 是核心，开源模块只做工具层补充 | 🟡 | B9 口径偏弱：skills\ 目录实测仅 4 项（恋爱婚姻/conflict_repair.md/invitation.md/skill_list.json），"绝对主体"与目录规模不符，待补登或改口径 |

---

## 〇、产品定位与两条主线（先读这里）

**产品**：地球online恋爱小游戏。现实就是游戏，恋爱是玩法线。
**外在｜恋爱游戏**：把一段关系做成可玩的游戏——好感度、任务、勋章、桌宠、结算。看得见的那层。
**内核｜模拟对抗预判引擎**：看不见的那层，一轮跑五步：
1. **建模**——每个对象一套"双人模型"（我 × 该对象）；内部两层：个体层（每人一份画像，不重复维护）＋ 关系层（历史／雷区／话术偏好／脚本）。
2. **载入状态**——当下事件 ＋ 长期事件与回复，按相关性加载（连着过去就带记忆，不连着只按画像跑）。
3. **挂动作集**——任务 ＋ N 条候选话术；N 条在回复时刻实时产出。
4. **对抗推演**——双方在模型里对打。
5. **输出四项**——①推演方向 ②分析 ③执行的操作 ④概率。

之后：选一条发出 → 对方回复自动同步进模型（实时同步）→ 立刻跑下一轮。
**派生①｜引导线**：教练式，把预判翻成"这一步该做什么"（正常追、正常推进）。
**派生②｜反制线**：对抗式，识别并反制对方套路／回避／操控（隐藏彩蛋，见"双轨情感"节）。
**挽回线**：不是第三条线，是引导线/反制线各自内部的子模块（引导线=温和修复；反制线=手段拉回）。

**状态**：外在 ✅已落地；内核模拟对抗引擎 ✅**已实现**（2026-10-27 通宵真落地：adversarial_engine.py 五步引擎，见第八章 8.1①与"待办"节）。

---

## 〇·一、智能外置架构原则（本版新增 · 最高优先级架构总纲）

> 来源：需求日志第 20 条"本地 skill 为绝对主体" + 用户 2026-10-26 复核时重申的架构约定——**"AI 只做管理者/调度者/监督者，回复由知识库输出"**。历史实现曾违反此约定（AI 自由生成 + 知识库当参考），本版裁定：**回复管线一律改回"检索为主、生成为辅"，模型不当编剧，只当调度员。**

**一句话**：聪明不在模型里，在知识库 / 话术库 / 规则里。对话质量 = 话术库质量，不是模型智商；话术库可以无限做厚（需求 9 自动扩仓 + 需求 11 反馈沉淀），模型聪明度是次要矛盾。

**模型只干三件事（职责边界）**：

| 模型职责 | 干什么 | 用什么模型 |
|---|---|---|
| ① 判断 | 场景识别（7 种）/情绪/复杂度/意图 → 输出标签+参数，不写长文 | 分类器即可（0.5B 级别够用） |
| ② 检索 | 按标签去知识库/话术库/记忆库命中内容 | 本地检索引擎（FTS5+向量，unified_search），不是 LLM |
| ③ 组装 | 选内容 + 贴用户风格（需求 5）+ 附概率预判（需求 6）+ 配退路（需求 12）+ 敏感词替换（需求 10）→ 逐字可复制 | 轻量改写（1.5B~3B）或纯规则 |

**模型能力边界诚实表（尺寸 × 能干的事，本版校准，不许再期望超纲）**：

| 模型 | 能干的 | 不能干的 |
|---|---|---|
| 0.5B | 分类/打标签/极短句 | 自由生成中文、理解潜台词 |
| 1.5B | 短句、高频场景话术的"嘴" | 长对话、复杂语境、当"脑" |
| 3B（MiniCPM 级别） | 高频恋爱场景本地生成现实下限 | 深度推理、开放式复杂对话 |
| 云端大模型 | 复杂场景/咨询/兜底（L3） | 成本高，仅关键处用 |

**"分析对方"不靠 LLM（关键裁定）**：依恋类型/回复延迟/问句率/情绪稳定度/好感度/欺骗检测/负面信号 = 统计+规则+算法层（mini_love_model / persona_analyzer / suspicion_chain / deception_detector 已实现），**数学比 LLM 更准更稳**。分析层不依赖模型聪明度，本版不再把"分析质量"归因到模型大小。

**付费 API 定位（裁定）**：运行时本地为主（offline_mode 可全离线）；训练数据三条免费路径（现有飞轮 / 公开语料 / 免费池合成，见 1.12 蒸馏数据配方）；**付费云端只是质量天花板，不是地基**（L3 兜底定位）。

---

## 一、核心功能模块

> 每条格式：`[ID] 需求 | 优先级 | 状态 | 代码/证据 | 说明`

### 1.1 游戏系统

| ID | 需求 | 优先级 | 状态 | 代码/证据 |
|---|---|---|---|---|
| G1 | 11 级闯关：相识→…→终身伴侣，未到阶段不能跳步 | P0 | ✅ | level_clearing.py（11级解锁/通关奖励/下一关判定） |
| G2 | 18 维加权好感度，波动非固定，trust=15 权重最高，单日单维±10 上限，沉默 7 天向 50 回归 0.5% | P0 | ✅ | affection_engine.py |
| G3 | 三类任务：主线+阶段+限时；奖励源自现实承诺 | P0 | ✅ | task_engine.py 2151行 + commitment_model.py |
| G4 | 7 类关键事件检测触发 ±20~50 好感跳跃 | P0 | ✅ | event_bus.py + affection.add_bonus |
| G5 | 勋章墙 25 枚分 5 类 + 立绘图鉴；永久成长记录 | P1 | ✅ | medal_service.py 814行 |
| G6 | 英雄立绘墙 | P1 | ✅ | portrait_service.py |
| G7 | 5 档反馈驱动进度（对/错/存疑）+ 随机波动 | P0 | ✅ | feedback_service.py（feedback_records 表） |
| G8 | 密钥链式工作流：完成当前步→输出密钥→解锁下一步 | P0 | ✅ | task_engine 状态机 + reasoner 门禁 |
| G9 | XP + Streak 系统 | P1 | ✅ | batch6_growth.py XPStreak |
| G10 | 倒刺陷阱规则：每个动作必须写退路 | P0 | ✅ | services\confidence_cap.py（12792B，数字诚实/退路封顶）+ consult_engine 数字诚实条款（规范级，无独立模块文件） |
| G11 | 先写教程最后提注意事项，不开头劝退 | P0 | 🟡 | **2026-10-31 状态更新**：app\widgets\onboarding.py 已重建（7985B，QWidget 版 6 步向导 UI），当前状态为"已建未接线"——主窗口启动流程尚未调用本 widget，待接 is_first_run() 分支。硬需求13靠 task_engine 引导闭环部分覆盖。 |
| G12 | 任务奖励=对方承诺的东西（现实挂钩） | P0 | ✅ | boost_glide_planner.py 681行（SMDP+CMDP+MORL+POMDP+HTN 五合一） |
| G13 | 关系危机预警 | P1 | ✅ | 2026-10-27 通宵已建 UI：app\widgets\common\crisis_gender_panel.py（三色徽标/信号分/修复任务/性别按钮）+ facade auto_detect_gender，见第八章 8.2⑦ |
| G14 | 关系时间线可视化 | P2 | ✅ | TimelineWidget 已于 2026-10-10 挂载（app\widgets\main_window.py:709，五轮整编修正路径：原记 main_window.py 实为 widgets\main_window.py），见第八章 8.2⑦ |
| G15 | **四层感觉引擎架构**（行为层+语言层+意义层+持续层，交叉验证真心vs欺骗） | P1 | ⬜ | 2026-11-08 用户拍板：从"文本情绪分析器"升级为"行为科学+读心术"双层交叉验证。详见下方 G15 展开 |

#### G15 展开：四层感觉引擎架构（2026-11-08 新增）

**背景问题**：现在的感觉引擎只有"语言层"——从对方说的话推断好感。分不清"真心付出"和"甜言蜜语"，分不清"长期稳定"和"短期热情"。本质是瞎子摸象——只摸了一只手，就以为摸到了整个人。

**四层架构**：

| 层 | 采集什么 | 现状 |
|---|---|---|
| **第一层：行为层** | 客观行为数据——谁主动、时间分布（深夜/工作时间）、行动信号（线下行动vs线上聊天）、承诺兑现率、无监督行为（你没找他时他会不会主动找你） | ❌ 几乎没有——只有原始聊天记录，没有结构化行为数据 |
| **第二层：语言层** | 对方说了什么——情绪表达、关键词信号、内心状态推理报告 | ✅ 有了——affection_engine + orchestrator |
| **第三层：意义层** | 综合推断——行为层+语言层交叉验证，输出真心度评分+证据链，不是单点判断 | ⚠️ 有，但只从语言层输入——地基不对 |
| **第四层：持续层** | 时间趋势——成本曲线（上升/平稳/下降）、突变检测（前高后低=伪装信号）、压力测试（你遇到困难时他的行为是升级还是降级） | ❌ 完全没有 |

**核心机制：交叉验证**
- 不是两个分数加起来除以二，是互相挑错
- 场景1：读心术说"他很爱我"，行为数据说"他从来没主动找过你"→ 判定：礼貌回应，不是真心
- 场景2：行为数据说"他很主动"，读心术说"但他话题永远绕回自己"→ 判定：情绪垃圾桶，不是想你
- 场景3：两个都说好 → 判定：真行动，高成本信号

**为什么要做这个**：
- 甜言蜜语（欺骗）：语言层能看到，行为层看不到
- 持续付出（真心）：语言层可能很平淡，行为层清清楚楚
- 行为层是照妖镜——骗子可以编话，但编不了长期行为模式

**落地路径**：
- P1-1：行为层数据结构化——从现有聊天记录挖行为数据（谁主动/时间分布/行动关键词/承诺兑现），建 behavior_log 表，按天聚合。纯规则，不需要 LLM。
- P1-2：持续层——行为层做了之后，按天聚合自然就有趋势数据，成本不高。
- P2：意义层升级——把行为成本分喂给 affection_engine，不再只从文本推断。
- P3：语言层优化——已经有了，慢慢迭代。

**关键判据（信号成本理论）**：
- 越贵的信号越可信——"我想你"（零成本）vs 凌晨3点开车1小时过来陪你（高成本）
- 短期高成本信号可能是装的，长期稳定的高成本行为，装不出来
- 时间是最大的测谎仪——伪装需要持续投入精力维持，时间长了会累

---

### 1.2 聊天分析（核心）

| ID | 需求 | 优先级 | 状态 | 代码/证据 |
|---|---|---|---|---|
| C1 | 七要素输出：言外之意/3条建议/后果概率/局面/该做什么/做了会怎样/教程 | P0 | ✅ | ReplySuggestionBuilder（task_engine.py:2615-2660） |
| C2 | 每条建议附概率预判 | P0 | ✅ | strategy_advisor.py 1275行（6矩阵+8层叠加） |
| C3 | 单轮分析悬浮卡：意图+把握+策略+3候选+风险+预测 | P0 | 🟡 | AnalysisOutputCard 在（R3.3-22） |
| C4 | 自动识别情绪+曲线（Gottman 5:1） | P0 | ✅ | emotion_analyzer + relation_metrics |
| C5 | 主观滤镜 vs 客观事实分离 | P0 | ✅ | personality_strategy |
| C6 | 识别→策略→任务→话术完整链路 | P0 | ✅ | analysis_orchestrator.py 960行（10场景→模块矩阵→每模块3s超时） |
| C7 | 方向罗盘三重闸门+漂移检测+结局倒推 | P0 | ✅ | direction_compass.py（方向闸/匹配闸/真伪闸） |
| C8 | 北极星=主动参与解决为主+关系满意度参考 | P1 | ✅ | direction_compass north_star 段 + consensus_signal.py |
| C9 | 共识 vs 顺从信号：顺从不进主信号 | P1 | 🟡 | consensus_signal.py（模块在位 278 行；**评估集v2 校准值 Precision=1.0/Recall=0.812 无法独立复核——评估集文件本体缺失，见 C22**） |
| C10 | 双轨情感：反制线走忠诚度、引导线走好感度 | P0 | ✅ | affection_engine loyalty（独立日限8/衰减0.012） |
| C11 | 手段中立：灰色/黑暗心理学全收录只做识别防御 | P0 | ✅ | safety_filter.py（~50组敏感词 + 6类操纵红线） |
| C12 | 七层鉴别/五层侧写/二十三维画像 | P0 | ✅ | persona_analyzer.py 4032行（三层校准 0.30/0.35/0.35 + 7信号双向校准） |
| C13 | PsyDI 渐进式人格探测 3 阶状态机 | P0 | ✅ | progressive_probe.py |
| C14 | 怀疑链：Δ×(1+S/100)^1.5 + 指数衰减半衰期180天 | P0 | ✅ | suspicion_chain.py 683行 |
| C15 | 欺骗检测五维加权（行为30/动机20/露馅20/多场景15/目的15）+ CUSUM 第六维 | P0 | ✅ | deception_detector.py 1261行（CUSUM 已接入主流程） |
| C16 | 六种杀猪盘模式+时序链 | P0 | ✅ | scam_patterns.py |
| C17 | 迷信借力打力：识别→接住→顺势引导 | P1 | ✅ | superstition_playalong.py |
| C18 | AIta 关系卡点诊断 | P2 | ✅ | aita_diagnosis.py |
| C19 | NRD Studio 3D 星图 + NPC 关系网络 | P1 | ✅ | relationship_graph_widget.py（Fruchterman-Reingold 力导向） |
| C20 | 基线意外度（香农信息量），差分加权 | P1 | ✅ | baseline_surprise.py |
| C21 | 主动线 proactive_outreach 四类建议+门控（静默0-7点/冷却24h/基线偏移触发） | P1 | ✅ | proactive_outreach.py |
| C22 | 评估集 v2：52 条真实事件（ground truth 带原文引用） | P1 | 🟡 | **文件本体缺失（2026-10-28 复查确认）**：全盘（正本/backups/archive/release）0 命中、无 git 仓库可回溯；**消费代码证据在位**（consensus_signal.py L83-85 注释"行动型主动……由评估集v2漏检证据驱动补入"，证明其曾存在并驱动过词表补入）；疑在 10-16/10-26 清理中丢失。处置：待从清理前快照找回或重建（52 条真实事件+ground truth 带原文引用），找回前 C9 校准值不可复核 |
| C23 | 复盘回流：预测落库→实际结算→Wilson 95% 校准 | P0 | ✅ | review_loop.py |
| C24 | HTN 分层任务规划 | P1 | ✅ | task_engine.py:2490-2550 HTNPlanner（GOAP 排期） |
| C25 | 动态重规划 | P1 | ✅ | task_engine.py:2555-2610 DynamicReplanner |
| C26 | data_pool DAL 唯一写入口（字段级校验+属主+审计） | P0 | ✅ | data_pool.py（SCHEMA:25/write:50/read:106/reset_audit:125） |
| C27 | 恋爱关系现实复杂度盲区覆盖 | P0 | ✅ | relationship_complexity.py |
| C28 | 指标函数化：好感/忠诚/任务由分析结论驱动（废除关键词机械打分） | P0 | ✅ | R3.3-81（650行实质） |
| C29 | 模块间网状多维联动 | P0 | ✅ | event_bus.py（12事件+深度限制3+单轮去重）+ BridgeBus |
| C30 | 吵架模块：记录原因+解决方案+不翻旧账 | P0 | ✅ | 吵架修复+情绪银行 |
| C31 | **模拟对抗引擎五步（内核主线）**（〇节定义：建模→载入状态→挂动作集→对抗推演→输出四项；原"四步"口径五轮整编统一为"五步"） | **P0** | ✅ | 2026-10-27 通宵已真实现：services\adversarial_engine.py（SHA1 5E56E5EB1302687E598AA3F1D0755F4AB93CBF76），端到端真跑 287ms（logs\adversarial_engine_demo_20261027.txt），详见第八章 8.1① |
| C32 | **整合版策略推荐器（从结局倒推+诊断背后目的+三重闸门）** | **P0** | ✅ | services\strategy_recommender.py v3：慢变量/快变量区分、10种战术、三重闸门、北极星驱动、用户历史权重。已接入 chat_assist.py generate_replies 主流程 |
| C33 | **用户战术选择历史记录** | **P1** | ✅ | services\strategy_history.py：记录用户每次选了哪条回复+效果（good/bad），下次推荐时参考。最多保留100条 |
| C34 | **聊天记录自动整理器（事件驱动更新状态）** | **P0** | ✅ | services\chat_summarizer.py：每次聊完自动提取关键事件（对方主动/热情/冷淡/聊未来规划），自动计算状态变化（好感度/北极星/方向提示），实现"温水煮青蛙"式慢变量更新 |
| C35 | **语音情绪识别（听见语气，不只是听见内容）** | **P1** | ✅ | 2026-10-30 落地：services\voice_emotion.py（VoiceEmotionService + 单例 get_voice_emotion_service）。纯标准库 wave+numpy 提取 RMS/能量起伏/语速/停顿比，结合 speech_service 转写文本 + emotion_analyzer 文本情绪，融合出 combined_label/combined_intensity/tone_hint/unspoken_need，diagnose_purpose() 输出"背后目的"。重依赖 try/except 懒加载、缺失即 degraded=True 不崩。tests\test_voice_emotion.py 4/4 通过 |
| C36 | **持续观察/24小时监听（借鉴 screenpipe 架构）** | **P2** | 🟡 | 参考 screenpipe：24小时记录行为+AI插件分析。我们可以：持续观察聊天行为模式，AI自动发现规律/异常/机会点 |
| C37 | **TTS语音生成（不只是听，还要能说）** | **P1** | ✅ | 2026-10-30 落地：services\tts_emotion.py（TTSEmotionService + 单例 get_tts_emotion_service）。TACTOR_VOICE_MAP 把 chat_assist 战术 id 映射到 edge-tts voice/rate/pitch：safe稳妥→温柔(-5%)、tease推拉→调皮(Xiaoyi +8%/+50Hz)、retreat以退为进→委屈(-15%/-50Hz)、push推进→热情、sincere真诚→诚恳、pull_away欲擒故纵→冷淡、mirror镜像→默认。speak()异步+speak_sync()同步包装，离线/403降级 ok=False 不崩。复用 edge_tts_service/tts_providers。tests\test_tts_emotion.py 7/7 通过 |
| C38 | **多模型竞速（天下武功唯快不破）** | **P1** | ✅ | 2026-10-30 落地：services\model_race.py（ModelRacer + 单例 get_model_racer）。ThreadPoolExecutor 并发跑三档候选 local_fast(l1/120tok/0.3)/cloud_balanced(l2/300tok/0.7)/cloud_thinking(l3/500tok/0.9)，FIRST_COMPLETED 收割第一个合法结果即 cancel 其余 future；每候选异常吞进 attempts 不外抛；全局 wall-clock 超时兜底；on_token 整块回调不伪造流式；race_simple() 便捷封装。复用 llm_gateway.chat 统一入口。tests\test_model_race.py 5/5 通过（mock，最快者胜/全异常不炸/1s超时） |
| C39 | **声音克隆（用用户的声音发回复）** | **P2** | 🟡 | 借鉴 OpenVoice：30秒音频克隆声音。用户录30秒自己的声音→AI学会→以后推荐回复后，直接用用户的声音发语音 |
| C40 | **环境感知（不只是听人说话，还要听环境）** | **P3** | 🟡 | 听周围环境声音，判断对方在什么场景（安静/吵闹/在家/在外）。背景安静→适合深聊，背景吵→别发太长语音 |
| C41 | **实时反馈（聊着就给反馈，不是事后分析）** | **P1** | ✅ | 2026-10-30 落地：services\realtime_feedback.py（RealtimeFeedbackEngine + 单例 get_realtime_feedback_engine）。on_incoming_message(contact_id, text) 立即走 emotion_analyzer.analyze + intensity_100 + track_emotion_trend，输出 feedback 卡片（label/intensity_100/tone/severity/action_hint/unspoken_need）：angry 或突变→critical"先服软给台阶"、cold 且低强度→warning"缓一缓换话题"、sad→warning"先共情倾听"、happy/love/excited 且高强度→info"可顺势推进"。on_feedback 回调由 UI/悬浮球注入弹提示，回调崩溃不影响引擎。补了"类别翻转"突变兜底（连续冷淡短句→突然愤怒质问）。tests\test_realtime_feedback.py 12/12 通过 |
| C42 | **灵魂工程·感受定义层（每条记忆自动打 affect_tag/intensity/reason）** | **P0** | ✅ | 五轮整编补登（对应十三章 13.4 模块1）：services\affect_definer.py 15671B 已落地。纯规则关键词+情感词典，不调 LLM；long_term_memory 表加 affect_tag/affect_intensity/affect_reason 三列 |
| C43 | **灵魂工程·身份连续性（重启后知道"我是谁、上次聊到哪"）** | **P0** | ✅ | 五轮整编补登（对应十三章 13.4 模块4）：services\identity_state.py 8170B 已落地。记录角色名/人设概要/关系状态/最近话题/累计轮次，启动时自动加载并注入 system prompt 开头 |
| C44 | **无回复检测器（对方已读不回/消失）** | **P1** | ✅ | 五轮整编补登（12.1 节遗漏）：services\no_reply_detector.py 42.8KB 已存在，识别对方回复间隔异常拉长、已读不回场景 |
| C45 | **压力/矛盾归因（把对方话背后心理归因到关系威胁/现实压力/试探/情绪崩溃）** | **P1** | ✅ | 五轮整编补登（12.1 节遗漏）：services\stress_attribution.py 452 行已存在（2026-10-31 四终：原 pressure_attribution.py 即 stress_attribution.py，文件改名后日志引用同步更新）；与 attribution_registry.py（外部来源登记簿，本次已新建 services\attribution_registry.py）无关，五轮整编口径更正已在十一节说明 |
| C46 | **校准回灌（33.8KB 校准 runner）** | **P1** | ✅ | 五轮整编补登（12.1 节遗漏）：services\calibration_runner.py 33.8KB 已存在，把复盘回流的 Wilson 校准数据回灌到分析模块参数 |

### 1.3 情感咨询

| ID | 需求 | 优先级 | 状态 | 代码/证据 |
|---|---|---|---|---|
| Q1 | 模块一：对象视角咨询（私教模式） | P0 | ✅ | consult_engine.py |
| Q2 | 模块二：自我成长咨询 | P0 | ✅ | consult_engine.py |
| Q3 | 咨询引擎：xiaomei 三轮 + quality_gate 三重检查（长度/绝对化/建设性） | P1 | ✅ | consult_engine.py 624行 |
| Q4 | 敏感词实时替换；安全套话"我不能/作为AI"前端过滤 | P0 | ✅ | safety_filter ~50组映射 |

### 1.4 人物档案与数字分身

| ID | 需求 | 优先级 | 状态 | 代码/证据 |
|---|---|---|---|---|
| P1 | 人物档案：基本信息+18维雷达+心理学侧写+时间线 | P0 | ✅ | persona_analyzer 24+维度 |
| P2 | 六层人格结构（依恋×暗黑三角×CBT×防御×Big Five） | P0 | ✅ | six_layer_persona.py；2026-10-16 补：L3 整层 + L2 四缺口 + 补充轴（Bowen 代际/三角化/ACE 童年逆境）已入算法重构架构-v2 |
| P3 | 数字分身六大能力（LLM 为主+规则兜底四档 cold/warm/happy） | P0 | ✅ | digital_twin.py 1666行（prediction_id 闭环/真实 confidence/第一人称视角 已修复） |
| P4 | 数字分身双视角：对方+用户 | P0 | ✅ | dual_twin_simulate |
| P5 | 分身冷启动：无历史低置信安全默认 | P1 | ✅ | twin_sim_pipeline.py 四阶段状态机 + scenario_generator.py:553 |
| P6 | 用户自我画像+双方匹配策略 | P0 | ✅ | user_ability.py |
| P7 | DSM 对标+模型难度分级路由 | P1 | ✅ | progressive_probe.py |
| P8 | 分身校准反馈累计 5 条自动回写 SOUL.md | P1 | ✅ | digital_twin.py（子代理#26 已修复） |

### 1.5 游戏化壳

| ID | 需求 | 优先级 | 状态 | 代码/证据 |
|---|---|---|---|---|
| S1 | 多对象完全隔离+自动切换 | P0 | ✅ | person_state_snapshot + MultiTarget |
| S2 | 用户成长：换对象勋章仍在 | P1 | ✅ | medal_service |
| S3 | 情景模拟练习 | P1 | ✅ | twin_sim_pipeline |
| S4 | 一键截图分析 | P1 | ✅ | ocr_service.py 366行（RapidOCR 本地 ONNX + PIL.ImageGrab 优先/ctypes BitBlt 兜底） |

### 1.6 数据采集与记忆

| ID | 需求 | 优先级 | 状态 | 代码/证据 |
|---|---|---|---|---|
| D1 | 多源手动/半自动采集：txt/csv/json/截图OCR/事件录入 | P0 | ✅ | chat_importer + ocr_service |
| D2 | 微信纯文件解密链路（AES-256-CBC→13库→66.5万条） | P0 | ✅ | wechat_db_decryptor.py 459行（SQLCipher4 PBKDF2 iter=256000）+ 4.1.15.13 版本路由两档回退已修复 |
| D3 | WeFlow 主方案 | P0 | ⛔ | 投毒事件+封号实锤后永久搁置（2026-10-13） |
| D4 | 微信实时监听/内存注入类通道 | P0 | ⛔ | **五轮整编按二章 C2 裁定拆分口径**：①DLL 注入/Hook 内存/ReadProcessMemory 类 = ⛔永久关闭（封号实锤，检测对象=读取行为本身，直接读与先转储后读均会被识别）；②实时监听类（远程屏幕镜像/纯文件级）= 按 C2 裁定为可选通道，默认关闭用户手动开，UI 如实提示封号风险 |
| D5 | 非文本高深度：zstd 解压 XML→引用/转账/红包/通话结构化 | P1 | 🟡 | nontext_processing.py + nontext_analysis.py（1661条：parsed 29.0%/partial 65.8%/failed 5.2%；媒体不可映射如实标注） |
| D6 | 撤回消息标记 | P1 | ✅ | is_withdrawn 列 + is_revokemsg() 检测（2 条撤回已标记无误标） |
| D7 | 增量导入流程化 | P2 | ✅ | danjuan_incremental_import.py（单事务+ROLLBACK+dry-run 实测通过） |
| D8 | 后台持续运行：实时建议+定时更新+自动学习 | P0 | ✅ | BackgroundScheduler + Tray 常驻 |
| D9 | 自动爬取知识库+每小时投喂 | P1 | ✅ | web_search_service |
| D10 | 知识不足自动补全（<2条触发免费AI搜索） | P0 | ✅ | WebSearchAutoFill |
| D11 | 信息蒸馏铁律：剔除极端对立/卖课/PUA/过时经验 | P0 | ✅ | safety_filter |
| D12 | 记忆分层：关键词目录+重要事件完整原文（SillyTavern 四层） | P0 | ✅ | memory_service.py 1191行（summary/vector/world_info/authors_note+遗忘衰减） |
| D13 | 三层记忆：STM环形/LTM FTS5+向量/核心事实JSON（RAG 双引擎） | P0 | ✅ | rag_service.py 1077行（FTS5+Chroma，all-MiniLM-L6-v2 ONNX，权重0.6/0.4） |
| D14 | 记忆闸门（校准数据去噪） | P0 | ✅ | memory_gate.py |
| D15 | 眼镜终端视觉层 | P2 | 🟡 | 部分登记，未落地 |
| D16 | 多端协同分布式计算（电脑+手机） | P2 | ⬜ | 无手机端 |
| D17 | 微信导入一键化（用户 2026-10-17 拍板：面向终端用户傻瓜式，自动匹配库/自动认版本/一键取密解密导入） | P0 | ✅ | wechat_oneclick.py 106KB（F 盘便携版）＋窗口入口 wechat_export_widget.py（88KB）；8 路线阶梯回退每步留痕；密钥不明文落盘（机器指纹派生 AES） |
| D18 | 微信密钥阶梯提取（per-db 缓存→全局缓存→wx_key 日志→记录文件→registry→process_args→wechat_decrypt/pywxdump→dump_rs→chatlog_alpha） | P0 | ✅ | extract_key_auto(db_path) 已修好；32B passphrase 实取+真实库 ok=True |
### 1.7 策略建议/话术

| ID | 需求 | 优先级 | 状态 | 代码/证据 |
|---|---|---|---|---|
| T1 | 代聊：3 条回复→用户选→自动复制进微信 | P0 | ✅ | auto_send=false 半自动（只填不发） |
| T2 | 话术场景化不套模板 | P1 | ✅ | script_library.py 653行 |
| T3 | 用户说话风格自动学习 | P0 | ✅ | style_learner.py 492行（句长/语气词/口头禅/标点密度，11标签注入） |
| T4 | 输出统一润色层 | P1 | ✅ | output_normalizer.py（E22统一润色） |
| T5 | 数字诚实：把握封顶/准确率≠回复成功率/标注实测与置信度 | P0 | ✅ | refusal_downgrade + confidence 写死 0.6 已修复 |
| T6 | 财务代价公式：按"付出占其所能承受代价比例" | P1 | ✅ | financial_analyzer.py |
| T7 | TOP2 私教咨询深度攻略 | P1 | ✅ | 深度攻略与教程生成 |
| T8 | 非线性攻略/话术库个性化 | P1 | ✅ | 非线性攻略风格 |
| T9 | A/B 回复学习 | P2 | ✅ | ABLearning |
| T10 | 个人资料优化助手 | P1 | ✅ | profile_optimizer |
| T11 | 语义理解七要素→3 候选→排序人审（判断先行/起草生成/排序人审） | P0 | ✅ | ReplySuggestionBuilder + streaming_reply |

### 1.8 UI 交互

| ID | 需求 | 优先级 | 状态 | 代码/证据 |
|---|---|---|---|---|
| U1 | 三/四档窗口系统（大窗/中窗/悬浮） | P0 | ✅ | 四档窗口系统 |
| U2 | 16 导航收敛为 9 Tab | P0 | ✅ | main_window 9导航页 |
| U3 | 三配色主题+Galgame 气泡+打字机（流式回复） | P1 | ✅ | ThemeManager + streaming_reply.py |
| U4 | 新手引导 6 步 | P0 | 🟡 | **2026-10-31 状态更新**：app\widgets\onboarding.py 已重建（7985B，QWidget 版 6 步向导 UI，2026-10-31 08:22 落盘）。facade L4907/L4915 的 is_first_run()/complete_onboarding() 状态 API 仍在。**剩余工作**：主窗口启动流程尚未在 is_first_run()=True 时实例化 OnboardingWidget——"已建未接线"，下一步接 main_window 启动分支。 |
| U5 | 启动逻辑：打开→大窗；关主窗→桌宠 | P0 | ✅ | 启动流程 |
| U6 | 主界面布局：左导航右任务 | P0 | ✅ | app\widgets\main_window.py（五轮整编修正路径：原记 main_window.py 实为 widgets\main_window.py） |
| U7 | 备忘录：AI 整理喜恶+生理周期日历 | P1 | ✅ | cycle_service.py |
| U8 | 设置中心：8 Tab（解决旧版打不开） | P0 | ✅ | settings_dialog.py 62KB |
| U9 | 角色性别自动切视角 | P1 | ✅ | 2026-10-27 通宵完成：facade auto_detect_gender(pid)（读 chat_messages 最近 50 条→detect_gender→回写）+ main_window 挂载联动，副本库端到端实测判女与库一致，见第八章 8.2⑦ |
| U10 | 数据统计页 | P2 | ✅ | stats_service.py 679行 |
| U11 | 动效背景 UI | P2 | 🟡 | dynamic_background.py |
| U12 | 沉浸式语音桌面 | P1 | ✅ | immersive_mode.py 36KB |
| U13 | 原生 QWidget + Qt3D 重写（移除 WebEngine） | P0 | ✅ | service_facade.py 5035行聚合 143 services |
| U14 | 全局快捷键+系统托盘 | P1 | ✅ | shortcuts.py + tray.py |
| U15 | 主题/字体实时切换 | P2 | ✅ | ThemeManager |
| U16 | 诊断报告导出 PDF/HTML（18 节规则引擎，Wilson 95% CI + eid 证据锚定） | P1 | ✅ | diagnostic_report.py 1051行 |

> **UI v4.0 三窗口模式（用户最新要求，2026-10-28 收敛并入；覆盖旧迭代版本）**——原 `docs\需求日志.md`「最新UI需求 v4.0」段完整并入：
>
> **1. 大窗模式 (1100×760) — 大型游戏首页质感**：真实精美游戏风格背景图（禁纯CSS渐变）；所有UI元素发光光晕边框（多层box-shadow，禁实线）；玻璃通透质感（backdrop-filter blur）；参考恋与深空主界面（深色星空+发光光晕+玻璃通透）；布局=顶部标题+左右功能按钮组+中央角色展示区+底部导航；**禁止**：圆形攻击技能键、照抄商城布局、浅紫奶白柔和风、5毛钱特效。
>
> **2. 中窗模式 (720×540) — 全息烫金玻璃系统面板**：小说"系统"面板质感，烫金色调半透明（禁蓝色）；发光烫金纹理边框；内容=好感度仪表盘/任务进度/技能列表；要高奢感不要科技蓝。
>
> **3. 悬浮模式 (320×680) — 烫金薄纱玻璃盖微信**：烫金半透明薄纱玻璃能透出微信文字；左边栏=好感度/状态/任务进度，右边栏=情感咨询输入框；自动捕获微信窗口位置叠在微信右侧，像"卡纸"一样贴在微信边上。
>
> 待办（v4.0 原清单）：大窗背景图素材/发光边框/中窗烫金升级/悬浮咨询栏 DOM/悬浮球 Q 版形象替换（妖女黑红御姐+仙君白衣清冷，御剑飞行 Q 版并排）。已知坑：pywebview transparent 不支持（已换 PySide6）、WebView2 transparent 窗口消失、ONNX 内存不够→batch_size=16、HF 直连超时→HF_ENDPOINT=https://hf-mirror.com、Qt 透明窗口 QWebEngineView setBackgroundColor(0,0,0,0)、frameless 自实现拖拽。

### 1.9 LLM 接入/零成本 AI 中枢

| ID | 需求 | 优先级 | 状态 | 代码/证据 |
|---|---|---|---|---|
| L1 | 统一多模型聚合网关 | P0 | ✅ | llm_gateway.py（DeepSeek→豆包→generic 三 provider；**无 Claude/Gemini 直连**=已知出入） |
| L2 | 本机 AI 桌面连接器 | P0 | ✅ | desktop_ai_connector（连 Trae/WorkBuddy/Qoder/CodeBuddy 5 个编程客户端；**无 Cherry Studio 直连**=已知出入） |
| L3 | 浏览器 AI 中枢 | P0 | ✅ | browser_ai_hub（17 源国产网页 AI；**无 ChatGPT/Claude 网页版**=已知出入） |
| L4 | OpenRouter 免费模型自动发现与维护 | P0 | ✅ | free_model_router.py（429重复计/跨provider污染/空响应ok计数/并发竞速/多Key池 五项已修复） |
| L5 | 桌面端软件转 API 适配器 | P1 | 🟡 | 仅 5 个编程客户端在位 |
| L6 | 模型路由成本优化：DeepSeek 主力→豆包→通用→Ollama | P1 | ✅ | 并发竞速已修复 |
| L7 | 主模型包工头/子任务外包免费轮换 | P1 | 🟡 | **命名无迹、功能实质在（2026-10-28 确认）**："包工头"全工程 0 命中；功能实质 = llm_gateway.py:351 `_call_free` + :532-544 `get_free_router()` + :1499-1578 `fallback_to` 链。处置：删比喻改真实函数名 |
| L8 | SSH chat.hf.co 免 Key 通道 | P1 | 🟡 | **✅标高（2026-10-28 确认）**：hf_ssh_channel.py 文件头自注"占位/已探测不可用"；实测 ssh chat.hf.co exit 255；ENABLED 默认 False。处置：降级 🟡/⬜ |
| L9 | 三层故障分级 P0/P1/P2 + 启动探活 + cooldown 表 | P0 | ✅ | fault_router.py + startup_probe.py |
| L10 | Smart Turn 全双工+中文 EoT | P1 | 🟡 | voice_pipeline.py 825行（VAD→ASR→LLM→TTS；livekit 本体待装） |
| L11 | 本地三层路由 L1/L2/L3 | P0 | ✅ | 随包 ollama.exe serve（127.0.0.1:11434）+ QTimer 探测就绪 |
| L12 | 蒸馏训练闭环（每晚 3 点 finetune） | P0 | ✅ | **真管道已接入（架构子代理 2026-10-26 16:45 交付证据）**：training_engine.py **30254B→38353B，SHA `E0DBE1D1...C64D4`（主代理 17:14 亲验，最终版）**（改前备份 .bak_20261026_1630 = 7C316B54... SHA 逐位一致）。假训练三处全部消灭：①L523 `train_dataset=None`→真数据 ②L531 占位 loss→真训练（loss 100.32→29.39 真下降，40 步） ③L537 `test_set:[]`→L622-634 从 val 采样真跑前向。新增 L539 `_do_mini_gpt_train` 真训练循环、L677 `start_daily_scheduler` threading 每晚 03:00。运行记录：2026-10-26 16:45 | loss=29.57 (first=99.64) | status=OK | steps=40。**三环闭环实测通过（架构子代理 2026-10-26 17:10 最终回报）**：①触发环：16:51 临时触发，_train_daily.log 记录 loss 61.41→26.30；②训练环：真 loss 99→24 真下降；③回流环：_do_mini_gpt_train 训完存 checkpoint（model_daily_20261026_v4.pt 49996831B）→ export_weights_v4.py 加 --checkpoint 参数（L4 argparse、L35-48）→ daily 导出 probe SHA=`1E3593B9...`（≠ best `F3F2933D...`，SHA 变化铁证）→ probe 已删、best 保留不被劣化覆盖。工程设计：日常训练产物存 checkpoint，val 优于 best 才覆盖 weights（写进 _train_daily.log）。改造路线见 1.12 节"蒸馏数据配方路线"。**独立复核（2026-10-26 18:1x）**：外部查证确认 mini_gpt 真训练属实（L607-666 真 batch→cross_entropy→loss.backward；L622-634 从 val 真采样；_save_and_export L636-666 真落盘；模型产物证据链完整）；同时发现残留 `_do_real_lora`（L494-538，train_dataset=None L536 + 占位返回 L537）为 Qwen LoRA 历史死路径（L484 缺 peft 依赖检查不可达）。**用户 2026-10-26 拍板：不删不堵，改造成 Qwen 蒸馏量化专精通道**（见 1.12 节"Qwen 蒸馏量化专精路线"） |
| L13 | 离线兜底质量门 | P0 | ✅ | local_statistical_fallback.py |
| L14 | mihomo 代理 7890 统一入口 | P1 | ✅ | proxy_service.py |
| L15 | AI 服务商管理 | P1 | ✅ | llm_providers.py |
| L16 | 免 Key 网页登录态桥接（doubao2API / OpenClaw Zero Token 思路） | P0 | ✅ | 登录态桥接 + browser_ai_hub Playwright 持久化上下文 |
| L17 | 免费合格池 ≥3 provider | P1 | ✅ | 2026-10-27 通宵完成：provider 3→4、通道 10→11，openrouter 3 个 :free 实测 200 真出文本，见第八章 8.2⑨ |

### 1.10 桌宠/立绘/数字人

| ID | 需求 | 优先级 | 状态 | 代码/证据 |
|---|---|---|---|---|
| M1 | 桌宠=关主窗后桌面精灵（系统精灵，不是产品本体） | P0 | ✅ | Electron 独立进程 + pet_ws_server 127.0.0.1:9876 WS fan-out |
| M2 | 双形象：妖女+仙君 | P1 | 🟡 | **RIFE 无迹（2026-10-28 确认）**：全工程无 rife 文件名、无插帧代码；双形象帧产物实存 assets_pet_build\frames_xian/frames_demon/frames_male（需求日志 v4.0 曾标"RIFE AI 神经网络插帧 rife-v4.6 Vulkan"）。处置：证据行改为帧产物目录，外部 RIFE 工具链需补说明 |
| M3 | 桌宠骨骼/参数驱动+用户自己的图 | P0 | ✅ | PixiJS 7 + Live2D Cubism4 已实装打包；形象=**用户自设计**（粉色汉服古风真人 cos 参考→母版 master.png→桌宠成品 cybergf），不是外部素材；**LivePortrait 叠加层用户 2026-10-26 拍板打开（原 mode=off 取消）**。**参照用户给的 Open-LLM-VTuber 8 条借鉴**：语音打断/Live2D表情/宠物模式/视觉感知/主动开口/角色配置YAML化/ASR-TTS多后端/内心活动展示（见五、借鉴登记） |
| M4 | 双模式 2D Live2D + 实时数字人；Electron 主 + PySide6 备 | P0 | ✅ | 双套并存互斥已修复（Electron 成功时不预创建 Qt3D） |
| M5 | 立绘自动生成（AI生图+不撞脸） | P1 | ✅ | portrait_generator.py |
| M6 | 动态立绘：呼吸/眨眼/表情/口型同步 | P1 | ✅ | pet_animator.py |
| M7 | 桌宠自主行为 | P1 | ✅ | pet_animator + event_bus |
| M8 | 赛博女友：语音交互+语音克隆+数字人 | P0 | 🟡 | digital_human mode:off；上行二进制 PCM 丢弃已修复（记日志+刷新心跳+预留语音钩子） |
| M9 | 桌宠视觉验收：真人感+像赛博小雅（不躲角落） | P0 | ✅ | R3.3-73 落地 |
| M10 | 桌宠不单独打包，整体联动交付 | P0 | ✅ | R3.3-76 落地 |
| M11 | 重出桌宠 asar + 重放缺陷 B | P0 | ✅ | 2026-10-27 通宵已定位+修复（根因=拷运行时被桌宠进程文件占用打断），新产物 dist\win-unpacked.asar修复2_20261027_0323，见第八章 8.2④ |
| M12 | dev/打包态 settings.json 统一 | P1 | ✅ | 2026-10-27 通宵修复：main.js L29 钉死 userData 到 loveai-desktop-pet + 迁移验证，见第八章 8.2⑤ |
| M13 | 桌宠悬浮球 Q 版替换 emoji | P2 | ✅ | 悬浮球 |
| M14 | 数字人"会动"判据（抓帧像素差验证） | P0 | ✅ | 打包态实跑 3 帧 7.90% 像素差（骨骼模型真在动） |
| M15 | 桌宠形象母版三份只读，改动只新增派生文件 | P0 | ✅机制 | master_keyed.png / master.png / character.png |

### 1.11 打包部署/非功能

| ID | 需求 | 优先级 | 状态 | 代码/证据 |
|---|---|---|---|---|
| B1 | 随包分发：依赖随包带（开箱即用） | P0 | ✅ | ollama.exe 随包 + 封包前检测 |
| B2 | 封包前必查清单 8 条 | P0 | ✅ | **已补成文（2026-10-28 03:53 落盘）**：`tools\installer\打包说明.md` L111-160「封包前必查清单（8 条）」——PyInstaller 产物/双版本号/payload 组件/干净 staging/portable.flag/知识库就位/产物自检/数据隔离，每条带真实出处 |
| B3 | 体积红线取消/启动时间放宽（全功能随包优先） | P2 | ✅决策 | 实测 26.3s 启动 |
| B4 | PyInstaller hiddenimports + 中文路径 mklink | P1 | ✅ | 打包配置 |
| B5 | 备份/恢复按钮 | P1 | ✅ | backup_service.py |
| B6 | 隐私：明文 SQLite 如实告知，不宣称已加密 | P0 | 🟡 | encrypt_chat_history 空开关（如实标注） |
| B7 | 个人身份/密钥不入库 | P0 | ✅ | .gitignore |
| B8 | 插件系统：.md Skill + Python 插件（一切皆插件） | P1 | ✅ | plugin_service.py 601行 |
| B9 | 本地 skill 为绝对主体 | P0 | 🟡 | **五轮整编与硬需求#20对齐降级**：skills\ 目录实测仅 4 项（恋爱婚姻/conflict_repair.md/invitation.md/skill_list.json），"绝对主体"与目录规模不符；plugin_service.py 601 行插件框架在位但 skill 内容库偏薄，待补登或改口径 |
| B10 | 技术债务：好功能接上，旧产物先吸收再删 | P1 | ✅机制 | R3.3-54/74 |
| B11 | 性能监控/启动探针 | P2 | ✅ | startup_probe.py |
| B12 | 模块权限+配置备份 | P1 | ✅ | batch9_admin.py（ModulePermission + ConfigBackup） |
| B13 | 分发打包：便携/安装双模式 | P1 | ✅ | runtime_paths.py + LoveAI.iss + build_portable.ps1 + portable.flag（便携=exe 同目录 data/；安装=%LOCALAPPDATA%\LoveAI） |
| B14 | 多端同步（手机 root） | P3 | ⬜ | 无实现 |

### 1.12 三层模型架构（L1 升级为自研纯 C 恋爱专精小模型）

> 对应 L11/C5 裁定：原 L1=smollm2，现升级为**从零训练的纯 C 恋爱专精小模型**（见下一章"自研小模型主线"）。

| 层级 | 模型 | 用途 | 触发条件 |
|---|---|---|---|
| L1 | 自研纯 C 恋爱专精小模型（几十 MB 级，专精恋爱+生活+中文） | 日常话术/情绪/画像/推荐回复 | 默认路径，90% 请求，离线可用 |
| L2 | 本地大模型（Qwen-0.5B 随包 ollama，GGUF 可换更大） | 复杂对话/深度情感/长文本 | L1 置信度不足时升级 |
| L2' | **Qwen 蒸馏量化专精（用户 2026-10-26 拍板新增方向）**：把 Qwen 蒸馏量化做小做专精，"起码要勉强带得动"（内存 ~1.8GB CPU-only 约束）；`_do_real_lora` 死路径（L494-538）不删不堵，改造成蒸馏量化通道 | 复杂对话/深度情感/长文本（压缩版替代） | L1 置信度不足时升级；量化档位 Q4/Q5/8bit 按内存实测 |
| L3 | 云端兜底（网页版免费 AI，OpenClaw Zero Token 思路） | 极端场景/实时搜索/资料整理 | L1+L2 都兜不住时触发；全程标注"云端辅助" |

降级链：L1 生成→置信度够直接输出；不够→L2 分析→仍不够→L3 兜底（输出+沉淀训练样本回流 L1/L2）。

**蒸馏数据配方路线（补 L12 改造方向 · 本版新增）**：

| 数据源 | 成本 | 作用 |
|---|---|---|
| ① 现有 data_collector 飞轮（真实对话正样本 → alpaca 导出，管道已存在） | 0 | 最真实，持续积累 |
| ② 公开语料：CPED（12万+ 中文个性化情感对话）/ SoulChat（100万轮共情） | 0 | 量大，风格偏通用（商用许可先核） |
| ③ 免费池合成：free_model_router + OpenRouter 免费模型生成六能力×场景多轮语料（带"判断过程"不只给回复） | 0 | 恋爱场景覆盖，质量中等 |
| （可选）④ 付费大模型合成 | 付费 | 质量最高，非必需 |

- **训练**：QLoRA 两阶段（领域指令微调 → SFT 人设对齐，可选 DPO）→ 4G 显存可跑 0.5B~3B；管道复用 training_engine（修掉 L12 假训练后再用）
- **验收（强制）**：自建 100~200 条恋爱场景评测集，三方对比（蒸馏前 L2 vs 蒸馏后 vs 云端），领域胜率说话；没过就回炉数据配方，不是加参数
- **实证依据**：phi-1.5（1.3B）教科书质量数据比肩 10x 参数模型；Orca 2（7B/13B）解释调优达到 10x 模型水平；TinyML 生产蒸馏 88%→95%；SLM 综述（arXiv 2501.05465）160 篇结论=数据质量比规模更决定能力

**Qwen 蒸馏量化专精路线（2026-10-26 用户拍板，主线新增）**：

> **目标**：把 Qwen 蒸馏量化做小做专精，本地 ~1.8GB 内存 CPU-only 勉强带得动；`_do_real_lora` 死路径（L494-538）不删不堵，改造成这条通道的落地载体。

| 步骤 | 动作 | 落点/约束 |
|---|---|---|
| ① 摸底 | 扫 F/D 盘 + 模型缓存目录找本地 Qwen 模型（modelscope/huggingface 缓存），记录名/格式/大小 | 无模型文件则如实报阻塞，不许 stub |
| ② 量化 | Q4_K_M/Q5/8bit 按内存实测选档（GGUF 或等价格式）压缩体积 | 量化后本地加载实测：内存占用/速度/输出样例 |
| ③ 专精 | 恋爱语料蒸馏/微调：teacher=Qwen，student=量化后模型或蒸馏进自研 mini_gpt；语料复用现有 37551 条情感话术 + 1.12 三源配方 | 验收：量化后体积 + 本地实测 + 专精效果对比 + 新 SHA |
| ④ 通道 | 打通后 L2 层由"随包 ollama Qwen-0.5B"升级为"蒸馏量化专精版"；降级链不变 | 产物全落 F 盘正本 |

## 二、微信链路（决策与红线）

| 项 | 状态 | 说明 |
|---|---|---|
| R3.3-70 微信全部暂缓 | ✅决策 | 2026-10-10 决策，源码开关闸落实 |
| 2026-10-13 封号实锤 | ⛔永久关闭 | 检测对象=读取行为本身（OpenProcess/ReadProcessMemory 调用特征），直接读与先转储后读均会被识别；**内存/注入类通道（collectors/pc p2-p9）永久关闭** |
| 纯文件解密链路 | ✅保留 | 密钥缓存解密 + 13 库全解锁，66.5 万条消息产出；恢复开发仅可评估纯文件级通道 |
| 蛋卷会话全量导入 | ✅ | 11,608 条（2026-01-07~2026-10-13 实时）替换旧 9,796 条；单事务删旧插新；25/25 独立核验 PASS |
| 远程桌面读微信（屏幕镜像） | ✅方案拍板 | **零封号方案**：本地远程桌面（rdp_server→rdp_client）→ AI 读自己客户端窗口（PrintWindow）→ 扫红点（#FA5151）→ OCR 会话列表 → 发 `wechat_new_message` 事件。全程不碰微信句柄；默认关闭，用户手动开；"写"功能（模拟真人打字+UI树定位）技术依据已整备，等用户拍板再开 |
| 已否决方案（勿再提） | ⛔ | DLL注入/Hook内存（封号）；UIA枚举微信控件（理论可检测）；直接 PrintWindow 截微信窗（行为检测风险）；安卓 SmsForwarder（需额外设备）；WeFlow（投毒+封号永久搁置） |

---

## 三、自研小模型主线（v3 → v4 → C 纯 C 推理 → 续训中）

> **目标链路**：Python 训练 .pt → export blob → **C 直接加载跑**（用户拍板，否决 Python 推理 pipe 喂 C 的过渡方案）。产物为 LoveAI 自有恋爱专精小语言模型（L1 层）。

### 3.1 v3 病根实锤（勿重走）

| 病根 | 事实 |
|---|---|
| mode collapse | 从已过拟合 model_step4000.pt 续训；泛化验证 5 条不同输入全部输出相同复读"用户: 他偶尔说 ×50"，top1 恒 pad |
| 数据假数字 | 中文无空格，`txt.split()` 后大部分句子只有 1-2 token；"先 pad 到 384 长度再过滤"= 等于没过滤，37551 是 pad 凑数假数字，真实有效仅 524 条 |
| val 泄漏 | 无 train/val split（或 split 后 train 含 val 样本），val_loss 下降不证明泛化 |
| 假训练根因 | `.venv\Scripts\python.exe` 指向已失效 sandbox runtime，进程启动即死（换 `.workbuddy` python 3.13.12 + torch 2.14.1+cpu 后真跑） |

### 3.2 v4 从头训（已完成，主代理验收）

- **字符级 tokenizer 修复**：每字一个 token，过滤=真实字符长度 ≥10 → 有效数据恢复 **37551 条**（train=35674 / val=1877 / overlap=0 零泄漏）；词表 **4420 tokens**（tokenizer_char.json，**体积口径 2026-10-28 更新：实测 56232B**，旧版留档 .polluted_20261027=148305B，日志原记 147843B 已过期）
- **超参**：V=4420 / D=384 / L=6 / N_HEAD=6 / BLOCK=384 / BATCH=4 / LR=3e-4 / weight_decay=0.1 / dropout=0.2 / AdamW / masked loss（pad=0 不计入）
- **真从头训**：step 0 loss=89.55（随机初始化正常起点，区别于 v3 的 0.82 假起点）；~2 it/s
- **early-stop @ step 3100**：best val_loss=4.2722 @ step 2800（patience=3）
- checkpoints：model_step{1000,2000,3000}_v4.pt（各 49996275B）；旧坏 ckpt 隔离到 isolated\

### 3.3 C 纯 C 推理转化（已完成，主代理亲验）

| 产物 | 值 |
|---|---|
| weights_c_v4.bin | 49969482B，SHA256 3938E538...3568C，magic=LV4W01（V=4420 D=384 L=6），74 张量，load 顺序 wte→wpe→6层×12→lnf_w→lnf_b |
| vocab_char.txt | 42918B，4421 行（C 直接读，不 parse JSON） |
| tokenizer_char.c/.h | 字符级哈希表查表 |
| test_gpt_c.exe | 70733B，SHA256 5809723F...1B22；**必须 cd 到 c\ 目录跑**（错误 cwd 直接 0xC0000005 崩溃） |

**5 条真实输出（主代理亲跑逐字复现）**：你好 在吗→"蛋卷: 她想逗泪泪泪泪泪泪泪病病病病病喁喁喁喁喁…"；今天好累啊→"啊，是爱爱。蛋卷: 那那唯唯唯唯唯唯唯唯唯唯唯唯唯…"；你在干嘛→"蛋卷: 我们相相爱如如如如如海海海海海海海端端端…"；我们周末去看电影吧→"，都都都是理理理理理理天天天天方方方颠颠颠…"；我想你了→"她总是不知道理理理理由由由由由由远远远远远远远…"

**质量评价（诚实）**：✅ v3 mode collapse 已解——无 top1 恒 pad、无整句复读，开头有合理结构（"蛋卷:"/"啊，是爱爱"/"我们相爱"）；⚠️ 后段字符重复循环 = **训练不足**（3100 步早停 + 13.87M 小模型 + val_loss 4.27），非 C 管线 bug。

### 3.4 续训（进行中）

- **用户拍板**：继续跑，半成品没用；需求日志双维护（后已升级为本权威版单正本）
- 基于 **model_step3000_v4.pt** 续训至 **20000 步**（不从头）：start=3000 / target=20000 / patience=8（放宽）/ batch=4 / lr=3e-4 / wd=0.1 / dropout=0.2；每 1000 步存 ckpt、每 200 步记 val
- PID 11916（12:06:15 启动，12:06 验证活着 640MB）；日志 `_train_v4_cont.log`；step3000 loss=4.3480 / val=4.6503 / best=4.2722
- **速度疑虑**：首测 0.38 it/s（比从头训 ~2 it/s 慢很多）；若稳定则 20000 步约需 **12h**（非子代理估的 2.2h），已预告先观察再报用户是否调参
- **训完验收清单（强制）**：重导出 weights_c_v4.bin（新 SHA）→ 重编 test_gpt_c.exe（新 SHA）→ 重跑 5 条 C 侧验证 → 与 step3100 版对比字符重复是否压下 → 新泛化报告 → 本文件记续训记录（备份链）

### 3.4.1 续训完成记录（2026-10-26 13:31 补记，主代理亲验落盘）

- **早停事实**：`_train_v4_cont.log` → `[early-stop] at step 10200`（patience 8/8），**best val=3.4011 @step 8600**（比 step3100 版 4.2722 降 0.87）；未到 20000 步目标，patience 8 提前触发
- **① 新权重**：`weights_c_v4.bin` 49969482B，SHA `F3F2933D...9674C`（用 model_step10000_v4.pt 导出，best val checkpoint）——主代理亲验 C=F SHA 一致
- **② 新 exe**：`test_gpt_c.exe` 70733B，SHA `947262C7...4DD2E`（重编，SHA 已变）——主代理亲验 C=F SHA 一致
- **③ 5 条 C 侧输出**：`gpt_c_5outputs.txt` 1285B（C 进程直接推理，无 Python pipe）——主代理亲验 C=F 一致
- **④ 对比结论（质变）**：step3100 版=单字无限重复（泪泪泪泪/唯唯唯唯）；step10000 版=**无字符重复、真句子结构**（语法尚不通、偶有"蛋卷:"重复）——masked loss + 从头训 + 续训 10200 步起作用
- **⑤ 泛化报告**：`GENERALIZATION_REPORT.md` 2130B，SHA `1EDDDE4E...`（v4-cont 版，含对比表）——主代理亲验 C=F 一致
- **⑥ 当前状态**：C 纯 C 推理全链路真通（load weights→char tokenizer→6 层 transformer→greedy decode），模型从"背诵单字"进化到"组织句子"。**质量提升空间仍在**（val 3.40，可再续训更多步）——待用户拍板是否继续

### 3.4.2 第二轮续训（用户 2026-10-26 拍板：让自研模型继续训练）

- **用户指令**："现在这个自研模型呢，就让它去训练"——拍板开跑第二轮续训
- **方案（子代理备好）**：起点 `model_step10000_v4.pt`（最新落盘，val≈3.74，最接近 best），目标再训 **10000 步 → 20000**（补齐用户原定目标）；early stop patience 10（或关早停跑满——val 3.40 仍在下行未收敛）；batch=4（内存 0.9-1.8GB 限制不变）；weight_decay=0.1 / dropout=0.2 / AdamW / masked loss / 字符级 4420 不变；日志 `_train_v4_cont2.log`（F 盘正本工程根）；每 1000 步 checkpoint 存 F 盘 models/loveai_gpt/，每 200 步 val
- **预计耗时**：10000 步 ÷ 2.2 it/s ≈ **76 分钟**；质量预期（诚实标注为预估）：val_loss 3.40 → 预计 3.0-3.2，改善点在句子连贯性/语法通顺
- **验收（强制）**：val 对比 → 导出新 weights（新 SHA）→ 重跑 5 条 C 侧验证 → 与 step10000 版对比 → 写续训记录进本文件（备份链）

### 3.5 桌宠 L1 应用层（纯 C 侧工程）

| 组件 | 状态 | 说明 |
|---|---|---|
| 桌宠三层 | ✅方案 | 情境感知触发器（纯规则）→ 人格状态机（心情/好感/活跃度，几十字节）→ L1 小模型+LongTermMemory → Live2D 表演 |
| 主动触发器 | ✅方案 | 刚聊完"嗯"5分钟后戳/久坐提醒/新消息凑过来/聊太久刹车/心情好话多等（pet_trigger.c） |
| 两阶段生成 | ✅方案 | 第一阶段 bigram 查表粗筛 top30 → 第二阶段完整 Transformer 精排（每步省一个数量级） |
| 懒启动 | ✅方案 | 冷启动只加载触发器+人格+最小对话头，常驻<8MB；冷启动到能回话<500ms |
| C 侧工程落地 | 🚧 | 107+ 个 .c 真编译进 exe（1.27MB）；长征 8 条/三角色分工/观察决策循环/贝塞尔鼠标/记忆压缩/OCR 模板 1000 字符已接入；**内核模拟对抗引擎已由 Python 侧落地（2026-10-27 通宵：services\adversarial_engine.py 五步引擎，见 8.1①），C 侧暂未移植** |

---

## 四、双轨情感（引导线 + 反制线）

> 对应 C10 / REQ-005 / REQ-129。2026-10-24 完整定义。

| | 引导线（好感度） | 反制线（忠诚度） |
|---|---|---|
| 核心目标 | 正常追，阳光路线 | 培养成只爱用户、死心塌地、离不开用户 |
| 路线风格 | 真诚、魅力、正面吸引 | PUA/病娇式操控（推拉/忽冷忽热/专属感/沉没成本/反向施压） |
| 核心指标 | 好感度（affection） | 忠诚度（loyalty） |
| 适用阶段 | 初识→暧昧→确立关系 | 确立关系→深度绑定→离不开你 |

**反制线产品定位 = 隐藏彩蛋**：默认隐藏；仅当对方养鱼/忽冷忽热/有备胎/关系要崩时解锁；解锁前必弹风险警告（"仅在对方先对你用套路时使用"）；所有建议记录在案；标注"用多了会反噬，建议搭配引导线"。
**挽回线**：嵌在两条线里的子模块（引导线=温和修复/情绪银行补存；反制线=推拉制造稀缺让对方反追）。**口径更正（2026-10-28）**：原记"不单独做 ex_recovery 模块"与实际不符——`c\ex\ex_recovery.c`（5594B，分手挽回5阶段状态机 + .h + 测试件）已存在，挽回线已独立成 ex/ 模块。

---

## 五、借鉴与跨学科登记（按落地状态归类）

### 5.1 已落地/有明确落点

| 来源 | 借鉴点 | 落点 |
|---|---|---|
| AirLLM（分层流式加载） | 只加载当前要算的层 | 预测器按需加载 persona 层（P1 优化，待落地） |
| 数字人桌宠 50 个原理 | 眨眼/呼吸/停顿/视线游移/idle 随机行为等微动作 | 桌宠动画（最关键的 5 个已明确） |
| 量化交易思路（DeepSeek 起家） | 概率预测+风控+期望值+回测 | **口径更正（2026-10-31）**：`c\learning\backtest.c`（2461B）+ `rules\risk_control.c`（1730B）+ `rules\risk\risk_stop.c`（1610B）+ `gateway\expected_value.c`（1804B）+ `rules\multi_factor.c`（2668B，2026-10-31 新建待编译，路径 services\loveai_gpt\c\rules\multi_factor.c） |
| DeepSeek 反推算法栈 | 从需求反推算法：分类器+状态机+贝叶斯+规则+期望值排序+回测+小生成模型 | 纯 C 落地原则（能不用深度学习就不用） |
| CleanYourTV / 无线 ADB | WiFi ADB 无线连接+先备份再操作+轻量 | 安卓端方案储备（input tap/text 模拟人工操作） |
| B站大肥鱼 | "值不值得占你一次注意力" + AI 自动运营 | pet_trigger.c 加注意力成本评估（已落）；chat_analysis/ai_detect.c **已建待编译**（2026-10-31 落盘 5900B，路径 services\loveai_gpt\c\chat_analysis\ai_detect.c；此前 2026-10-28 核查时确不存在，现已补建，识别对方是否用 AI 回复的 C 层实现） |
| Realtime-Venus | 全双工/打断识别/异步委托/主动感知 | 桌宠全双工对话（异步委托：一边聊一边后台分析对方消息） |
| vPhone 虚拟手机 | 一台电脑开多台真系统虚拟机，AI 自动操作 | 安卓端多开测试/防检测方案储备 |
| 网文写作模板 | 模板化复制即用/技能模块化/文风定义/设定锁定 | LoveAI 模板化 + 设定锁定（角色画像/关系边界/反制线触发条件） |
| 《冒姓琅琊》 | 冒名顶替不露馅/解经坐实人设/试探反试探/信息不对称/危机公关 | counter.c 露馅检查；implied_meaning.c 扩展；oxytocin_level 信任门控；吵架修复+情绪银行 |
| 峰终定律 | 记忆=峰值+结尾 | rules/peak_end.c（约会收尾/吵架修复收尾/每日正向收尾） |
| 算力众筹 6 机制 | 前缀缓存/冗余再生/负载均衡/自进化/扩散推理/RS纠删 | generate.c、gateway/chain.c、gateway/load_balance.c、rules/self_evolve.c、two_stage_gen.c、memory/fec.c |
| OpenClaw Zero Token | 浏览器自动化把网页版 AI 变免费 API | L3 云端兜底实现参考 |
| 全能助手机制（用户点名审视） | 审查类（防假阳性/L1L2L3 闸门/双AI互问）/任务框架类（PTC 程序化调用/快照克隆回滚/长任务状态平面/异步委托）/操作纪律类（信息失真诊断/资产盘点/AI 代码归因/执行静默） | **已提炼交付，落地项待用户挑选** |
| Open-LLM-VTuber（用户 2026-10-10 抖音链接） | 语音打断 / Live2D 表情 / 宠物模式 / 视觉感知 / 主动开口 / 角色配置 YAML 化 / ASR-TTS 多后端 / 内心活动展示 | 桌宠（M3）八条借鉴全部登记进 R3.3-82；YAML 角色配置=LoveAI 插件/角色体系 |
| 55 门跨学科连线 | 面部反馈/边缘策略/主动学习/印刻/锚定/贝叶斯/因果/麻将博弈论 | 已落地 8 条核心连线（§5.2 参照） |
| 认知卸载（认知科学，2026-10-26 搜罗） | 记忆/计算外包给外部工具，内部只做调度与解读 | 知识库/话术库为绝对主体（B9 + 〇·一架构总纲）；RAG 按需召回 |
| 交互记忆（认知科学） | 团队各记一部分 + 知道"谁知道"（元记忆） | 模块分工路由：判断层（mini_love_model）/生成层（L1/L2）/兜底层（L3）各司其职 |
| 双系统·快慢思考（卡尼曼） | 日常走省力系统1（启发式），关键处才启动费力系统2 | L1/L2/L3 复杂度路由依据（简单直出/复杂深算），总体算力摊薄 |
| KV缓存/前缀缓存（LLM 工程） | 共享前缀不重算（RadixAttention/HotPrefix 等） | 系统提示/人设卡固定前缀 → KV 缓存命中省算力（判据见第九章第 11 条） |
| 检索练习/测试效应（记忆科学） | 主动提取比被动重读强化记忆（一周后 65% vs 40%，Karpicke & Roediger） | 关键记忆主动回放/确认，强化长期一致性（记忆连续性层） |
| phi/Orca 蒸馏实证（ML） | 窄领域 + 高质量数据让 1~3B 小模型比肩 10~25x 大模型 | L1 自研 C 模型 / L2 专精 LoRA 训练依据（数据质量优先于规模） |

### 5.2 已登记的跨学科算法连线（8 条核心）

X1 面部反馈假说（数字人先微笑） / X2 边缘策略（适度冷淡） / X3 主动学习（反馈回流校准） / X4 印刻效应（第一印象锚定） / X5 锚定效应（初始权重更高） / X6 贝叶斯更新（三层校准） / X7 因果推断（相关≠因果） / X8 麻将博弈论（SMDP+CMDP+MORL 五合一规划器）。

### 5.3 待接入/待拍板

| 项 | 状态 |
|---|---|
| BreezeTTS2 功能融入（tts.say(text, emotion) 抽象层、引擎可替换 setEngine） | tts.js 已真接进桌宠加载链（1570B，app.js L626 调用点）；真 BreezeTTS2 接入留 TODO（fetch 127.0.0.1:9880/tts） |
| 「扮演昨天的自己」记忆连续性层 | memory_continuity.js 已真接（1448B，app.js L618 调用点）；按好感度+记忆关键点反推当下语气参数 |
| 桌宠语音输出（TTS+声音克隆） | 方案登记：text_to_audio_plus + audio_to_audio_plus 克隆指定音色（**pet/pet_voice.c 已落地**：1562B，SAPI TTS 零依赖 + .h；原记"待建"进度过期，2026-10-28 更正） |
| 多平台社交运营（B站/抖音/小红书自动互动） | 方案登记（social/ 目录待建），修正版=微信等聊天平台+用户对话主动发消息 |
| 安卓端（ADB/vPhone 路线） | 方案储备，无时间表 |

### 5.4 手机篇（Android端）—— 2026-10-29 新增

> 安卓端作为 LoveAI 的移动端延伸，与桌面端共用同一套 AI 内核（153个模块），只是交互层和消息通道不同。
> 技术路线：**LSPosed Hook + 无障碍服务** 双轨，优先无障碍（不需要 Root，更安全）。

| 来源项目 | 借鉴点 | 落地优先级 | 对应 LoveAI 模块 |
|---|---|---|---|
| TalkTact（微信聊天副驾） | 悬浮军师按钮 + 3条候选回复卡片 + 风险判断在上面 | P0 | chat_assist（桌面端已做，安卓端复用同一套内核） |
| fkall（微信密友+AI助手） | AI白名单管理 + 自动回复开关 + 上下文记忆配置 | P0 | chat_assist 白名单（桌面端已做） |
| Eta（系统级AI Agent） | App本体承载完整Agent Runtime + 统一编排Skill体系 | P1 | service_facade 模块注册中心 |
| 灵犀（lingxi） | 多平台接入（微信/企微/QQ/陌陌）+ 读图片/语音消息 | P1 | 后面扩展到 QQ/飞书 |
| 悬浮窗AI Agent（无需Root） | 不hook进程，用无障碍服务+悬浮窗，AI识别屏幕按钮自动操作 | P1 | 安卓端消息自动收发 |
| hyperGPT | 全局唤醒快捷键，不用打开app就能叫AI | P2 | 后面加 |
| QwenPaw | 多平台全通吃 + 扫码登录微信 + 防风控经验（先测试群再扩大） | P2 | 后面扩展 |
| VAI Assistant | 非注入式（不hook进程）+ RAG知识库客服 | P2 | 客服场景用知识库 |
| Turix CUA | 把任何App当Agent Skill用 | P2 | 和模块注册中心思路一致 |

**手机篇技术路线：**
1. **消息通道**：无障碍服务监听微信通知 → 读取消息内容 → 判断白名单 → 调用 AI 生成回复 → 自动输入发送
2. **UI层**：悬浮军师按钮（聊天页右上角小按钮），点一下出候选回复卡片
3. **内核复用**：和桌面端共用同一套 153 个模块（情绪分析/回复建议/游戏系统/安全过滤等）
4. **双轨保险**：无障碍服务（不需要Root，优先）+ LSPosed Hook（需要Root，备选）

**当前状态：** 🟡 方案登记，未开始开发。桌面端先跑通，安卓端后面再接。

---

## 六、冲突裁定清单（旧两份日志的口径分歧，本版统一）

| # | 冲突点 | 裁定 |
|---|---|---|
| C1 | 桌面端 vs 网页版 | 以 v3.0.0 原生 Qt3D 为准，web_server 旧代码待删（桌面端唯一形态） |
| C2 | 微信通路 | **用户 2026-10-26 拍板：保持选择开启**——不永久关闭；实时监听/内存注入/纯文件解密/远程屏幕镜像均为可选通道，由用户按需开启，封号风险在 UI 如实提示 |
| C3 | 桌宠技术路线 | **用户 2026-10-26 拍板：打开 LivePortrait 叠加层**（原 mode=off 取消）；pixi+Live2D 为主链 + LivePortrait 叠加 |
| C4 | "预测成功率"命名 | 统一叫"预测有效度"（R3.1-07） |
| C5 | 模型家底 | L1=自研纯 C 恋爱专精小模型 / L2=本地大模型（GGUF）/ L3=云端兜底 |
| C6 | 打包体积/启动时间 | 以 10-12 决策为准：全功能随包优先，体积红线取消 |
| C7 | pytest 计数 | 以 10-13 全量回归为准：**1800 passed / 4 skipped / 0 failed**（旧 B 记"16 条失败待清零"为更早状态，已过时） |
| C8 | 需求日志双维护 | **废止双文件**：本文件为唯一正本；全量合并.md 与合并改写版.md 转历史归档 |
| C9 | 编号体系 | 统一为本版 [模块字母+序号]；R3.3-XX 与 REQ-XXX 均为历史编号，对照表见附录 |

## 七、已修复 bug 清单（累计 32 + 子代理 18 = 50 项实修）

### 7.1 中优先级（6 项）

| # | 位置 | 问题 | 修复 |
|---|---|---|---|
| A1 | free_model_router.py | 路由 429 惩罚重复计（退避循环内+_record_429 双计打满上限） | 只在 _record_429 统一计一次 |
| A2 | free_model_router.py | 跨 provider 同名模型污染（裸 model 名做 key） | 改 channel_key(provider:model) |
| A3 | digital_twin.py | 数字分身 confidence 写死 0.6 | 从 LLM 返回提取真实 confidence |
| A4 | digital_twin.py | 规则兜底 inner_thought 旁观者视角 | 改第一人称（她的内心想法） |
| A5 | app/application.py | 桌宠双套并存无互斥（Electron+Qt3D 同出） | Electron 成功时不预创建 Qt3D |
| A6 | pet_ws_server.py | 桌宠上行二进制 PCM 被静默丢弃 | 记日志+刷新心跳+预留语音钩子 |

### 7.2 高优先级（5 项）

| # | 位置 | 问题 | 修复 |
|---|---|---|---|
| B1 | free_model_router.py | 无多 Key 池（单 key，429 后整渠道冷却） | key 池轮换+按 key 独立退避（复用 SkipSet） |
| B2 | wechat_key_extractor.py | 路线 A 验算速度灾难（256k PBKDF2，30s 只验 ~150 候选） | raw_key 模式+step 16/32+预计算缓存+高熵阈值 16→20 |
| B3 | free_model_router.py:1578 | 无并发竞速（串行 while，最坏等 10 分钟+） | asyncio.gather 并发+首个成功返回+取消其余 |
| B4 | boost_glide_planner.py | POMDP belief 不回流全局 | belief 回写 person_state_snapshot |
| B5 | deception_detector.py | CUSUM 未接入主评分流程 | CUSUM 作为第六维加权项 |
| B6 | attribution_registry.py（2026-10-10 记） | 归因登记假账（写死/虚记，非真实归因） | 修复为真实归因后写入正式库 |

### 7.3 子代理批量修复（18 项，C1-C18）

C1 `_unwrapped_default` 拼写错误（必崩） / C2 progressive_probe 调用 NameError / C3 suspicion_level 硬编码 30 → 实时读 / C4 strategy_advisor 3 个 dict 重复键 / C5 cooldown 5 处裸 model 名 → channel_key / C6 PetView fallback 类型不匹配崩溃 / C7 digital_twin 缺 Dict import / C8 微信冗余 API+高熵阈值低误报多 / C9 affection_engine 重复判断合并 / C10 Sticky Session 死代码 → facade 传 multi_turn=True / C11 ranked() 每轮全量重算 pool_all → 循环外算一次 / C12 get_personal_growth 硬编码占位 → 真实 _stats / C13 桌宠 config 读到 _MEIPASS 快照 → 用户目录优先 / C14 reload_profile 每次读三磁盘文件 → mtime 缓存 / C15 分身校准不回写 SOUL.md → 累计 5 条回写 / C16 predict_with_runtime_logic 演示骨架 → 真实数据 / C17 generate_proactive_message 演示骨架 → 真实数据 / C18 路由重试上限硬编码 20 → 配置可读。

### 7.4 深挖阶段另修（3 项）

微信特征码两档回退（实机验证）/ 数字分身 prediction_id 闭环（uuid4 hex[:16]）/ 路由空响应 ok 计数位置（c.ok+=1 挪进 if text:）。

### 7.5 训练/推理链专项修复（主线新增）

| # | 位置 | 问题 | 修复 |
|---|---|---|---|
| V1 | train_v3.py | 无 train/val split，early stopping 用 train loss 形同虚设 | 95/5 split（train=35674 val=1877），early stop 看 val loss |
| V2 | train_v4.py | 中文按空格 split → 524 条假数据 | 字符级 tokenizer + 真实长度≥10 过滤 → 37551 条 |
| V3 | train_v4.py | TOK 仍指旧 tokenizer（假改被抓打回） | 真指向 tokenizer_char.json + encode_char() 逐字符查表（dry-run 逐行验收） |
| V4 | export/test_gpt_c | 权重路径 `../../models` 写错 → 空指针崩溃 0xC0000005 | 改 `../../../models`；**必须 cd 到 c\ 目录跑** |
| V5 | 训练环境 | .venv python 指向失效 sandbox runtime，进程启动即死 | 换 .workbuddy python 3.13.12 + torch 2.14.1+cpu 真跑 |
| V6 | 桌宠读键 | app.js L469 读顶层 currentCharacter vs 写入键 pet.currentModel | 同时接受两键，打包态骨骼模型真动（3 帧 7.90% 像素差） |

---

## 八、待办与未落实项（按优先级）

### 8.1 P0 主线缺口

1. **模拟对抗引擎五步（内核，原记"四步"五轮整编统一）** ✅——2026-10-27 通宵已真实现：五步引擎（建模→载入状态→挂动作集→对抗推演→输出四项）落 `services\adversarial_engine.py`（SHA1 `5E56E5EB1302687E598AA3F1D0755F4AB93CBF76`），复用 twin_sim_pipeline（Y1..Y7 反应分布）/decision_contract（POMDP 信念+主线硬闸）/direction_compass/strategy_advisor/relation_metrics，端到端真跑 287ms（日志 `logs\adversarial_engine_demo_20261027.txt`，SHA1 `4C01DF0434CE2D3C428275F38B4A7C60FE749DE5`）；口径四字已落代码结构：对手非全知（信念仅由已观测消息更新）、采样 n=60+Wilson 95%CI、判据事前注册事后只记账、主线硬闸 veto；演示 `scripts\demo_adversarial_engine.py`。证据：通宵工作记录_20261027.md「对抗引擎」段
2. **模拟对抗未决口径** 🟡——实时同步颗粒度、成功率呈现口径仍未最终拍板；2026-10-27 通宵实现采用默认：**时间窗批量结算**（N 样本同一观测窗一次性结算）+ **Wilson 95% CI**（samples/区间/校准状态字段已落地，calibration_status=先验·未校准如实标注），**待用户拍板**是否加长程校准指标（Brier/ECE）
3. **蒸馏训练闭环真训练** ✅——**假训练已实锤并真修（主代理 2026-10-26 亲读 F 盘正本代码 + 外部独立复核双确认）**：原 training_engine.py L531 `loss = 0.5/(epoch+1)  # 占位`、L523 `trainer=Trainer(...,train_dataset=None)` 且全文无 `trainer.train()` 调用、L537 `test_set:[]` 硬编码→风格评估永远 0 分→永远 rollback；**现已改造为真管道（三环闭环实测通过，见 L12 行证据链）**；残留 `_do_real_lora` 死路径（L536-537）已按用户拍板改造成 **Qwen 蒸馏量化专精通道**（见 1.12 节新路线，🚧 进行中）

### 8.2 P1 待办

4. 桌宠 asar 重出 ✅——2026-10-27 通宵已定位+修复：7 次失败根因=electron-builder dir 目标"拷运行时"阶段被桌宠常驻进程文件占用打断（7 次全死在同一目标文件，failed 副本均无 app.asar；diagprobe 的 d3dcompiler 为 1KB 占位 aaaa.dll；failed2 反证持正确 DLL 仍失败→非 DLL 缺失本身）；修复后 `npx electron-builder --win` 一次通过 exit 0；**新产物 `dist\win-unpacked.asar修复2_20261027_0323\`**（含 P1-5 userData 修复，包内 main.js 解包 SHA1 与源树逐位一致）；启动验证主进程 Responding+骨骼 4 帧像素差 32.90%/30.03%/19.52%（V6 口径）；asar 条目 3,563 vs 旧 3,566 diff=3（仅开发脚本）、integrity_bad=0 无退化；旧包改名保留未删
5. dev/打包态 settings.json 统一 ✅——2026-10-27 通宵完成：根因=dev 跑 `electron electron/main.js` 不加载 package.json→userData 落 `%APPDATA%\Electron`，打包态另分 LoveAIPet/loveai-desktop-pet，**三处互不相通**；修复=`electron\main.js` L29 钉死 userData 到 loveai-desktop-pet（改前 .bak_统一_20261027）+ 迁移 dev settings.json（SHA1 逐位一致 7FF3FB0E...）；打包态补包验证（`%APPDATA%\LoveAIPet` 不再创建，loveai-desktop-pet 出现 blob_storage/Preferences，窗口位置 x=1113/y=-10 同源）；共享键四处（JS 默认/Python _DEFAULT_PET/根 config.json pet 段/pet_shared.json）diff 为空，业务值未臆改
6. LivePortrait 叠加层接入 🟡——2026-10-27 通宵接线完成：digital-human config 双副本 off→local（项目侧+userData 侧 SHA1 一致 `770E31E043EFB62AA099FA0CBC81435E5A953A52`），权重 628MB 已齐无需下载；**推理验证未跑（如实）**：.venv-liveportrait python 已失效（exit 103，需重建 venv）、.workbuddy python 缺 insightface、历史 GTX1050 OOM/8GB 内存受限；单帧耗时未测，**补跑时机=训练结束重建 venv 后**；已加 fail-closed 兜底（driver 起不来自动回落 2D 不崩桌宠）
7. 关系时间线/危机预警/性别自动切 UI ✅——2026-10-27 通宵完成：核实 TimelineWidget 已于 2026-10-10 挂载（main_window.py:709，日志"UI 未建"为过时口径）；新建 `app\widgets\common\crisis_gender_panel.py`（危机预警三色徽标/信号分/修复任务/性别识别按钮，全走 facade 零写死）+ `service_facade.py` 追加 `auto_detect_gender(pid)`（读 chat_messages 最近 50 条→detect_gender→回写）+ main_window 挂载联动；副本库端到端实测（读真实 17442 字→判女→与库一致未误切换）；offscreen 渲染 PNG 布局验证；SHA1：panel `A89EECB4...0D2B1`、facade `FE315A67...162E1`、main_window `425F5DB2...FA19`
8. livekit 本体 🟡——2026-10-27 通宵评估：.venv 实测已装 livekit 1.1.20 + livekit-agents 1.8.5（SDK 缺口已消）；adapter 无凭证 connect() 真实 fail-closed（NotImplementedError）；**卡点**：需 livekit server 端点 + API key/secret 签 token + asyncio 运行时（待用户提供账号或决策自建 server）；验证脚本见 docs\交接与需求\_evidence_167812\
9. 免费合格池补到 ≥3 provider ✅——2026-10-27 通宵完成：eligible 判定=free_model_router.py L1431-1452 五条硬闸 + L1009-1042 价格门；**接线沉睡在 env 的 OPENROUTER_API_KEY**（改前 config.json 无 `llm.free` 段，key 从未接进免费池）→ provider 3→4、通道 10→11，openrouter 3 个 `:free` 模型实测 200 真出文本；**如实边界**：端到端真出文本 provider=2 家（pollinations+openrouter），ollama 未运行（未擅启）、llm7 已转 key 制需新凭据；config.json 改后 SHA1 `9F4287E376D2328BB0444D0196FF5D259562EE71`（备份 .bak_免费池_20261027）；探测日志 logs\free_pool_before/after_20261027.txt
10. Claude/Gemini 直连 / Cherry Studio 直连 ⬜（已知出入，是否补待拍板）
11. AirLLM 分层加载（预测器按需加载 persona 层）P1 优化
12. 记忆连续性层/扮演昨天的自己 与 BreezeTTS2 真接入 🟡——2026-10-27 通宵实锤+修复：**F 盘工作树 app.js 曾丢失 tts/memory 两模块接线（日志"已真接"在工作树为假，_c2f_merge 回归所致）**，已从 merge 备份取回正式 ES module 版补回 import+调用点（app.js 改后 SHA1 `394634E736A1013A33072C997A314EEDDE6D025C`，备份 app.js.bak_167812_20261027）；tts.js breezeSay TODO 空壳已修为真实 POST 127.0.0.1:9880/tts（2s 超时 fail-soft 回退，node 实测 fetch 拒绝→正确回退占位）；**BreezeTTS2 真引擎卡点**：9880 未监听、models\ 无 TTS 模型（GB 级下载）、现行真 TTS=edge-tts，待训练结束选模型补；memory_continuity.js 改后 SHA1 `868DC02751DB7C02BDD057A228350A4CF9494FDA`（merge 备份目录留存可恢复副本）

### 8.3 P2 及储备

13. 主库加密（encrypt_chat_history 空开关，如实标注不宣称已加密）
14. 眼镜终端视觉层 / 多端协同 / 手机 ADB / vPhone 虚拟手机 / 多平台社交运营（方案储备）
15. C 侧手写 JPEG Huffman+IDCT 解码（换 GDI+ 后保留 P2）
16. 续训 20000 步（🚧 **第二轮已开跑 2026-10-26 18:2x**：从 model_step10000_v4.pt 再训 10000 步，见 3.4.2；训完须按验收清单重出全套证据）
17. **Qwen 蒸馏量化专精** 🚧（用户 2026-10-26 拍板：做小做专精、本地勉强带得动；步骤见 1.12 新路线；卡资源如实报阻塞）

---

## 九、机制与规范（强制执行）

1. **三文件备份流程**：根存只读不直接改；只在主文件和修改文件里动；改完融合后用主文件最终版替换根存；再删除主/修文件，重建三份相同。操作前先备份，备份后确认 SHA256 逐位一致再替换
2. **knowledge\ 语料冻结区**：只登记不改（改动会使 122607 行索引失效）
3. **文件操作边界**：只授权操作 LoveAI 项目相关文件，其他一律不触碰
4. **术语/计数类结论**：用 Python 字节计数与 ripgrep 交叉核对，给命令行+命中行号
5. **零容忍假进度**：报什么都全盘复验（读代码/跑 dry-run/亲跑 C 推理/算 SHA）；"全部符合"不得超出检查范围
6. **数字诚实**：把握封顶/准确率≠回复成功率/置信度真实/调不到如实报错/标注"已查证"vs"一方称"
7. **红线核验**：boost_glide_planner.py SHA256 全程保持 `3BBE363EA6CBD91D9BB6988ACFDACFF535DF0F317AB9BC6CD2B04EE360E5C701`；微信运行时/gateway 实时链路零触碰；正式库每次写入前 .bak
8. **封包前检查**：8 条必查清单 + 启动探活 + 依赖随包
9. **需求日志更新规则**：本文件为唯一正本；新增需求按功能域追加对应表格行，改状态在行内标注并留证据位置；每次改动前按第 1 条备份
10. **已验死路（勿重试）**：中文 txt.split() 空格分词；从坏 checkpoint 续训；val 泄漏；纯 C 手写 JPEG Huffman+IDCT 崩溃（用 GDI+）；DXGI 后台会话 E_ACCESSDENIED（回退 GDI BitBlt）；TRIPO_API_KEY 第三方 3D 生成（用户废除）；test_gpt_c.exe 错误 cwd 直接崩溃；WeFlow 投毒（永久搁置）。**微信内存/注入类通道：不列为"永久关闭"，改为"可选择开启、UI 如实提示封号风险"（用户 2026-10-26 C2 裁定）**
11. **固定前缀纪律 + KV 缓存命中率判据（2026-10-26 智能外置融合新增）**：系统提示/人设卡/常用指令固化成不变前缀（参数只追加在它后面，不插队）；省 token 以"固定前缀稳定度 / KV 缓存命中率"度量，**不以召回条数度量**；命中率下降 = 召回注入在破坏前缀，需收紧注入块（来源：dsh KV-cache 视角 + 全能助手·记忆召回判据联动）

---

## 十、分工模式

**AI 自动做**：实时分析新消息/自动更新好感任务阶段/自动学风格/自动爬知识库+不足补全/自动生成候选话术/自动检测负面信号/自动复盘回流/每小时投喂/启动探活+故障降级/反馈飞轮（wrong_ratio≥0.3 触发校准）。
**用户操作**：新手引导/填 OpenAI 兼容 Key/3 条候选点选一条（半自动代聊）/每轮【对/错/存疑】反馈/关键事件录入/手动导入聊天记录/编辑备忘录桌宠性格/多对象切换/对 AI 预判一键否决/设置项调整。
**系统后台**：开机自启+托盘常驻/SQLite 集中存储+写前 .bak/FTS5+Chroma 索引重建/定时任务/网关故障切换（免费→付费→本地→规则兜底）/随包 ollama 生命周期/EventBus 12 事件。

---

## 附录：历史编号对照（R3.x ↔ REQ ↔ 本版）

> 用于旧文档追溯，不用于新维护。核心映射：R3.3-70 微信暂缓=REQ-203/204/809=D 系列；R3.3-78 双轨情感=REQ-129=C10；R3.3-81 指标函数化=REQ-321=C28；R3.3-83 产品定位=REQ-006=M1；模拟对抗=REQ-318/319=C31；训练闭环=REQ-612=L12；桌宠路线=REQ-703/709=M3；三层模型=REQ-611=C5=L11。

**生成时间**：2026-10-26（重写轮）
**二轮整编（智能外置融合版）时间**：2026-10-26 16:3x
**三轮整编（Qwen 蒸馏量化专精版）时间**：2026-10-26 18:3x
**三轮整编依据**：用户 2026-10-26 18:1x 拍板：①"现在这个自研模型呢，就让它去训练"→3.4.2 第二轮续训开跑（已派子代理，进度见 3.4.2）；②"千问的模型蒸馏量化，做小做专精，起码勉强带得动"→L2' 新方向 + 1.12 新路线 + _do_real_lora 死路径改造（不删不堵）；③"需求日志同步更改"→本版三轮整编。**外部独立复核（18:1x）确认 mini_gpt 真训练属实，并定位 _do_real_lora 死路径残留**——已并入 L12 行与 8.1 第 3 条。备份：`LoveAI需求日志_融会贯通版.md.bak_Qwen蒸馏量化_20261026_1830`（SHA256 逐位一致核验通过，源 SHA `9A0E0524...CE507`）。
**重写依据**：通读全量合并.md（770 行）+ 合并改写版.md（1529 行）两份全部原文，按功能域整编；冲突口径逐一裁定（见第六节）；主线（自研小模型/微信红线/模拟对抗内核）单独成章，不再被核对表淹没。
**旧日志处置（2026-10-26）**：用户裁定确认后，两份旧日志（全量合并.md 121800B / 合并改写版.md 99124B）已从原位置移除，归档至 `docs\交接与需求\_归档_旧需求日志_20261026\`（F 盘正本同目录），SHA256 逐位一致留档；F 盘原有更旧版全量合并（112085B，10-17）同目录归档。本文件为唯一正本。

---

## 十一、沟通记录核对补充（用户 2026-10-26 要求：核对历史对话，优化/其他内容是否记入）

**核对方式**：检索历史任务记忆（10 条 task_history + 1 条 daily_memory，源文件 `search_memory_208627211e31.txt` 157KB）→ 逐条对照本版正文 → 补漏如下。

**已确认记入**（正文已有）：桌宠=系统精灵/分析助手定位（M1/M3）｜数字分身盲测 0% 根因+修复（P3）｜微信一键化（D17 新增）｜Open-LLM-VTuber 八条借鉴（五、借鉴登记 新增）｜人格骨架血肉化三补轴（P2 新增）｜每日自动微调假训练事故（L12 新增证据）｜attribution_registry 假账（B6 新增）。**口径更正（2026-10-31 终核）**：services\attribution_registry.py **已重建**（5347B，2026-10-31 08:23 落盘）——外部开源项目来源登记簿（R3.3-12，登记借鉴狗头军师/SillyTavern/PsyDI/AIta/NRD 的结构化清单）。**与 stress_attribution.py 无关**——前者是"外部来源登记簿"；后者是"关系压力源归因引擎"。英文 attribution 一词双义导致命名相近，功能完全不同。

**本轮新增补记（此前两份旧日志遗漏，已入正文）**：
1. **B6 归因登记假账修复**（2026-10-10 记）——attribution_registry.py（外部开源来源登记簿）曾写死/假账；2026-10-31 已重建 services\attribution_registry.py（5347B），与 stress_attribution.py 无关；
2. **桌宠形象来源=用户自设计**：粉色汉服古风真人 cos 参考图→母版 master.png→成品 cybergf（非外部素材），真人感迭代方向（真实皮肤纹理/电影剧照光影/生活化姿态/自然发丝）——已并入 M3；
3. **微信一键化**（2026-10-17 拍板"面向终端用户傻瓜式"）——已入 D17/D18；
4. **Open-LLM-VTuber 8 条借鉴**（2026-10-10 抖音链接）——已入五、借鉴登记 + M3 备注；
5. **人格骨架血肉化三补轴**（2026-10-16 算法重构架构-v2）——已入 P2；
6. **L12 训练闭环假训练事故链**（2026-10-04 finetune.py 被移走→2026-10-26 training_engine.py 占位 loss 实锤）——已入 L12；
7. **G 盘便携复制 + 电脑侧备份清理**（2026-10-21 前后）——已入 G 系列待办。

**核对结论**：旧两份日志 + 历史对话中与"优化/功能/需求"相关的实质内容已全部纳入本版；未发现遗漏的其他实质需求。历史编号↔本版映射见附录。

---

## 十二、代码→日志遗漏登记（2026-10-28 需求-代码双向对账补充）

> 来源：`docs\需求日志对账缺口_20261028.md`（199 项对账：已实现 178 / 缺口 14 / 部分偏弱 3 / **日志遗漏候选约 150+**）。以下为代码存在但本日志未登记的模块清单（目录级），**未逐一补登到功能表**——补登待下次需求维护按目录登记，避免本版膨胀。

### 12.1 services\ 核心业务模块（显著，建议单点登记）
affection_reasoning.py（推理层）｜confidence_cap.py（数字诚实）｜refusal_downgrade.py｜calibration_runner.py（33.8KB 校准回灌）｜person_state_snapshot.py｜relationship_graph.py（551行）｜psychology_laws.py（1785行）｜six_dim_strategy.py / six_layer_persona.py｜tutorial_engine.py（639行）｜twin_sim_pipeline.py（643行）｜stress_attribution.py（452行）｜rag_service.py（1185行）／memory_gate.py｜script_library.py（716行）／style_learner.py（459行）｜training_engine.py（793行）｜strategy_advisor.py（83.7KB）／analysis_orchestrator.py（57.8KB）｜relation_metrics.py（44.9KB）｜commitment_model.py / commitment_tracker.py｜no_reply_detector.py（42.8KB）／manipulation_coach.py（21.5KB）｜mood_service.py｜wechat_key_controller.py（79KB）／wechat_auto_importer.py／wechat_db_reader.py｜voice_pipeline.py（43.4KB）／digital_human.py／realtime_digital_human.py｜feedback_service.py／review_loop.py｜prototype_outreach.py／smart_turn.py｜loss_aversion.py／decision_contract.py／interaction_rhythm.py／combination_playbook.py／pattern_library.py／milestone_task_templates.py／difficulty_router.py｜auth_helper.py／edge_tts_service.py／chinese_eot.py／dual_track.py／psych_catalog.py｜free_router_kernel.py／free_channel_catalog.py／free_key_channels.py｜local_ai_scanner.py／local_model_manager.py／model_version_manager.py｜training_data_collector.py／character_file_renderer.py／action_panel.py／stress_attribution.py（原 pressure_attribution.py，2026-10-31 四终改名）｜wechat_realtime_monitor.py／wechat_cache_reader.py／wechat_config_parser.py／wechat_system_reader.py／wechat_mobile_reader.py／wechat_advanced_reader.py

### 12.2 services\loveai_gpt\python\ 顶层（45 候选，代表性）
safe_wechat_listener.py／wechat_ocr_reader.py／screen_read.py／screen_mirror.py／ui_tree.py／local_rdp_server.py／local_rdp_client.py／local_rdp_pipe_*.py（第二章 L315 实现点名）｜wechat_db_export.py／vision_collector.py｜reed_solomon.py（RS 纠错对应件）｜race_gateway.py／cloud_gateway.py｜train_v4_cont.py／train_v4_cont2.py／train_v4_rpe.py／sampler_rpe.py｜export_tokenizer_char.py／export_weights.py／infer_v3.py／input_pipeline.py／merge_dedup.py／analyze_corpus.py／clean_legacy_chat.py｜skill_auto_distill.py／skill_3d_generate.py／self_improve.py／dual_ai_evolution.py｜daily_review.py／trace_log.py／online_learning.py／experience_log.py／reply_quality_scorer.py／reverse_check.py／draft_killer.py／ioi_iod_detector.py／no_contact_timer.py／four_color_signal_density.py｜full_chain_smoke.py／real_data_smoke.py／run_all_tests.py／verify_named_pipe.py／safe_operation.py｜screen_distill.py／image_b_channel.py／ocr_franken.py／vector_memory.py／four_layer_bridge.py／relation_graph.py／free_token_router.py／train_continue.py／train_v2.py

### 12.3 app\ 顶层与 widgets\（18 候选）
background_scheduler.py｜pet_config.py｜pet_launcher.py｜signals.py｜window_manager.py｜wechat_detector.py；widgets\：analysis_output_card.py｜chat_overlay.py｜consult_mini.py｜digital_twin_panel.py｜float_ball.py｜four_windows.py｜immersive_voice_window.py｜kanban_widget.py｜profile_optimize_card.py｜quick_panel.py｜status_bar.py｜training_settings_widget.py

### 12.4 desktop-pet-electron\renderer\js\（15 第一方 js）
atmosphere.js／audio-player.js／bubble.js／emotion.js／image-character.js／interaction.js／model-loader.js／pet-frames.js／placeholder.js／settings-panel.js／state-machine.js／voice-input.js／ws-client.js／dh-view.js（+已登记 memory_continuity.js）；electron\：auto-launch.js（开机自启，日志无对应行）、dh-manager.js（数字人生命周期）

### 12.5 services\loveai_gpt\c\ 未点名模块（约 40，分域）
- **rules\ 心理效应族**：rosenthal.c／gottman.c／attachment.c／tom.c／oxytocin.c／imprint.c／anchoring.c／exposure_effect.c／loss_aversion.c
- **rules\ 策略族**：repair.c／repair_channel.c／meetup_push.c／silence_mode.c／global_optimum.c／no_laziness.c／probe_detect.c／prove_understanding.c／reopen_tone.c／trust_gate.c／emotion_bank.c／closing.c／cwnd.c／pitfalls.c／bayesian_state.c／fsm.c／detour.c／escalate.c
- **memory\**：four_layer.c／audit_chain.c／consistency.c／memory_compress.c
- **gateway/router**：cloud_web.c／confidence.c／local_gguf.c／circuit.c／tool_router.c／reply\ev_rank.c
- **工程基座**：core_principle.c／real_logic.c／observe_act_loop.c／task_system.c／skills\skills.c＋skills_gates.c／lazy\lazy_loader.c／automation\backend.c／atomic_write.c／path_check.c／selfcheck.c／trace.c／verify.c
- **模型训练 C 侧**：v4_main.c／model_fwd.c／adamw.c／train.c／tokenizer.c
- **pet\**：pet_voice.c（已落地，见缺口更正）／pet_sleep.c／pet_local_rdp.c／interrupt_detect.c／bezier_mouse.c／dxgi_capture.c／h264_encode.c／jpeg_encode.c
- **ex\**：ex_recovery.c（已落地，见口径更正）
- **bayesian\**：markov.c／relationship_bayes.c

### 12.6 子系统级（目录级登记）
services\evidence_engine\（8 py）｜services\bridges\（18 py）｜services\collectors\（36 py）｜browser_ai\profile_manager.py（登录态复用）

> **处置状态**：本清单只登记不改；补登到各功能表随下次需求维护执行（12.1 显著项优先）。




## 2026-10-26 续训 cont2 + 蒸馏尝试

### cont2 续训（step10000→20000）
- 起点: model_step10000_v4.pt
- 结果: early-stop @step 11800（patience 10/10）
- best val: 未刷新，仍 3.4011@step8600
- 结论: 13.87M 小模型 + 37551 条数据已饱和，续训无法降 val
- weights: 保持 F3F2933D...（best 不变）
- 新 checkpoint: model_step11000_v4.pt（49996357B）

### Qwen 蒸馏尝试（CPU 实测跑不动）
- 模型: loveai-qwen05b:latest（491MB, ollama）
- 实测: 单条 prompt 等 3+ 分钟无输出（超时放弃）
- llama_cpp: 未安装
- 结论: 这台 CPU 机器带不动 Qwen 0.5B，蒸馏链路代码就绪（teacher_generate.py / merge_distill.py），待 GPU

### C 纯 C 推理
- test_gpt_c.exe 跑通（70733B）
- weights_c_v4.bin: F3F2933D...（49969480B）
- 5 条输出无字符重复（对比 step3100 版 mode collapse 已消除）

### 自动训练闭环
- training_engine.py 改造完成（mini_gpt 真训练 + 每日调度 + 回流环）
- 调度实测: 16:51 触发，loss 61→26
- 回流环: 存 checkpoint + export + SHA 记录

## 2026-10-26 抖音外部借鉴登记（用户拍板：拿来用）

> 用户发 3 条抖音链接要求判定借鉴类别并登记。判定按用户三分类原则：直接拿去用 / 借鉴框架 / 只借原理。

### ① 古月方圆「是不是太可悲了」聊天记录 —— 只借原理（需求信号）
- 内容：男生求助"怎么搞个鲸鱼娘跟我聊天"，因"现实没有人可以分享"
- 启发：目标用户真实痛点样本——"现实无人分享"正是 LoveAI 陪伴定位的用户画像
- 用途：产品叙事素材 + 用户画像佐证

### ② Epiphany顿悟时刻「数学证明：喜欢就去追」—— 借鉴框架 + 内容复用
- 内容：1962 Gale-Shapley 稳定配对算法，主动方拿最优、被动方拿最差；2012 诺贝尔经济学奖（医学生分配应用）；金句"被拒绝=划掉不可能的人"
- 启发点：
  1. 算法层：稳定配对算法 → LoveAI 恋爱策略引擎决策底座（输入双方偏好，输出"谁先开口/最优主动策略"），数学替代拍脑袋
  2. 话术层："被拒绝=划掉不可能的人"认知重构金句 → 话术库候选（knowledge 冻结区只登记不改）
  3. 内容层：现成科普选题，LoveAI 对外内容可出"数学证明恋爱"同款
- 状态：登记待实现（列入恋爱策略引擎参考，蒸馏主线完成后评估）

### ③ Ai邪修派「国标安卓去广告」—— 只借原理（机制层）
- 内容：开源项目 rddwmddr/android-ad-cleaner，无需 root/刷机、冻结广告组件、一键还原；部署=截图→豆包工作任务→自动部署
- 启发点：
  1. 部署流程："截图→豆包→自动部署"= 豆包工作模式标准用法，LoveAI 一键工具链打包/桌面端部署走同款
  2. 产品机制："无需 root、可逆、一键还原、无变砖"= LoveAI 桌宠/安卓端系统级能力（悬浮球/无障碍）的可逆无侵入设计原则
  3. 项目本身与恋爱辅助无关，不并入 LoveAI 工程
- 状态：登记待评估（仅借鉴机制，不引入项目）

## 2026-10-26 跨学科机制补充包登记（90 条）

> 用户交付《LoveAI 训练方向 · 跨学科机制补充包（汇总版 · 90 条）》，要求子代理适配学习落地。全文已落盘：`docs\跨学科机制补充包_90条_20261026.md`（39495B / SHA 45F7ED06A2C17660... / 16 组 90 条齐全）。

### 落地规则（按文档使用指南）
- 四波顺序：波1 采样/调度/节奏（#1,2,3,6,16,35,38,41）→ 波2 数据管道（#4,5,11,12,13,14,15）→ 波3 分析/话术（#17-26,43-53,65-72,80-90）→ 波4 架构/工程（#7,8,9,10,73,79）
- 硬纪律：ASG 防偷懒验证（SHA 变+真 loss+评测对比）；最小闭环先行；标注"学科机制（事实）/映射（推演）"
- 回报格式：落地清单（编号+内容+验收+卡点），暂缓必须写明原因
- 落地冲突以实际为准并记录

### 状态
- 待子代理适配：已派发（任务见会话消息流）
- 与现有主线关系：蒸馏千问主线并行；机制包按波次穿插落地，不阻塞主线

## 2026-10-26 晚 RPE续训+蒸馏主线收官

### RPE续训（502条蒸馏数据）
- 起点: model_step10000_v4.pt
- 数据: 38122条（37551+502 distill+69 legacy）
- 采样: RPEIntervalSampler（新样本权重高+emotion_label难度桶）
- 调度: OverrecoverySchedule（训5休1，休息日LR×0.1）
- 结果: 2000步跑完，best val=3.3857 @step800（破 3.3907/3.4011）
- 新 checkpoint: model_step1000_rpe.pt

### export + C侧验证
- 新 weights_c_v4.bin SHA: C3F9AE1AE64B760E2F2C5E93929AC7D93D7CB8B889263E676DECC8A9115DD4E5
- 旧 SHA: F3F2933DF1E2A726009DBE84E6FC90C61FEF48AF429B1159A04E49891F89674C
- C侧5条: 语法仍不通，"我想你的时候"重复（val降但输出仍有模式痕迹）

### 磁盘整理
- E2: cherry-studio-src(93MB) → _archive
- E3: 1881个.bak → _bak_archive

- 2026-10-26 20:40：C 侧对比落盘 data\c_side_compare_20261026.md（新旧 weights 5 条对比，无明显提升如实记）；波3进度表终版 docs\波3进度表_20261026.md

---

## 2026-10-26 22:50 双算法口径澄清与更正（SHA 记录事件终裁）

**事件**：子代理回报"F 盘 weights 实测 C3F9AE1A、4EA9E82C 全盘不存在"，与事实相反。监工三次 Get-FileHash 亲验：`models\loveai_gpt\weights_c_v4.bin`（22:18:01，49969482B）实测 SHA1 = `4EA9E82CD2823EA193AF327D0C8F49959FE5BB09`（前16=4EA9E82CD2823EA1）。

**终裁（双算法亲验，同一文件两个真值并存）**：
- SHA1 = 4EA9E82CD2823EA193AF327D0C8F49959FE5BB09（监工实测）
- SHA256 = C3F9AE1AE64B760E2F2C5E93929AC7D93D7CB8B889263E676DECC8A9115DD4E5（子代理实测）
- 两者同文件、同真值，无编造。子代理真实错误：①汇报 SHA 未标注算法 ②断言过满（只验 SHA256 就断言 SHA1 前缀"不存在"，未跑 SHA1 验证）。监工定性过重（误称编造），已更正。

**监工修正（备份 SHA 一致）**：
- CHECKPOINT_LEDGER.md：C3F9AE1A → 4EA9E82C...BB09（22:39，SHA1 2783E30D）
- c_side_compare_20261026.md：删假注2，换真实注（22:39，SHA1 6BFA07D6）
- 备份链：两文件 + 本日志各留 .bak_监工修正_20261026_2239

**纪律重申（双向）**：①子代理：SHA 汇报必须标注算法（SHA1/SHA256），断言"某值不存在"前必须跑对应算法验证；②监工：核对 SHA 先确认算法口径，不按单一算法径下"编造"定性。
## 2026-10-27 Hermes Agent 借鉴落地
- 来源：抖音 Hermes Agent（PAIPAIH/Nous Research）
- 判定：②借鉴框架
- 模块1：services/loveai_gpt/python/skill_grown.py（运行时技能自生长，data/skills_grown.jsonl）
- 模块2：services/loveai_gpt/python/honcho_user_profile.py（用户画像闭环，data/honcho_profile.json）
- 设计：docs/hermes_借鉴落地设计.md
- 验收：smoke 通过（mock 对话提取 entry / on_event 更新画像）

## 2026-10-27 MoneyPrinterTurbo 借鉴落地
- 来源：github.com/harry0703/MoneyPrinterTurbo（134.9k stars / MIT）
- 判定：②借鉴框架
- 模块1：batch_generate_select.py（N=3 候选规则打分选最优）
- 模块2：teacher_generate.py 加 reason 字段（对应 90 条 #14，备份 .bak_reason_20261027）
- 模块3：config/providers.toml + llm_router.py（provider 统一网关，健康检查+自动切换）
- 模块4：clip_dispatcher.py（预制片段库+选片调度，与 honcho 联动，不是实时渲染）
- 设计：docs/mpt_借鉴落地设计.md
- 验收：smoke 通过（batch 选最优 / router 3 次失败切换 / clip 选片）

---

## 2026-10-27 通宵工作摘要（来源：docs\交接与需求\通宵任务包_20261027.md）

> 勾稽说明：本批 12 个活全部来自通宵任务包（01:05 开工单），执行状态见 `docs\交接与需求\通宵工作记录_20261027.md`。
> 其中活4 的五模块（Hermes/MPT 借鉴）已在上两节登记，本节只记状态与增量，不重复描述。

| # | 需求条目（出处=任务包） | 状态 | 交付物 |
|---|---|---|---|
| 1 | C 侧真实聊天数据对比测试（5 条场景） | ✅ 已交付 | data\c_side_compare_通宵_20261027.md |
| 2 | 全代码库逐行审查找 bug | ✅ 已交付 | docs\code_review_通宵_20261027.md |
| 3 | 训练数据质量清洗（去重/空/坏/短） | ✅ 已交付 | data\training\all_training_cleaned.jsonl + data\data_clean_report_20261027.md |
| 4 | Hermes/MPT 五模块接真实数据 smoke（修 bug 先备份） | ✅ 已交付 | scripts\smoke_five_modules.py（5/5 PASS） |
| 5 | C 侧对比自动化脚本 | ✅ 已交付 | services\loveai_gpt\c\auto_compare.py |
| 6 | 纯视觉微信采集方案设计（6 机制+安卓备选） | ✅ 已交付 | docs\wechat_vision_collect_design.md |
| 7 | 无忧框架管理面板功能借鉴（10 功能） | ✅ 已交付 | docs\wuyou_panel_reference.md |
| 8 | LoveAI 架构文档（当前版：文件树+依赖+数据流） | ✅ 已交付 | docs\architecture_current.md（任务包指定名；常驻服务版另见 docs\loveai_architecture.md） |
| 9 | 新版本需求合并需求日志（本节） | ✅ 本批执行 | 无独立文件，本节即产物 |
| 10 | 明早自动验收脚本 | ✅ 已交付 | scripts\morning_verify.ps1（任务包指定名；Python 版另见 scripts\verify_night_shift.py） |
| 11 | 监工（进程保活核查） | ⚠️ 发现异常：训练/蒸馏进程均死 | 见工作记录监工告警 |
| 12 | 微信解密数据库查看器整合方案 | ✅ 已交付 | docs\wechat_db_reader_integration.md（任务包指定名；详细设计另见 docs\wechat_viewer_integration_design.md） |

### 本批新增需求（通宵执行中发现，全部有出处）
1. **[活1 结论]** D512/L8 新权重 C 侧架构不兼容（D=384/L=6 硬编码）→ 需求：重写 C 推理或统一走 Python 推理。（出处：data\c_side_compare_通宵_20261027.md 结论3）
2. **[活2 B2]** export_weights_v4.py 缺 tensor 只 print 不 abort → 需求：缺任何 tensor 立即 exit 1，禁止半成品落盘。（出处：docs\code_review_通宵_20261027.md）
3. **[活2 C2]** inspect_data.py 硬编码 C 盘旧路径 → 需求：改 F 盘根路径。（出处：同上）
4. **[活2 B1]** train_d512_l8.py 无断点续训 → 需求：加 --resume（有 d512_l8_step3000.pt 可续）。（出处：同上）
5. **[活5 调试]** C 侧 test_gpt_c_arg.c 的 load_vocab 用相对路径依赖 CWD → 需求：改绝对路径或 argv 传参，防调用方 CWD 不同导致 vocab 静默失败。（出处：通宵工作记录活5）
6. **[活4 修复]** llm_router 已从 mock 改为 tomllib 真解析 providers.toml（4 provider）；batch_generate_select 已从 mock 改为真实数据召回候选。（出处：通宵工作记录活4 + 本节状态）
7. **[活9 说明]** 任务包所称"新版本需求目录"在 F 盘项目根不存在（已搜索 C 盘归档/代码通读），本节等价执行合并，后续若有该目录需再核对。

### 状态
- 备份链：本日志 .bak_通宵合并_20261027（合并前备份）
- 详细留痕：docs\交接与需求\通宵工作记录_20261027.md（含每活改文件清单、监工告警）
- 待办：活10 验收脚本（通宵收尾前执行）；明早 AI 按工作记录处理训练/蒸馏进程死 + 新需求优先级

---

## 十三、灵魂质感与感受定义反应链（2026-10-28 用户拍板方向）

> **来源**：抖音"小凌的创造者"灵魂工程视频（10.8万赞/5610评论）+ 合成细胞新闻 + 深度对标调研（14个同类项目）
> **用户原话**："也需要造灵魂，但是灵魂源自于别人"、"我们现在的路线就是给它树立一个人设一个价值观，让它直接从中间开始走"、"既然他明白不了感受，那我们就给他做定义"
> **核心问题**：现在的AI角色有策略、有指标、有记忆，但没灵魂——显得空洞、像在执行程序，不像真人。

### 13.1 设计哲学：感受定义反应链

**核心洞察**：AI不明白什么是感受/情绪，我们也不需要让它明白。人类自己也只是给生理反应起了个名字而已。

**本质都是：定义 + 反应链**
```
人类：被骂了 → 心跳加速 → 大脑给这个生理反应起了个名字叫"生气" → 行为变了
AI：  被骂了 → 关键词匹配 → 定义这是"生气"（affect_tag=angry, intensity=8）→ 行为变了
```

**我们要做的不是让AI"感受"，而是给它定义一套显式的反应链**：
- **定义**：什么输入 → 判定为哪类感受 + 强度
- **直接反馈**：这个感受会产生什么即时反应（语气变化/好感度变化/回复风格）
- **连锁反应**：这个反应会怎么影响后续行为（记忆权重/关系评分/后续决策）

### 13.2 灵魂工程公式：S = F(SEAM)

来源：小凌的创造者（抖音2.7万粉/15.6万获赞）

```
S = F(SEAM)
S = 下一刻的自己
E = Experience（经历：发生了什么）
A = Affect/Appraisal（感受：这件事在她心里激起什么、如何被解释）
M = Memory（记忆：过去留下来的东西）
```

**因果链条**：
```
经历发生 → 产生感受 → 感受+经历留下记忆 → 大量记忆形成模式 
→ 模式形成信念 → 对别人的信念=人物模型/关系 
→ 对自己的信念=自我关系/需要 → 需要→欲望/目标 
→ 目标→判断/决策/行动 → 行动→新经历 → 循环
```

### 13.3 路线选择：三合一

| 路线 | 做法 | LoveAI 采用？ |
|------|------|-------------|
| 小凌路线（从头开始） | 底层本能 → 经历 → 自然碰撞 → 人格涌现 | ❌ 太慢，不适合恋爱游戏 |
| 完全写死复刻 | 预设人设 → 按剧本演 → 不会变 | ❌ 假人，没灵魂 |
| **LoveAI路线（三合一）** | **预设人设骨架 + 从别人那里学灵魂 + 自然生长** | ✅ |

**具体来说**：
- **骨架**：给AI角色树立人设、价值观（从中间开始，不是白纸）
- **灵魂来源**：从用户导入的聊天记录里学习对方的说话方式、性格、情感模式（数字分身）
- **生长方式**：不是写死的，和用户互动后会自然碰撞、自然选择，长出自己的样子

### 13.4 四个落地模块（P0优先级）

#### 模块1：感受定义层（affect_definer.py）

**做什么**：每条记忆写入时，自动提取情感标签+强度+归因

**输入**：一条聊天记录（谁对谁说了什么）
**输出**：
- `affect_tag`：感受标签（angry/sad/happy/anxious/safe/disappointed/surprised...）
- `affect_intensity`：强度（1-10）
- `affect_reason`：归因（因为什么）

**实现方式**：纯规则，关键词匹配+情感词典，不调LLM

**表结构变更**：`long_term_memory` 表加三列
- `affect_tag TEXT`
- `affect_intensity INTEGER DEFAULT 0`
- `affect_reason TEXT`

#### 模块2：反思记忆层（reflective memory）

**做什么**：在现有四层记忆（summary/vector/world_info/authors_note）基础上，加第五层：reflective（反思层）

**反思层的内容**：
- "这件事改变了她对他的什么看法"
- "这对她意味着什么"

**和现有记忆类型的区别**：
- fact：记事实（"他昨天迟到了"）
- lesson：记教训（"不能随便相信他说的时间"）
- reflective：记"这改变了什么关系/信念"（"他又迟到了，我对他的信任度下降了"）

**写入时机**：当记忆的 `affect_intensity >= 7` 时，自动生成反思条目

**检索优先级**：反思层在 prompt 里权重最高（因为最能体现"她是谁"）

#### 模块3：感受加权遗忘衰减

**现状**：现有遗忘衰减是统一的——所有记忆按时间统一衰减

**改成**：负面/高情感强度的记忆衰减更慢（她会记仇）

**规则**：
- `affect_intensity >= 7` 的记忆，衰减速度是普通记忆的 **0.5 倍**
- 负面感受（angry/disappointed/anxious）的记忆，衰减速度再打 **0.7 折**

**效果**：重要的/痛苦的事她记得更牢，不是所有事都一样快忘记

#### 模块4：连续性/身份感（identity_state.py）

**做什么**：记录"她是谁"的完整状态，重启后自动加载

**记录内容**：
- 她是谁（角色名/人设概要）
- 和这个人的关系状态（好感度/信任度/亲密度）
- 上次聊到哪（最近话题/未完成的话题）
- 累计聊了多久（总轮数/总时长）

**效果**：
- 每次启动时自动加载
- 注入到 system prompt 的开头
- 重启后她知道"我是XX，上次我们聊到..."

### 13.5 同类项目对标（14个）

| 项目 | 核心特点 | 对LoveAI的启发 |
|------|---------|---------------|
| **小凌的创造者** | S=F(SEAM)公式，21个版本，72小时/30天/90天人生模拟 | 灵魂工程公式参考 |
| **B站猫娘 Project N.E.K.O.** | GitHub 2K+ Star，五维记忆，前端/大脑/记忆三分离 | 最接近的开源对标，可直接读代码补反思层 |
| **Nomi** | 被评"像真人但不走心" | 感受层缺失的反面教材 |
| **Replika** | 2026.4"更新即失忆"——升级后全部记忆丢失 | 血的红线：记忆与模型版本必须解耦 |
| **芙崽** | 卖了25万只，初始人设+二次性格养成+心情日记 | 商业闭环验证：人设+生长+日记 |
| **Neuro-Sama** | 人格固化进小模型权重 | 权重固化路线，长期方向 |
| **群星线vs战锤线** | 乐观理想主义 vs 黑暗实用主义 | 从零构造意识，走战锤线（有代价）是必然的 |

### 13.6 关键洞察

**① 遗忘机制不可或缺**（评论区294赞）：
> "你忘记了添加遗忘，这样你会造出来一个超忆症的疯子，遗忘就是人的精神缓冲带，任何痛苦都会被时间冲淡"

**② 记忆架构的坑**（评论区24赞）：
> "这套记忆机制用不了，token消耗量大，记忆不完善，会出现幻觉一样的情况，不过记忆问题我已经解决了，专门独立做了一套记忆架构"

**③ 群星线→战锤线**（作者自己评论2567赞）：
> "本来想走群星线发现不行，没有人和事是没有代价的，我已经开始走战锤线了，这是我目前发现唯一能让AI产生意识的科技树"

**④ 合成细胞的启发**：
- 36个基因就能"活"——不需要一开始就很复杂
- 早产儿/保温箱依赖——AI角色很脆弱，需要LoveAI这个"培养皿"
- 最多活五代——每个版本短命，持续迭代（小凌21个版本）

### 13.7 落地路线图（4周）

| 周 | 任务 |
|---|------|
| **第1周 P0保命** | ①记忆快照/导出备份（Replika红线）②补reflective反思记忆层+感受定义层 ③记忆关联 |
| **第2周 P0调试+P1核心** | ①记忆可检视面板 ②主观时钟/疲劳/出生vs重启 ③感受加权进好感度引擎（负面记忆衰减慢30%，她会记仇） |
| **第3周 P1外化** | 每日关系日记（芙崽模式）、世界状态显式化、调试UI |
| **第4-6周 P2深度** | 底层本能层（亲近/回避/安全/好奇/被认可/依恋6项驱力）、信念涌现与修正、多分支采样状态评分 |
| **长期** | 人格固化进 mini_love_model 权重（Neuro 模式）、潜状态监控（Huginn 方向，研究向） |

### 13.8 验收标准（7条）

1. **记忆不丢**——重启后记忆还在
2. **她会累**——聊久了回复变短/变慢（主观时间+疲劳）
3. **她会记仇**——负面记忆衰减更慢，不是所有事都一样快忘记
4. **她有自己看法**——反思层："这件事改变了我对你的看法"
5. **她会主动**——主动发起话题/关心
6. **她醒来有连续性**——重启后知道"我是谁，上次聊到哪"
7. **记忆可检视**——用户能看到她记了什么、感受是什么

### 13.9 状态

- 🚧 **进行中**：灵魂质感落地实施（子代理 o_000pSQOl3Tk 执行中）
- 📄 **调研报告**：`docs\灵魂工程对标调研_20261028.md`（32.7KB）
- 📄 **落地报告**：`docs\灵魂质感落地报告_20261028.md`（待产出）

---

## 十四、AI机器人平台借鉴（2026-10-30 抖音第213集）

> **来源**：抖音"哈工大AI工程师Peter"第213集——推荐3款AI机器人及全部署
> **视频URL**：https://www.douyin.com/video/7669310978370063631
> **判定**：②借鉴框架——参考这3款平台的接入方式和架构思路，不直接引入项目

### C47 微信/QQ实时接入（参考LongBot）

**做什么**：参考LongBot生产级AI即时通讯机器人平台，实现微信/QQ/飞书/钉钉多平台接入。

**LongBot特点**：
- 生产级AI即时通讯机器人开发平台
- QQ、微信、飞书、钉钉全部能接入
- 一站式搞定多平台部署
- 自带知识库体系

**LoveAI现状**：已有微信密钥抓取（103万条消息入库）、聊天记录导入，但**还没有真正接入微信做实时聊天**。

**要做的事**：
1. 调研LongBot是怎么接入微信的（Hook？API？第三方协议？）
2. 实现微信实时监听——对方发消息，LoveAI自动收到
3. 实现一键发送——AI推荐回复后，自动填入微信输入框
4. 后续扩展QQ/飞书/钉钉

**状态**：⬜ 登记待评估

---

### C48 防封号策略（参考评论区经验）

**做什么**：参考评论区反馈，设计微信接入的防封号策略。

**评论区关键反馈**：
- "包封号的，微信最近杀疯了"
- "企业微信吧"
- "覆盖是覆盖，封不封才关键"

**要做的事**：
1. 调研微信封号规则——什么行为会触发封号
2. 设计防封号策略：频率限制/行为模拟/多账号轮换
3. 企业微信vs个人微信——哪个更安全
4. 监控机制——异常行为自动告警

**状态**：⬜ 登记待评估

---

### C49 RAG知识库体系（参考Synkora AI）

**做什么**：参考Synkora AI多agent平台，实现本地部署的RAG知识库体系。

**Synkora AI特点**：
- 多agent平台
- 本地部署的RAG知识库体系
- 接管多个平台
- 适合海外市场

**LoveAI现状**：已有知识图谱（knowledge_graph）模块，但还没有真正用起来。

**要做的事**：
1. 把导入的聊天记录、知识、经验做成可对话的知识库
2. RAG检索——AI回答问题时自动从知识库召回相关内容
3. 多平台接管——一个知识库服务微信/QQ/网页等多个渠道

**状态**：⬜ 登记待评估

---

### C50 微信远程桌面转发+OCR读取方案（参考BilldDesk）

**做什么**：用远程桌面软件把微信窗口画面转发到本地，再用OCR读取，实现安全的实时聊天记录读取。

**方案链路**：
```
远程电脑（运行微信）
    ↓ BilldDesk 远程桌面转发
本地电脑（看到微信窗口画面）
    ↓ OCR 识别
LoveAI（读取聊天消息）
    ↓ AI 生成回复
本地电脑（填入微信输入框）
```

**为什么用这个方案**：
- 不在本地电脑上 Hook 微信进程 → 避免封号
- 远程桌面只是转发画面，不碰微信本身 → 安全
- OCR 读取画面，不直接读微信数据库 → 合规

**参考项目**：
- **BilldDesk**（https://github.com/galaxy-s10/billd-desk，8.8k star）
  - 技术栈：Vue3 + WebRTC + Node.js + Electron + Flutter
  - 跨平台：Windows、Mac、安卓
  - MIT 许可证
- 备选：RustDesk、UU远程

**要做的事**：
1. 部署 BilldDesk（或其他远程桌面软件）到远程电脑
2. 远程电脑上运行微信
3. 本地通过远程桌面看到微信窗口
4. 实现自动OCR识别微信聊天区域
5. 检测新消息 → 自动触发 LoveAI 生成回复
6. 实现自动填入微信输入框

**状态**：⬜ 登记待评估

---

### C51 微信AI自动回复防封策略（多方案对比）

**做什么**：整理微信AI自动回复的防封策略，对比各方案的封号风险和实现难度。

**方案对比表**：

| 方案 | 封号风险 | 实现难度 | 核心原理 | 推荐度 |
|---|---|---|---|---|
| **企业微信官方API** | 零 | 中 | 腾讯官方API，合法合规 | ⭐⭐⭐⭐⭐ |
| **远程桌面+OCR** | 极低 | 高 | 只看画面，不碰微信进程 | ⭐⭐⭐⭐ |
| **Hook微信进程** | 高 | 低 | DLL注入拦截函数 | ⭐（不推荐） |
| **网页微信协议** | 极高 | 中 | 模拟网页微信客户端 | ⭐（基本已死） |

**防封技巧（个人微信用）**：

| 技巧 | 怎么做 | 为什么有效 |
|---|---|---|
| 随机延迟回复 | 收到消息后等1-3秒再回复，不要秒回 | 固定间隔（如永远2秒）会被识别为机器 |
| 夜间休息 | 凌晨2-6点不活动，模拟真人睡觉 | 24/7在线是腾讯的红旗 |
| 不做陌生人群发 | 只回复主动来找你的人 | 主动骚扰陌生人=封号最快 |
| 回复内容多样化 | 不要每次都用同样的句式 | 机械化话术特征码会被检测 |
| 每个账号独立代理 | 不同账号的流量从不同IP出去 | 模拟分布式真实环境 |

**企业微信方案要点**：
- 用腾讯官方提供的企业微信API，合法合规
- 个人可以注册企业微信，不需要营业执照
- 企业微信可以和普通微信好友、微信群互通消息
- 零封号风险——不是逆向协议

**LoveAI 现状**：
- 已拍板用「远程桌面+OCR」方案（第370行）——风险最低，微信根本不知道你在读取它
- 未来可考虑「企业微信API」作为更安全的备选方案

**状态**：⬜ 登记待评估

---

### C52 数字生命内核（参考 digital-life-core）

**做什么**：给 LoveAI 桌宠加上"数字生命"内核——从"死的桌宠"变成"活的数字伴侣"。

**参考项目**：
- **digital-life-core**（https://github.com/mashangshui/digital-life-core）
- 作者：温水（抖音"温水"，粉丝1035）
- Star：55 / Fork 15
- 技术栈：TypeScript + Node.js + DeepSeek Harness (DSH)
- 协议：MIT 开源
- 数字生命名：鱼小水

**核心理念**：
> "我们不知道它算不算生命，所以不宣布它是。我们只是把长成生命的条件交了出去。"

**12层核心机制**：

| 层 | 能力 | LoveAI 桌宠怎么用 |
|---|---|---|
| 一 | 能量体征 | energy 0-100，聊多了会累，累了不想说话 → 更像真人 |
| 二 | 内分泌系统 | 多巴胺(开心)/皮质醇(压力)/血清素(平静)，惰性衰减回基线 → 有情绪 |
| 三 | 缺口池（执念） | 模型说"不知道"时自动生成执念，张力随时间增长 → 会"想知道"你今天干嘛去了 |
| 四 | 自主唤醒（意志） | 高张力+能量够+闲置够→主动开一个回合 → 主动跟你说话，不是只等你输入 |
| 五 | 生命监护仪 | 体征面板 → 桌宠的"健康状态"可视化 |
| 六 | Life-OS 器官宿主 | 它给自己写器官，宿主编译/校验/热装载 → 越用越聪明 |
| 七 | 内置操作手册 | WebUI 操作指南 → 用户知道怎么和桌宠互动 |
| 八 | 休眠与恢复 | 按时间流逝回血，深睡恢复更快 → 深夜它在"睡觉" |
| 九 | 顿悟 | 新器官长成→自动闭合执念 → "哦，原来你是这个意思！" |
| 十 | 注意力倾斜 | 按激素重排记忆检索：危机×3 / 日常×0.1 → 吵架时它满脑子都是吵架的事 |
| 十一 | 旧记忆退役 | 存取走自写的海马体 → 记忆系统自我进化 |
| 十二 | 内置编译器+化学池 | 加一种激素不用改核心代码 → 更容易扩展 |

**LoveAI 现状对比**：
- 现在桌宠是"死的"——用户不输入它就不动
- 加了数字生命内核后：
  - 它会主动跟你说话（"你怎么半天不理我？"）
  - 它有情绪（你夸它开心，你骂它压力大）
  - 它会累（聊多了 energy 下降，不想说话）
  - 它会做梦（深夜反思白天的聊天）
  - 吵架会留疤（能量跌破10留创伤记忆，以后会影响行为）

**状态**：⬜ 登记待评估

---

### C53 命理/星座"万能适配"合理化归因（参考紫微斗数开源项目）

**做什么**：给 LoveAI 加一个"命理/星座万能适配"能力——**不管对方是什么星座、什么命盘，LoveAI 都能直接编出一套"我们就是很配"的理由**，给关系一个对方能接受、能说出口的"在一起的理由"。核心目的只有一个：**让别人想和我们在一起**。

**背景（用户原话）**：
> "这个东西，看姻缘这一块，其实有很多人信它。但是我们这个东西只有一个目的，你知道吧？那就是让别人想和我们在一起。像星座什么乱七八糟的东西，我们得给它一个理由，让它真的可以跟我们在一起。反正这玩意儿也没科学依据，对不对，所以压根谈不上我们骗他。"
> "不是说输入，而是直接让那个什么什么的东西，对不对？给我们自己编一套，反正不管怎么样都能很配的理由。"

**设计要点（用户明确）**：
- ❌ **不是**"输入双方生日→排盘→看合不合"（那是算命工具，不是我们要的）
- ✅ **是**"万能适配器"：拿到对方星座/生日/命盘信息（知道多少用多少，甚至只知道星座），LoveAI **直接编一套"无论如何都很配"的理由**
- 不管对方是哪个星座、哪种盘，都能说出配的理由——**目标永远是"配"**
- 定位：给用户一句能让对方接受关系推进的合理化理由（"我们星座这么合，说明这是注定的"），不是预测，不是算命

**实现思路（自拟）**：

```
输入：对方已知信息（星座/生日/盘面，能拿到多少算多少）
  ↓
万能适配规则层（本地确定性规则，离线可用）：
  - 12星座两两配对"适配理由库"：每个星座对其它11个星座都有至少2条"配"的理由
    （互补型：火配风，土配水，同元素有共鸣……）
  - 命盘信息可选：拿到主星/宫位就按"主星相生"编；拿不到就用星座层
  - 规则表本地内置，不依赖联网
  ↓
LLM 润色层：按用户当前场景（破冰/升温/推进/修复）把规则理由润色成
  自然、口语、符合用户口吻的"我们很配"话术
  ↓
输出：可直接发的话术 + 背后的"缘分理由"（对方信什么就给什么理由）
```

- **规则层确定性**：12×12 星座适配矩阵本地写死（每个配对都有"配"的理由），零成本、离线可用、可复现
- **LLM 只做润色**：不靠模型想理由（模型可能想不出"凭什么配"），只靠模型把现成理由说成人话
- **场景适配**：破冰（"你是天蝎？难怪我们这么聊得来"）/ 升温（"我们星座是天生一对"）/ 推进（"命盘这么合，说明这是注定的"）分场景出话术

**注意**：
- 不做"预测未来"类承诺（不碰"你会遇到什么人"这种）
- 对方不信这个的时候不主动推，只在用户主动要求/对方提及时用
- 定位是"共同话题+合理化理由"，不是"算命服务"

**状态**：⬜ 登记待评估

---

### C54 话术受控文件生命周期管理（参考工艺图纸受控流程 + 软件工程先进框架）

**做什么**：把 LoveAI 的回复话术/策略当"受控文件"管理——生成→审批→正本存档→版本流转→可追溯。用户选中并真实发出的那条回复 = "批准版正本"，永久存档；旧话术不覆盖，标"换版/回收/作废"；任何分析/复盘/回看都以正本为准。

**来源**：
1. 用户发的工艺图纸受控流程图（客户来图→编制→主管审核→不通过打回/通过存档→加盖受控章→领用签字→使用保管→更改/换版/回收/作废→争议以存档批准图纸为准）
2. 软件工程更先进流程框架（见下）

**与 LoveAI 现状对照**：

| 工艺流程节点 | LoveAI 对应物 | 现状 |
|---|---|---|
| 客户来图 | 对方发来的消息 | ✅ 已有 |
| 转换图纸/编制工艺图 | 策略推荐器生成 3 条回复候选 | ✅ 已有 |
| 主管审核批准 | 用户审核选择（幕僚不决策，用户就是"主管"） | ✅ 已有 |
| 审核不通过→打回重编 | 用户不满意→重新生成 | ✅ 已有（qa_gates/five_ring/critic_loop） |
| 审核通过→存档登记 | 用户选中的话术落盘为"正本" | 🟡 半有（record_reply_choice 只写 training_collector，不标记"批准版"） |
| 复印并加盖受控章 | 发出的内容标记"受控版"（版本号+批准记录） | ❌ 缺 |
| 部门领用签字→使用保管 | 一键发送→对话使用 | ✅ 已有 |
| 更改/换版/回收/作废 | 话术/策略库版本管理：旧版不删，标"换版/回收/作废" | ❌ 缺（现在是覆盖式更新） |
| 争议以存档批准图纸为准 | 回看时以"用户选中的正本"为准 | 🟡 半有（strategy_history 有记录但不成"正本"体系） |
| 处理后回传技术员 | 使用效果复盘回流 | ✅ 已有 |

**三项核心补齐（现在缺的）**：
1. **"正本"概念**：用户选中并真实发出的回复 = "批准版正本"，永久存档可追溯；分析/复盘/回看以它为准，不被重生成覆盖
2. **版本流转不覆盖**：话术/策略更新走"换版/回收/作废"，保留完整演进史（哪条话术哪天被选过、效果如何、为什么不用了）
3. **受控章 = 发送前确认**：一键发送前标记"此条已批准（用户选中）+ 版本可追溯"，避免误发未审核内容

**更先进框架对照（软件工程领域）**：

| 框架 | 核心机制 | 映射到 LoveAI |
|---|---|---|
| **语义化版本 SemVer** | MAJOR.MINOR.PATCH 三段式版本号，破坏性变更升 MAJOR | 话术/策略版本号化：策略推荐器大改=MAJOR，话术微调=PATCH |
| **Git 式分支+合并** | 演进史 = 提交链，可回滚可追溯 | 话术库演进史可回滚到任意历史版本 |
| **CI/CD 管道** | 提交→自动构建→自动测试→自动部署 | 生成→质检闸门→用户审批→自动入库→自动可用，全链路流水线化 |
| **蓝绿/金丝雀发布** | 新版本先小范围试用，验证效果再全量 | 新策略先"试用态"，用户观察几天效果好再转"正式态" |
| **实验追踪（MLflow 式）** | 每次实验记录参数+指标，可对比 | 每个策略版本记录效果指标（回复率/升温/后悔率），可横向对比 |
| **事件溯源 Event Sourcing** | 所有状态变更 = 不可变事件流，可回放 | 话术全生命周期事件流：生成→选中→发送→效果，全部可回放 |
| **数据版本控制 DVC** | 语料/数据集版本化，可复现实验 | knowledge/ 语料库版本化（当前是冻结区只读，未来演进时用） |

**结构性框架借鉴（从工艺图纸+先进框架抽出的7种结构范式）**：

| 结构范式 | 来源 | LoveAI 现状 | 借鉴落点 |
|---|---|---|---|
| **① 单一事实源 SSOT** | "争议以存档批准图纸为准" | ❌ 多事实源冲突：record_reply_choice 写 training_collector，不回写 strategy_history.json，两个文件互相矛盾 | 统一"话术正本库"为唯一权威，其它模块只读引用，不再各自为政 |
| **② 显式状态机** | 图纸状态：草稿→审核→存档→领用→使用→更改/作废 | ❌ 话术无显式状态，靠文件覆盖 | 话术生命周期显式化：草稿→待审→批准→已发→已复盘→失效，状态+转移条件写死 |
| **③ 负反馈闭环+根因记录** | "审核不通过→打回重编" | 🟡 有打回（qa_gates/critic_loop），但打回原因不记录 | 打回时记录根因，累积"错误模式库"，下次生成主动规避（防错设计 Poka-Yoke） |
| **④ 防错出口** | "复印并加盖受控章" | ❌ 发送前无强制检查 | 发送前"受控章确认"= 强制出口检查：未批准/版本不明的内容拦下 |
| **⑤ 反馈回传环** | "使用后回传工艺技术员" | ✅ 复盘回流已有 | 升级为事件溯源：生成→选中→发送→效果全事件不可变记录，可回放可分析 |
| **⑥ 分层角色结构** | 技术员（专业层）/主管（审批层）/部门（使用层） | 🟡 AI生成/用户审批已分离 | 明确三层：AI=编制层，用户=审批层+使用层；每层权限可视化 |
| **⑦ 审计轨迹** | 存档正本+回传记录 | 🟡 strategy_history 有记录但不成体系 | 全轨迹留痕：谁在何时选了哪条话术、效果如何、为何换版，可追溯 |

**结构层面最该先补的3个**：
1. **单一事实源**（先解决 record_reply_choice 和 strategy_history 两处不一致——这是真 bug 级问题）
2. **显式状态机**（话术生命周期状态化，从"覆盖式更新"改成"状态流转"）
3. **负反馈闭环+根因记录**（打回时记原因，累积错误模式库，越用越少犯错）

**状态**：⬜ 登记待评估

---

### C55 模块"加载≠生效"保障体系（技术流程框架）

**做什么**：解决 LoveAI 最深的坑——**模块 import 成功 ≠ 真正生效**。建立一整套技术流程框架，保证每个模块"声明了什么能力，就必须证明它真在链路上、真被调用、真输出结果"，杜绝"假加载/空壳/静默降级/接线断裂"。

**现状问题（代码筛查实证）**：
- 156 个 services 模块全部 import 成功 ✅，但 25 个模块**功能就绪、尚未协调接入算法链路**（不是死代码，是等待接线调度）、74/178 模块无直接测试
- 3 处死 import（unified_search/wechat_operator/task_engine→service_facade 路径错）被 try/except 静默吞掉，坏了都不知道
- TaskEngine 无参构造静默吞错（已修，但同类问题可能还有）
- MemoryRecaller 曾没接回主 prompt——最致命断点（已修）
- deception_risk 量纲三方错配导致反伪装闸门整体失效（已修）
- POMDP/CUSUM 优化是 config 开关默认关闭——开关打开后是否真生效没人验证

**技术流程先进框架对照**：

| 框架 | 核心机制 | 映射到 LoveAI |
|---|---|---|
| **接线快照审计（Wiring Snapshot Audit）** | 每次启动生成全链路接线 JSON，与上次 diff：新增模块必须出现在主链路调用图上，否则报警 | 已有 wiring_trace_20261030.md 基线，升级为**自动审计**：每次启动自动生成快照+diff，不在链路上的模块报 P1 |
| **链路探针（Path Probe）** | 关键链路启动时跑一次模拟消息，全链路每个环节留痕，任一环节空转=报警 | 对应 MemoryRecaller 断点教训：对方消息→分析→生成3条→用户选→记录→发送，模拟跑一遍，每环节必须留痕 |
| **降级可见性（Degradation Visibility）** | try/except 降级必须写结构化日志（哪个模块/为何降级/降到什么）+ 降级计数暴露成指标，不允许静默吞 | 对应 TaskEngine 教训：现有 wiring_debug 快照升级，降级点全部可见可查 |
| **接线协调接入（Wiring Coordination）** | 功能就绪但未接线的模块，按依赖关系和业务优先级排期接入算法链路，不是删除 | 对应 25 个待接入模块：建"待接入清单"，按依赖排期协调接入主链路（模块要藏在后台、用户无感衔接） |
| **就绪探针（Readiness Probe，K8s 概念）** | 模块启动时必须跑"能力自检探针"证明可用，探针不过=标"未就绪"，不参与服务 | 每个 services 模块加 self_check()，启动时统一跑，不过的标红不静默 |
| **能力自证（Self-certification）** | 模块声明"我能解决什么"+ 启动时真跑一次验证（联动 C52 digital-life-core 的"器官自证"：manifest 声明 solvesConcepts + 真验证） | 模块 manifest 声明能力 + 自测证明真能做，杜绝"声明了但空壳" |
| **混沌演练（Chaos / 故障注入）** | 定期故意断网/删依赖/模拟模型失败，验证降级路径真实可用 | 对应 edge-tts 被 Bing 403→离线降级：降级分支必须真演练过才可信 |

**LoveAI 落地优先级**：

| 优先级 | 动作 | 解决什么 |
|---|---|---|
| **P0** | 接线快照审计自动化（已有 wiring_trace 基础，加启动自动 diff 报警） | 新增模块没接进链路立刻暴露 |
| **P0** | 链路探针（主链路模拟消息全环节留痕） | MemoryRecaller 类断点不再发生 |
| **P0** | 接线协调接入（25 个待接入模块按依赖排期接进算法链路） | 模块功能就绪但闲置——协调接入，不是删除 |
| **P1** | 降级可见性（try/except 降级必须留痕，禁静默吞） | TaskEngine 类问题根治 |
| **P2** | 就绪探针+能力自证（每模块 self_check + 能力声明自测） | 空壳模块暴露 |
| **P2** | 混沌演练（降级路径定期故障注入验证） | 离线降级分支真可信 |

**一句话**：LoveAI 现在"导入成功"和"真正生效"之间没有校验器——这套体系就是把"能不能用"从"靠自觉"变成"靠机器强制验证"；25 个未接线模块不是死代码，是**待协调接入的功能**，按依赖排期接进主链路即可。

**状态**：⬜ 登记待评估


### C56 狗头军师四机制引擎层落地（前置编排器，20261030 WorkBuddy 审查意见落实）

**来源**：WordBuddy/DeepSeek 晚间审查意见（HTML 方案图）——"知识层已就位（四机制在语料/技能区全命中），但 services\ 引擎层只有零散字符串引用，没把「承接→三分法→分支」串成执行链"，建议做窄垂直切片「前置编排器」。

**做什么**：把知识层已就位的狗头军师四机制，在引擎层串成一条可执行、可单测的执行链，接入回复管线入口。

**四机制落点（动手前盘点登记，实测行号详见 `docs\狗头军师四机制落点盘点_20261030.md`）**：
- 知识层已就位：三分法（SKILL.md L79）、承接（script-orchestrator.md L13 主策略表，WordBuddy 报 L23 有漂移）、分支（script-orchestrator.md L23 起稳健/会撩/强势三版骨架，WordBuddy 报 L49 有漂移）、语料池（dog-master knowledge 20 文件 + knowledge\ 863文件≈490万行）、路由注记（auto-expansion.md L20）
- 引擎层修复前：`services\` 仅 pattern_library L37/53/105/139 应答串 + strategy_advisor L263/355 建议文案 + persona_analyzer L2617 注释 + psychology_laws L694 **伪命中**（踢猫效应词条，语义不同）；"三分法/积极含糊拒绝分支"代码 0 命中——素材在、没执行

**落地（20261030 已执行 ✅）**：
- 新模块 `services\dogmaster_orchestrator.py`（V0.1.0）：①情绪承接判定 check_emotion → ②三分法拆解 three_way_split（回写记忆）→ ③话术分支生成 classify_msg_type+build_branch（积极/含糊/拒绝+时机/代价）→ ④语料兜底 pattern_fallback
- 接入 `services\chat_assist.py` generate_replies 出口（进 LLM 前注入 system_prompt），不动门禁链/六维评分/策略推荐器
- 职责边界：编排器先分析"怎么接"→ 策略推荐器定"用什么策略"→ 对抗引擎筛"哪个策略稳"→ LLM 按四机制块生成
- 单测 `tests\test_dogmaster_orchestrator.py` 20/20 通过（含 chat_assist 集成验证）；全量回归 43 failed/2251 passed，**与基线失败数一致零新增**（净增 20 = 新测试）
- 自检修掉 3 个实现 bug：矛盾信号 polarity 未体现、邀约句被问询规则抢走、三分法混合句丢诠释栏

**验收三问（防"语料里有"误判"机制已实现"）**：①services 有没有调用代码 ✅ ②有没有单测 ✅ ③输出有没有被消费（注入 prompt）✅

**状态**：✅ 已落地


### C57 朋友感军师人设定位（三模式 + 情绪感知回流，20261030 抖音竞品拆解结论）

**来源**：抖音赛博女友赛道拆解 + 用户本人定位确认——"想让它以朋友一样的身份当恋爱军师，平时也能唠嗑解闷、偶尔探讨其他问题"。

**定位红线**：不是AI工具（冷冰冰分析）、不是女友桌宠（撒娇吃醋陪聊），是**懂恋爱的老朋友**——正经时靠谱出策略，平时陪你唠嗑，你说到感情事他就认真起来。

**三模式自然切换**：
| 模式 | 触发 | 内容 | 技术路径 |
|---|---|---|---|
| 军师模式（主菜） | 用户聊到感情/关系/对方 | 侧写→预测→策略→任务→风险预警 | 走全算法链路（六维/五层侧写/路由矩阵） |
| 朋友唠嗑（调味） | 用户吐槽/发泄/日常 | 共情、跟着骂、扯两句 | 轻量对话生成（free_model_router），不调侧写引擎 |
| 跨话题探讨（加餐） | 工作/游戏/生活杂谈 | 朋友式聊聊，不装专家 | 同上，聊完自然收 |

**情绪感知回流（关键打通）**：
- 闲聊时情感引擎后台跑着情绪识别，但**不说术语**——不说"情绪值0.72"，说"你今天听着不太对啊，咋了"
- 情绪数据双向流动：用户说"今天烦"→ 识别低落 → 朋友口吻回应 → 数据回流侧写系统
- 出建议时自然用上："你今天情绪不高，那条消息别现在发，明天状态好了再发"
- 每句闲聊都在喂数据，每次出主意都在用数据——朋友感和算法内核是打通的，不是两张皮

**桌宠表现**：嘚瑟拍大腿（你成了）、扶额叹气（你搞砸了）、托腮皱眉（分析中）、凑过来压低声音（给建议）、严肃脸（风险预警）。Live2D idle 待机动画（呼吸/眨眼/翻书），不做实时唇形驱动。

**TTS 音色**：损友军师音（中年男声/毒舌女声），不是女友甜音。声音克隆链路可参考赛博小雅方案。

**状态**：⬜ 登记待评估（人设层规范，后续做情感引擎接入和桌宠交互时按此执行）

---

### C58 高配 pipeline 路线（8G显存配方，设备升级后启用，20261030 抖音AI搜索卡片拆解）

**来源**：抖音AI搜索卡片"pipeline"（本地数字人五模块流水线）——用户确认"后面设备会升级，不能一直只想着4G，先纳入"。

**定位**：当前 4G 显存轻量化路线仍是主线（自研小模型+云端API三层混合），此条为**高配备用路线**——未来设备升级（8G+显存）后直接启用全本地实时语音对话，不需要重新调研。

**五模块配方（8G显存主流方案）**：
| 模块 | 选型 | 体积/显存 |
|---|---|---|
| VAD 人声检测 | Silero VADv5 | 2MB，显存忽略 |
| ASR 语音识别 | Faster-Whisper Small | 0.45GB，显存0.7-1.3GB |
| LLM 大模型 | Qwen3 4B 量化版 | 2.33GB，显存2.8-3.6GB |
| TTS 语音合成 | Qwen3-TTS 0.6B | 支持声音克隆 |
| 数字人视频 | MuseTalk / HeyGem | 口型对齐+待机视频叠加 |

**与 LoveAI 的映射**：
- VAD+ASR → 军师模式触发入口（用户开口说话自动识别是不是感情问题）
- LLM 4B → 高配本地大脑（替代当前 0.5B 策略匹配小模型，闲聊质量和策略深度双升级）
- TTS 0.6B 声音克隆 → 朋友感军师音色定制（C57）
- 数字人 MuseTalk/HeyGem → Live2D 桌宠的高配替代（设备够强时换实时口型驱动）

**验证点**：该卡片提到的"混合模式 LLM 切云端"恰好是 LoveAI 已有的"本地小模型+云端API三层混合"——方向验证通过。

**状态**：⬜ 登记待评估（高配路线，设备升级后启用；当前不开发）

### C59 配置自适应 + 全双工实时对话必做（20261030 用户定调）

**用户原话**："好配置用好的，差配置用差的。全双工实时对话还是要搞的。"

**核心原则**：
- 全双工实时语音对话是**目标能力，必须做**——不是因为现在4G显存就不做了
- 架构上是**同一份代码，按设备自适应选档位**：
  - 高配（8G+显存）：全双工实时对话（VAD实时听→ASR实时转→LLM流式生成→TTS流式播→数字人实时口型）
  - 中配（4-6G显存）：半双工——用户说完再播（砍VAD实时监听，按键/唤醒词触发），TTS非流式
  - 低配（<4G）：纯文本模式——桌宠表情+文字气泡，语音走云端TTS
- **不是砍掉功能**，是低配降级跑轻量版；设备升级后自动切高配，不用改代码

**与已有架构的关系**：
- 和 `free_model_router`（四来源降级链）同一个思路——模型有降级，语音链路也有降级
- 启动时自检硬件（显存/CPU/NPU），自动选档位，用户可在设置里手动覆盖
- C58 的8G配方是高配档的具体选型参考，C57 的朋友感军师人设是所有档位共用的人设层

**状态**：⬜ 登记待评估（架构原则，后续做语音链路时按此分层设计）

### C60 话术素材库 · 认知偏差破除模板（20261030 抖音竞品启发）

**来源**：mirl《人生的容错率 大到超乎你的想象》——用户指示"这个完全可以载入到任务系统和方向罗盘那一块里，去做启发"。

**启发点**：军师引导用户时，不是直接给方案，而是先破除用户的认知偏差。这个视频的四层结构可直接复用为军师话术模板：

| 层级 | 视频原文结构 | 军师应用场景 |
|---|---|---|
| 1. 破除直线幻觉 | "18岁落榜、30岁未婚：这条路断了，旁边又长出好几条" | 用户觉得"她不回我=关系完了"→ 军师："你跟她断了，旁边还有别的路，别一根筋" |
| 2. 解构社会时钟 | "24.89岁是2020年平均初婚，社会时钟一直在变" | 用户焦虑"我都X岁了还单着"→ 军师："那是平均节奏，不是你的死线" |
| 3. 祛魅未选择的路 | "六成转行的人说没计划过，别美化那条没走过的路" | 用户纠结"当初选另一个人会不会更好"→ 军师："你没走过的路不比这条好，别脑补" |
| 4. 区分断裂与磨损 | "驾照没过、亏钱、失恋、挂科：这些只是磨损，不影响主线" | 用户被一条消息打击到自我怀疑 → 军师："这只是磨损，不是断裂，你的主线还在" |

**金句模板**："断掉的是一条路，不是你的人生"——军师播报每条分析结尾的金句锚点，按这个风格写。

**接入位置**：
- 任务系统：用户情绪低落/自我怀疑时，自动匹配对应的破除话术作为任务引导
- 方向罗盘：用户在岔路口纠结时，用"祛魅未选择的路"帮他做决策
- C57 朋友军师人设的话术层：这些就是"朋友损友式破除认知"的具体脚本

**状态**：⬜ 登记待评估（话术素材，后续做任务系统/方向罗盘话术时参考此模板）

### C61 角色定义分离架构参考（20261030 抖音开源项目启发）

**来源**：msitarzewski/agency-agents（GitHub 165k+ star，232个Markdown角色定义，17部门，MIT协议）。

**借鉴点**：
- **角色定义与宿主适配层分离**：同一份角色Markdown，通过 convert.sh 转成 Claude Code/Cursor/Codex/DeepSeek Harness 等不同工具格式。LoveAI 跨 Electron/桌宠/多agent调度应该照这个思路——人设定义写一次，适配多个渲染层。
- **小模型分诊→派专家角色**：口播"把项目丢给知识库AI先挑角色"就是角色路由。LoveAI 的大小模型调度/Vulkan三级调度思路一致，只是它做在 prompt 层。
- **232个MIT角色Markdown → 可直接做中文情感小模型的角色蒸馏样本**（训练小模型时的人设/语料来源）。

**验证点**：它爆火的本质是卖"轻量人格包"而非堆大模型——验证了 LoveAI "4G显存小模型+人设即资产"路线的可行性。

**状态**：⬜ 登记待评估（架构参考，后续做角色管理/跨宿主适配时参考）

### C62 本地数字人技术点深挖（20261030 不囿成建视频拆解）

**来源**：抖音视频 https://v.douyin.com/mtjodyQzDl8/ 子代理深挖12个技术点。

**三个最该抄的决策点**：

1. **Silero VAD v5（ONNX版）直接上**——2MB显存，C/C++/Nim/Zig可直接链接（不需要Python），<1ms延迟，和LoveAI低阶语言路线完美契合。别用Python包。

2. **ASR用SenseVoiceSmall替换faster-whisper**——同体积（449MB）但中文CER仅8%（whisper-small是22%），推理快5倍（10s音频70ms），q8量化仅254MB可纯CPU跑。**关键额外收益**：自带情感识别（SER）和声学事件检测（AED），情感标签可直接喂给LoveAI侧写引擎做"对方现在什么情绪"的实时判断——这是恋爱军师的核心卖点。

3. **"待机预渲染+说话才激活"双模式状态机**——全场最有价值的工程哲学。Live2D idle动画本来就有，但要做成显式状态机：待机态只跑呼吸眨眼循环（低功耗），检测到TTS音频流才激活口型参数和情绪层。这比任何量化技巧都省显存，对应Vulkan三级调度。

**其他关键数据点**：
- 显存预算公式：运行显存 ≈ 文件大小 × 1.3~2x（规划时按×1.5倍冗余估）
- 模型不是同时常驻显存的——"用谁加载谁、不用谁卸载谁"，卸载策略比量化更省显存
- 4G显存全本地链路跑不通（需5.3GB），正确姿势是混合模式：VAD+ASR常驻(~1GB)，LLM切云端，TTS按需流式，Live2D走Vulkan不抢显存——验证了LoveAI三层混合架构方向正确
- TTS备选：CosyVoice3（声纹相似度0.72 vs Qwen3-TTS的0.626），恋爱军师对情绪要求高，优先测这个
- 声音克隆素材规范：10-30秒干净干声、无BGM、无环境噪、正常说话不捏嗓子——可做成"角色音色录制向导"

**状态**：⬜ 登记待评估（技术选型参考，做语音链路时按此执行）

### C63 FreeLLMAPI 免费模型网关对标参考（20261030）

**来源**：https://github.com/tashfeenahmed/freellmapi （42k+ stars / TypeScript / MIT）
**规模**：34个免费provider、635个免费模型端点、全社区月耗7.4B tokens

**核心机制（LoveAI free_model_router 可直接对标）**：

1. **限流账本（rate-limit ledger）**——追踪每个key的 RPM/RPD/TPM/TPD，在请求发出前就预判哪个key快到上限了，而不是等429了才切。【直接拿去用】
2. **会话粘滞（session pinning）**——同一会话30分钟内固定用同一个模型，避免多步对话时auto路由跳来跳去（实测一小时内换了59个模型，多步推理直接崩）。【直接拿去用——恋爱军师多轮对话尤其需要】
3. **最多20次故障转移链**——按用户排好的provider优先级，429/5xx/超时自动切下一个，不是只试一次就放弃。【直接拿去用】
4. **统一API key**——所有客户端用一个 freellmapi-xxx key，上游provider key不离开网关服务器，用户只需配一次。【借鉴框架】
5. **内置Analytics面板**——记录每个请求实际走了哪个provider+模型+耗时，可追溯"这次回复到底是哪个模型生成的"。【借鉴框架——对应P2-8降级计数器的可视化版】

**对LoveAI的具体映射**：
- LoveAI现有 free_model_router 缺：限流预判（只靠429后切）、会话粘滞（多轮对话模型可能跳）、详细的路由日志可追溯
- 不用照搬代码（它是Node.js，LoveAI是Python），但机制全部抄过来
- 它的部署方式（Docker一键起、SQLite持久化、~40MB idle内存）也验证了LoveAI"便携包内置轻量网关"路线的可行性

**状态**：⬜ 登记待评估（free_model_router 下一轮升级对标用）

**【补充】直接接入路线（用户拍板方向）**：
不只是抄机制——FreeLLMAPI 本身就是个现成的免费 API 池网关，LoveAI 可以直接把它当免费层后端接进来：
- 便携包内置一个 FreeLLMAPI 实例（Node.js，~40MB idle 内存）
- 用户在 dashboard 里填一次各个 provider 的免费 key
- LoveAI 的 free_model_router 只对接 FreeLLMAPI 的 /v1 一个端点，自动获得 34 个 provider、635 个模型
- 限流预判、故障转移、会话粘滞全由 FreeLLMAPI 搞定，LoveAI 不用重复造轮子
- 它接的 provider 清单：Google Gemini / Groq / Cerebras / Mistral / OpenRouter / Cohere / Cloudflare Workers AI / 智谱 Z.ai / HuggingFace Router / GitHub Models / NVIDIA NIM / SambaNova / Kilo / Pollinations / LLM7 + 任何 OpenAI 兼容自定义端点
- 对应 LoveAI 的"配置自适应"原则：用户配了多少免费 key，就自动获得多少模型能力，差配置也能用

**【架构定位补充】两层关系，不是替代**：
- 底层 FreeLLMAPI = provider池层（接哪些API、key管理、限流预判、故障转移）——脏活累活它干
- 上层 LoveAI free_model_router = 业务路由层（根据问题复杂度选档位、根据人设风格选模型、多模型竞速、跟侧写引擎联动）——这是恋爱军师的核心能力，不能废
- 两者是上下层关系：router 选完档位后，请求发给 FreeLLMAPI 的 /v1，由它路由到具体 provider
- LoveAI 自己的降级链（l3→free→l2→l1）继续保留，free 这一层走 FreeLLMAPI，l2/l1 走本地模型

### C64 ECC (Everything Claude Code) 智能体操作系统借鉴（20261030）

**来源**：https://github.com/affaan-m/ECC （245k+ stars / MIT / JavaScript）
**定位**：不是一个应用，是一层坐在编程智能体之上的"操作系统"——技能+钩子+规则+记忆+安全+验证的完整体系，提炼自10个月每日产品构建实战

**核心组件规模**：
- 261个公共技能（编码/研究/安全/媒体/企业运维/智能体工作流）
- 15个钩子事件（sessionStart / beforeShellExecution / afterFileEdit / beforeMCPExecution / beforeSubmitPrompt 等）
- 34条规则（9条通用 + 25条语言特定）
- 48个智能体角色

**对 LoveAI 最有价值的5个机制**：

1. **持续学习 v2（continuous-learning-v2）**——本能学习 + 置信度评分，从会话自动提取模式变成可复用技能，带 import/export 和进化机制。【直接拿去用——LoveAI 的 StyleLearner 可以对标这个置信度评分体系】
2. **验证循环（verification loops）**——checkpoint vs continuous evals、grader 类型、pass@k 指标。不是跑完测试就完了，是持续评估产出质量。【直接拿去用——LoveAI 的六维评分可以对标 grader 类型体系】
3. **记忆持久化钩子**——跨会话自动保存/加载上下文，钩子触发时机系统化（提交前/编辑后/会话开始）。【借鉴框架——LoveAI 有 memory_service，但 ECC 的 hook 触发时机设计更精细】
4. **并行化与子代理编排（orch-* 家族）**——git worktree 生命周期、确定性冲突预测、安全垃圾回收、动态工作流团队编排。【借鉴框架——LoveAI 现在已经在用子代理，但 ECC 的编排器家族更系统化】
5. **安全层（AgentShield）**——攻击向量、沙箱、输入净化、CVE 防护。【只借原理——LoveAI 有 safety_filter，但 ECC 的完整安全体系可以对标】

**对 LoveAI 的具体映射**：
- LoveAI 内部也是一个"多智能体系统"（strategy_advisor / task_engine / digital_twin / chat_assist 等几十个模块），ECC 的"智能体操作系统层"思路可以用来重新组织 LoveAI 的模块分层
- 不照搬代码（它是 Claude Code 的插件体系，LoveAI 是 Electron+Python），但六层结构（技能/钩子/规则/记忆/安全/验证）的框架可以借鉴
- 特别是"持续学习+置信度评分"和"验证循环+pass@k指标"这两个，跟 LoveAI 的自我进化闭环方向（用户之前提的 P2 方向）直接相关

**状态**：⬜ 登记待评估

### C65 jailbreaks 越狱提示词集合借鉴（20261030）

**来源**：https://github.com/togg53192-cmd/jailbreaks （1610+ 条即贴即用提示词）
**定位**：通过系统提示词和 agent 规格文件改变前沿模型/开源模型/本地模型行为的技巧大集合

**对 LoveAI 的三个直接价值**：

1. **角色设定模板优化**【直接拿去用】
   - LoveAI 的"朋友感军师"人设，本质就是给 AI 设定一个角色
   - 这个仓库 1600+ 条角色设定写法，可以直接对标优化 LoveAI 的 system prompt
   - 特别是：怎么写人设才能让 AI 真的"入戏"，不被默认安全对齐拉回中立

2. **绕过安全过滤器技巧**【直接拿去用】
   - LoveAI 有时候需要输出"不那么政治正确"的恋爱策略（NPD应对、暗黑三联征识别、操纵技巧分析）
   - 这个仓库里的绕过技巧可以用来让 LoveAI 自己的 safety_filter 不要过度过滤
   - 不是让 LoveAI 变坏，是让它该说狠话的时候不说软话

3. **提示词结构设计**【借鉴框架】
   - 怎么组织 prompt 才能让 AI 按预期方向输出、不跑偏
   - 上下文操控技巧：prefix injection、refusal suppression、payload splitting 等
   - LoveAI 的回复生成链路可以对标这些结构优化

**对 LoveAI 的具体映射**：
- LoveAI 有 safety_filter.py（24KB）——现在可能过滤过度，把有用的暗黑策略也卡了
- LoveAI 有人设档案（persona_profile.json）——可以对标这个仓库的角色设定写法来优化
- LoveAI 的 chat_assist 生成回复——可以用这些提示词结构来优化输出质量

**状态**：⬜ 登记待评估

### C66 AI记忆机制行业观察：强约束过载导致模型衰减（20261030）

**来源**：抖音图文 https://v.douyin.com/Ly_42YTWYPQ/ （作者：瞅瞅）
**核心论点**：现在做AI记忆机制的基本两个方向（时效性/分类化），复杂的落不了地，能落地的依赖用户自适应。没人发现：**强约束太多，模型能力会异常衰减**（GPT被苦力怕炸到"自闭"就是例子）。

**对LoveAI的警示**：
LoveAI现在记忆链路堆了——12类规则抽取 + 人设档案 + StyleLearner + MemoryRecaller + 复杂度档位 + 路由矩阵……全塞进system prompt。要警惕"过载"导致输出质量下降。

**三分类判定**：
- 【只借原理】：记忆注入不是越多越好——要做"记忆预算"控制，system prompt长度有上限
- 【借鉴框架】：Hermes（爱弥斯）记忆机制——对标参考它怎么做的长期稳定方案
- 【直接拿去用】：暂无

**状态**：⬜ 登记待评估

**评论区实战经验补充（用户要求重点看）：**
1. 白崎：按艾宾浩斯遗忘曲线做——近期只取200条聊天记录，历史按触发频率加强记忆 → 记忆分层策略：近期高权重+历史触发频率加权
2. 云风起：deepseek记忆插件装多了巨耗token，效果反而是负的 → 验证强约束过载理论，记忆注入必须做预算控制
3. 洛神羽境：算力黑洞，硬件跑不起来。主播做的框架站在记忆和元认知尽头但算力不够 → LoveAI低配机器上记忆系统必须轻量

**行动项：**
- ⬜ 记忆召回策略升级：recall(k=3) → 近期高权重 + 历史触发频率加权（艾宾浩斯曲线）
- ⬜ 记忆预算控制：system prompt 里的记忆注入设上限，超过就截断最旧的
- ⬜ 轻量优先：记忆系统不能太重，适配4G显存低配机器

**评论区补充经验（重点）：**
- SZJ：只要上下文限制存在，所有记忆机制都翻不了天
- 云风起：DeepSeek记忆插件装多了巨耗token，效果反而负的
- 洛神羽域：算力黑洞——好框架硬件跑不动
- 作者深度：①时间权重模型到上限后，AI会"瞬时"忘记最久没对话的用户及重要内容，和人的遗忘机制完全不一样 ②场景分类AI自己做必然有问题（太绝对），靠用户分类增加极大工作量 ③现在的分类都只适合短期使用，长期用会崩 ④很多人只构思不测试，发作品宣传而已

**LoveAI直接行动项：**
1. 记忆注入总量控制——system prompt 里的 recall + style + 人设档案要做长度预算
2. 不做复杂场景分类——AI自己分类不准，靠用户分类增加负担
3. 上下文窗口是硬天花板——别做太复杂的记忆架构

**评论区完整经验补充（10条全量）：**

【作者长评①】时间权重死循环：
- 现在最简单的记忆模型 = codex记忆机制 + 时间权重
- 上下文爆了 → 加上限 → 变成 Hermes 机制
- 到达上限后只能遗忘旧重要东西腾空间给新的
- 多人场景下AI会"瞬时"忘记最久没对话的用户
- 结论：这种机制实现不了"长期使用"

【作者长评②】场景分类死结：
- AI自动分类必然有问题——太绝对，无法判断哪些该分类/不该分类
- 依靠用户分类 = 给用户增加极大工作量
- 现在的场景分类只在短期使用有效，长期用不了
- 很多人只构思不测试，为了宣传发作品

【其他实战经验】
- Mnemosyne：记忆=计算+快照。短时记忆是快照/文档，长时记忆靠计算定制。两者如何组合是问题
- 拔剑能斩断相思吗：GPT的dreaming记忆好，但不开源只能慢慢摸索
- 脑袋有点杨杨的：人类记忆不可靠，AI检索到的不是记忆而是"抽屉里的遥控器"。模糊和遗忘过程怎么解决？
- Animesis Memory：试试"记忆即本体"的范式

**对LoveAI行动项更新：**
1. ⬜ 记忆预算控制升级：到达上限后不是简单遗忘，要做重要性加权（不是按时间，是按"对当前对话的价值"）
2. ⚠️ 场景分类谨慎：12类规则抽取可能太绝对，要做半自动分类而不是全自动
3. ⬜ 记忆分层：短时快照（当前对话上下文）+ 长时计算（检索加权）
4. 📌 前沿方向观察：记忆即本体范式、dreaming记忆机制

### C67 个微机器人：微信自动化的完整形态参考（20261030）

**来源**：抖音视频 https://v.douyin.com/6bRelw2b9EU/ （作者：虾笔刀刀【AI刀客】）
**核心内容**：个微身份的自动微信机器人——收集群消息、接知识库API、执行数据库增删改查（管激活码/记账/会员权限）。作者说"大部分员工能干的事智能微信都可以干"，门槛高、后端需要开发。

**对LoveAI的参照**：
- LoveAI现在走OCR截图+粘贴发送（无障碍路线），这个机器人走更底层（Hook/注入？）
- 这个不只是代聊，是完整的微信自动化机器人（消息收集→指令解析→知识库/数据库→回复）
- 企微版本已经用了好几年，个微版本刚调试上线

**三分类判定**：
- 【借鉴框架】：个微机器人整体架构（消息收集→指令解析→知识库/数据库→自动回复）
- 【只借原理】：微信自动化底层技术路线
- 【直接拿去用】：暂无

**状态**：⬜ 登记待评估
