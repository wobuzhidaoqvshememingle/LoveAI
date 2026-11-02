# LoveAI 竞品深度拆解·第四批：夫妻关系修复/冲突调解/三方对话/非暴力沟通（29个）

> 范围：夫妻关系修复、冲突调解、三方对话、非暴力沟通类产品
> 方法：每个项目按「一句话定位 / 算法拆解 / 机制拆解 / 设计拆解 / 理论拆解 / 对LoveAI的借鉴点」四维+理论维度拆解
> 说明：信息来自公开网络资料+产品官网/应用商店描述；查不到处如实标注"信息不足"
> 适用LoveAI：Electron桌面端 + 微信解密导入 + 自研小模型 + Live2D桌宠

---

### 1. Lasting — Gottman Method结构化夫妻训练
- **一句话定位**：基于Gottman Method的结构化夫妻训练课程App，把线下夫妻治疗课程搬进手机，$12/mo订阅。
- **算法拆解**：
  - 入口先做"关系健康评估"（relationship health assessment），基于评估结果动态推荐课程路径；
  - 课程内容由持照治疗师+关系研究者编写，按"沟通→冲突管理→信任→亲密→共享意义"递进；
  - 每节课含"个人练习+双人练习"双轨：个人段先填问卷/写反思，双人段解锁对方答案后进行引导对话；
  - 无公开"5:1比率"实时算法，更多是课程化内容，而非实时情感账户追踪。
- **机制拆解**：
  - 用户流程：配对账号→完成评估→按周解锁课程→个人练习→双人解锁→课后反思；
  - 核心循环：每日5-10分钟课程，强调"每日习惯"而非事件触发；
  - 双人协同：异步为主——各自做完练习后才能看对方答案，再线下讨论。
- **设计拆解**：
  - UX偏"课程播放器"风格，章节化、进度条、里程碑；
  - 非实时双人，双方不同时在线；
  - 反馈形式：课程解锁+进度+治疗师语音/文字引导。
- **理论拆解**：
  - 直接映射 **Gottman Method**（John & Julie Gottman，40+年观察研究）：友谊增强、冲突管理、共享意义三大模块；
  - 隐含"情感账户/5:1正负互动比"理念，但产品本身不做实时比率计算；
  - 关系评估对应Gottman Relationship Checkup（337题版）的轻量化版。
- **对LoveAI的借鉴点**：
  1. **课程路径由评估驱动**——LoveAI可在微信解密导入后先做一次关系健康问卷，再推荐不同"修复剧本"；
  2. **个人段→解锁对方段**的异步揭示机制，避免双人同时在线门槛；
  3. 课程化而非聊天化——把"修复"拆成可打卡的小课，符合用户"每日任务启动器"偏好。

---

### 2. Paired — 每日问答仪式
- **一句话定位**：每天一个问题，夫妻各自回答后互相解锁，用5分钟日常仪式维持连接。
- **算法拆解**：
  - 问题库由关系科学顾问编写，按主题分包（money/intimacy/conflict/parenthood/long distance）；
  - 每日定时推送1题+周日Quiz；免费版周一至周六各1题，24小时过期；
  - 核心"算法"就是**盲答+解锁**：双方都提交后才显示对方答案，杜绝"表演式同意"；
  - 无AI实时生成，问题池是编辑好的静态库+主题包。
- **机制拆解**：
  - 双人协同：异步配对，两人各自手机答题，答案锁死直到双方都提交；
  - 触发条件：每日定时推送；错过则24h后失效，制造轻微紧迫感；
  - 核心循环：看问题→写下答案→解锁对方→线下讨论→标记"已聊"。
- **设计拆解**：
  - UX极简：一屏一问题，卡片式；
  - 反馈形式：解锁动画+讨论引导+专家1分钟短文；
  - 不需要双人同时在线，纯异步。
- **理论拆解**：
  - 直接借鉴 **Aron 36问**（Arthur Aron, 1997 "Interpersonal closeness effect"）——逐步升级的自我暴露问题；
  - 隐含 **Gottman"滑动门时刻"**（sliding door moments）——每日小互动累积；
  - "盲答避免从众压力"对应社会心理学"群体极化/从众"规避。
- **对LoveAI的借鉴点**：
  1. **微信解密后可基于聊天记录自动生成"今日问题"**——比如从最近一周聊天里挑出一个没展开的话题，问"你那天说XX时，其实是想说什么？"；
  2. **盲答解锁机制**可移植到LoveAI的桌宠端：老婆端App答题，桌宠端等老公答题后才揭示；
  3. 24h过期+打卡 streak，反意志力启动。

---

### 3. Connected — 每日问答+游戏+AI教练
- **一句话定位**：30+功能的"夫妻关系瑞士军刀"，Gottman+依恋+EFT三理论合一，含AI教练+冲突修复套件。
- **算法拆解**：
  - AI教练基于关系科学训练，针对"我们总为同样的家务吵架"这类输入给出非泛化建议；
  - "Connection Score"：综合每日问答参与率、mood tracking、练习完成度的关系健康分；
  - 冲突修复套件：冲突后可"replay the conversation"（复盘对话）+ guided talk script + repair toolkit；
  - 48+治疗师设计的练习，覆盖沟通/亲密/冲突。
- **机制拆解**：
  - 免费层：每日问题+mood tracking+Connection Score+3次评估；
  - 付费层：AI教练、冲突套件、完整练习库；
  - 双人订阅一份覆盖双方。
- **设计拆解**：
  - 功能多，偏dashboard风格；
  - 双人异步为主，AI教练单人可用（也可双人一起问）；
  - 反馈：Connection Score趋势图+练习完成徽章。
- **理论拆解**：
  - **Gottman Method**（40年研究）；
  - **依恋理论**（Bowlby, Ainsworth, Hazan & Shaver 1987将依恋扩展到成人恋爱）；
  - **EFT情绪取向治疗**（Sue Johnson，70-75%修复率）；
  - 三框架融合：Gottman管友谊/冲突，依恋管焦虑-回避动态，EFT管情绪重塑。
- **对LoveAI的借鉴点**：
  1. **Connection Score综合指标**——LoveAI可基于微信聊天频率、情绪词比例、互相称呼等自动算一个"关系温度分"；
  2. **冲突后复盘工具**（replay conversation）——结合微信解密，自动把吵架那天的对话拉出来，让双方分别标注"哪句最痛"；
  3. AI教练要"非泛化"——必须引用双方历史事件，不能空泛建议。

---

### 4. Cuddle — 常驻AI教练+每日连接习惯
- **一句话定位**：把"关系教练"塞进手机，每日30秒check-in喂数据给AI，AI 24/7给出个性化非泛化建议。
- **算法拆解**：
  - 数据飞轮：每日Mood Check-in（情绪）+ Gratitude Check-in（感恩/欣赏）+ Intimacy Check-in 三类微交互，30秒完成；
  - 这些check-in构成"情绪温度时间序列"，AI据此推断当前关系状态；
  - 入门时先做"foundational tests"（人格+兼容性测试），形成基础画像；
  - AI输入=画像+每日check-in序列+沟通模式；输出=每日guidance/exercises/insights；
  - 官方强调"non-generic"——越用越懂你。
- **机制拆解**：
  - 触发：每日定时推送check-in；
  - 双人：先个人完成测试，邀请伴侣后解锁"专属AI助理"；
  - 核心循环：check-in→AI给建议→用户采纳/练习→数据回流。
- **设计拆解**：
  - 对话式UI，像和教练聊天；
  - 单人可使用，双人解锁高级功能；
  - 反馈形式：AI即时对话+情绪趋势图。
- **理论拆解**：
  - 隐含 **Gottman情感账户**（每日gratitude=存款）；
  - **依恋理论**（foundational tests含依恋风格评估）；
  - **积极心理学**（Seligman感恩练习）；
  - "情绪温度追踪"对应Gottman的"情绪physiology数据"轻量化版。
- **对LoveAI的借鉴点**：
  1. **30秒每日check-in喂数据**——LoveAI桌宠可以在老婆下班时点一下桌宠选今天心情，自动喂给小模型；
  2. **数据飞轮**：聊天记录+每日心情双源，让建议越来越个性化；
  3. "non-generic"是底线——LoveAI小模型必须能引用"你上周三说XX"才算合格。

---

### 5. Relish — 真人教练+AI混合模式
- **一句话定位**：配真人关系教练的订阅制夫妻App，价格高于纯AI/纯内容产品。
- **算法拆解**：
  - 无公开算法——核心资产是"真人教练"，AI/内容只是辅助；
  - 教练按周/月check-in，基于用户进度给一对一反馈；
  - App内练习+教练外呼/短信混合。
- **机制拆解**：
  - 用户流程：订阅→配对教练→App内做练习→教练review→教练反馈；
  - 双人协同：双方都用App，但教练主要和"发起方"沟通；
  - 核心循环：练习→教练点评→调整方向。
- **设计拆解**：
  - 介于App和远程咨询之间；
  - 反馈形式：真人教练文字/语音反馈，比纯AI有温度但慢；
  - 异步为主。
- **理论拆解**：
  - 隐含 **Gottman Method + CBT**；
  - 真人教练对应夫妻治疗中的"治疗师在场"不可替代环节；
  - 强调"accountability"（问责）——行为改变科学中的社会支持。
- **对LoveAI的借鉴点**：
  1. LoveAI做不到真人教练，但可以做"教练排班"——接入远程咨询师按小时付费，AI做日常，真人做节点；
  2. **练习→点评**的闭环是关键：LoveAI桌宠可以在用户完成一次"修复对话"后，把对话记录发给外部咨询师复盘；
  3. 高定价=高承诺——证明"有人盯着"是付费动力。

---

### 6. Tend — 30秒日常仪式，Gottman 40年研究，智能时机提醒
- **一句话定位**：学你关系节奏的"主动型"提醒工具，在正确时机推正确的话，而不是日历式提醒。
- **算法拆解**：
  - **RAT（Relationship Assessment Test）**：3分钟免费诊断，基于Gottman Method + 五种爱语（Gary Chapman, 5 Love Languages）；
  - 输出"Maintenance Health Score"+ love language识别；
  - **主动提醒算法**：不是基于日历，而是基于"关系上下文"——学习你和伴侣的互动节奏，判断"现在该说什么/做什么"；
  - 强调"nudges that sound like the best version of you"——提醒内容像你自己会说的话，不是模板；
  - 本地处理（AlternativeTo描述）。
- **机制拆解**：
  - 触发：App学习双方互动节奏后，在高价值时刻（下班、吵架后、纪念日附近）主动推；
  - 核心循环：被nudge→对伴侣说/做→标记完成→算法优化下次时机；
  - 双人：通常一方接收nudge去行动，另一方接收效果。
- **设计拆解**：
  - 极简，单次30秒；
  - 隐私优先，本地处理；
  - 反馈：nudge卡片+完成勾选。
- **理论拆解**：
  - **Gottman滑动门时刻/bids（turn towards）**——catching bids；
  - **五种爱语**（Gary Chapman 1992）：肯定的言语/服务的行动/接受礼物/精心的时刻/身体接触；
  - **习惯科学**（BJ Fogg行为模型B=MAP）：动机×能力×提示，30秒降低能力门槛。
- **对LoveAI的借鉴点**：
  1. **时机智能判断**——LoveAI基于微信聊天记录自动判断：如果发现老婆今天没主动说话超过6小时，桌宠弹出"今天还没跟她打招呼哦，要不要发个XX"；
  2. **nudge要说得像你**——小模型基于用户历史语气生成话，不是模板"老婆辛苦了"；
  3. **本地处理**契合LoveAI 4G显存+隐私定位。

---

### 7. Love Account — 情感账户模型，5:1比率追踪（存款/取款）
- **一句话定位**：把Gottman情感账户直接产品化——双方共用一个"关系账户"，美好时刻存款，冲突取款，实时追踪5:1比率。
- **算法拆解**：
  - 核心数据结构：一个**joint relationship account**，双方通过QR码配对；
  - 存款事件：一句好话、一个贴心举动、一次解决了的争吵——手动log；
  - 取款事件：冲突、负面互动——手动log；
  - 实时计算**5:1正负互动比**：正面计数/负面计数，显示当前账户余额；
  - 附加：Daily Question每日一问（答案解锁）；
  - 注：所有事件靠用户手动记录，不是从聊天自动抓。
- **机制拆解**：
  - 触发：用户主动log每一次互动；
  - 双人协同：一个共同账户，双方都能记；
  - 核心循环：发生好事→存款→账户涨；吵架→取款→账户跌；比率跌破红线预警。
- **设计拆解**：
  - 游戏化记账UI，像银行App/记账本；
  - 双人共享同一账本，异步记录；
  - 反馈：余额数字+比率仪表盘。
- **理论拆解**：
  - 直接落地 **Gottman情感账户（Emotional Bank Account）**；
  - **5:1正负互动比**（Gottman 1994实验室观察：稳定夫妻冲突中也保持5:1）；
  - 关键不对称：Gottman原文说"负面互动取5美分，正面只存1美分"——即1次负面需要5次正面抵消；
  - 对应"四骑士"（批评/蔑视/辩护/冷战）=取款。
- **对LoveAI的借鉴点**：
  1. **微信解密自动算5:1比率**——LoveAI不需要用户手动记，直接从聊天里自动识别正面词/负面词，算滚动7天比率；
  2. **账户余额可视化**做成桌宠表情：余额高桌宠开心，余额低桌宠低落，自然提醒；
  3. **取款后强制5次存款任务**——吵架后自动推5个"修复小动作"建议。

---

### 8. Gottman Relationship Adviser — Gottman官方出品
- **一句话定位**：Gottman Institute官方"评估+个性化计划"产品，测完直接生成step-by-step课程。
- **算法拆解**：
  - Step1：自评问卷（<1小时），覆盖5大领域——友谊与亲密、性与激情、冲突管理、共享意义、信任与承诺；
  - Step2：输出整体关系满意度分+各维度优缺点报告；
  - Step3：**结果自动生成tailored step-by-step program**——基于评估薄弱点推荐对应练习/视频/技术；
  - 可单人测，也可邀请伴侣一起测获得更细结果；
  - 跑在Gottman Connect平台上。
- **机制拆解**：
  - 一次性评估→长期课程；
  - 单人/双人可选；
  - 核心循环：测→看报告→按计划做练习→随时停止。
- **设计拆解**：
  - 偏"诊断报告+课程"，不是日常打卡；
  - 反馈：详尽报告+练习解锁。
- **理论拆解**：
  - **Gottman Method官方原典**——Sound Relationship House七层楼理论的完整测量版；
  - 337题版对应线下Gottman Relationship Checkup（专业版，337题，HIPAA合规）；
  - 5大维度=友谊/亲密/冲突/意义/信任，全部来自Gottman四十年"爱情实验室"观察数据。
- **对LoveAI的借鉴点**：
  1. **评估驱动课程路径**——LoveAI可做一个轻量化中文Gottman问卷（30题而非337题），测完自动给"你的薄弱环节是XX，推荐练习XX"；
  2. **单人也能测，双人解锁更细**——降低门槛，先把单方拉进来；
  3. 报告要"优缺点并列"，不只是问题诊断。

---

### 9. CoupleWork — 夫妻协作任务（注：与#25实为同一产品）
- **一句话定位**：BetterLabs AI出品的AI关系教练App，由语音AI教练"Maxine"主导，介于"什么都不做"和"预约治疗师"之间。
- **说明**：经核实，公开资料中"CoupleWork"即#25的Maxine版（BetterLabs AI），本任务清单第9条与第25条指向同一产品。下面按统一口径拆解；#25条目仅补充差异点。
- **算法拆解**：
  - AI教练Maxine基于"30年夫妻治疗临床经验"训练；
  - 框架：Gottman Method + EFT情绪取向治疗；
  - 每个partner有独立登录+独立Private Session空间，外加Shared Partner Session空间；
  - 会话之间用**Plans**（练习计划）跟进，另有**What Matters**内容库；
  - 支持语音/文字对话。
- **机制拆解**：
  - 用户流程：描述关系摩擦（沟通破裂/反复吵架/亲密感流失）→Maxine带结构化session→布置Plans练习→下次session复盘；
  - 双人协同：各自有私人session（AI只听单方），再做共享session；
  - 核心循环：session→作业→复盘。
- **设计拆解**：
  - 语音对话式，像和教练通话；
  - 私人/共享双空间，保护隐私；
  - 反馈：结构化session总结+Plans。
- **理论拆解**：
  - **Gottman Method**：沟通模式识别；
  - **EFT（Sue Johnson）**：情绪重塑，"问题在互动不在人"；
  - 明确自称"coaching not therapy"——规避医疗合规风险。
- **对LoveAI的借鉴点**：
  1. **私人session+共享session双空间**——LoveAI桌宠可做"单人吐槽模式"（只跟AI说）和"双人调解模式"（AI居中）；
  2. **Plans跟进**——每次对话后必须生成2-3条可执行小作业，不能聊完就完；
  3. 语音AI是关键——桌面端可接TTS，让桌宠"开口"。

---

### 10. Kindred — 夫妻关系追踪（每周check-in）
- **一句话定位**：每周一次的夫妻check-in App，节奏刻意设计为"每周"——小事趁小聊，一周时间去执行约定。
- **算法拆解**：
  - 核心节奏：完成一次check-in后，下一次5天后才打开（即每周一次）；
  - 问题覆盖：个人wellness + 双方connection + 关系议题；
  - 双方各自回答，App汇总重叠点/分歧点；
  - 附加：shared calendar（date night/纪念日/routine）+ love types识别（双方如何给予/接受爱）。
- **机制拆解**：
  - 触发：每周定时；
  - 双人协同：各自答→App汇总→双方看同一张"shared read"；
  - 核心循环：check-in→发现要聊的事→线下聊→一周执行→下次check-in复盘。
- **设计拆解**：
  - 极简，不做每日打卡；
  - 反馈：shared read（双方重叠/分歧可视化）；
  - 异步。
- **理论拆解**：
  - 隐含 **Gottman"状态会议"（State of the Union Meeting）**——每周固定时间聊关系；
  - "love types"对应 **五种爱语**（Gary Chapman）；
  - 每周节奏来自行为科学：太频繁=负担，太稀疏=问题积累。
- **对LoveAI的借鉴点**：
  1. **每周节奏而非每日**——LoveAI可设"每周日晚桌宠主动发起关系check-in"，比每日更可持续；
  2. **shared read**：把双方答案的重叠/分歧可视化，比单方说教有力；
  3. 5天冷却期让"约定"有时间落地。

---

### 11. BetterCouple — 双方独立工作，AI桥接双方视角
- **一句话定位**：自称"AI Counseling"（而非coaching），双方各自独立工作，AI在中间桥接视角。
- **算法拆解**：
  - 双方各自和AI对话，AI分别理解每方的叙事；
  - AI桥接：把A方没说出口的感受，翻译成B方能听进去的话；
  - 定位为"counseling"——治疗框架，而非"优化"框架；
  - 具体模型未公开，基于LLM+关系科学prompt。
- **机制拆解**：
  - 触发：用户主动发起；
  - 双人协同：异步，双方各自和AI聊，AI生成"桥接内容"；
  - 核心循环：A方倾诉→AI整理→B方看到软化版→B方回应→AI再整理。
- **设计拆解**：
  - 对话式，私人空间；
  - 反馈：AI生成的"对方视角摘要"；
  - 异步为主。
- **理论拆解**：
  - **EFT情绪取向治疗**——帮每方触及"表层愤怒下的脆弱"；
  - **Gottman"问题在互动不在人"**；
  - "counseling vs coaching"区分对应心理学伦理：counseling处理创伤/功能失调，coaching处理优化。
- **对LoveAI的借鉴点**：
  1. **AI翻译层**——老婆在桌宠端吐槽"他从来不做家务"，AI不直接转发，而是软化成"她希望你能多搭把手"再给老公看；
  2. **私人倾诉空间**——LoveAI桌宠天然是单人设备，适合做"私下吐槽→AI桥接"；
  3. 措辞要谨慎：counseling涉及医疗合规，LoveAI定位"coaching"更安全。

---

### 12. Flamme — 夫妻关系改善
- **一句话定位**：以"日常连接习惯"为核心的休闲风夫妻App，1500+每日问题+游戏+AI教练。
- **算法拆解**：
  - 1500+每日discovery questions，双方私下答，一起reveal；
  - 1000+quizzes/challenges；
  - **Flamme AI love coach（Gottman-informed）**：2025更新后分模式——Duo AI（双方同时和教练对话，实时引导）、LDR Buddy（异地恋专用）；
  - Widgets：在一起天数、纪念日、mood。
- **机制拆解**：
  - 触发：每日推送问题；
  - 双人协同：异步答题+同步Duo AI模式；
  - 核心循环：答题→reveal→聊→游戏→streak。
- **设计拆解**：
  - 轻松、游戏化、streak驱动；
  - 反馈：解锁+游戏+AI教练；
  - 异步优先，支持异地时区。
- **理论拆解**：
  - **Gottman"agape-style love"**（圣爱/无条件关注）；
  - 每日问题= **Aron 36问**扩展；
  - streaks=行为科学（Jerry Krumboltz习惯养成）。
- **对LoveAI的借鉴点**：
  1. **Duo AI模式**——LoveAI三方对话可参考：AI同时听双方，实时引导；
  2. **分场景模式**（LDR Buddy）——LoveAI可做"异地/同城/同居"不同模式；
  3. Widgets streak——桌面端可做桌宠上的"连续打卡天数"。

---

### 13. Lovon — 夫妻沟通
- **一句话定位**：以"每日签到+私密聊天室+纪念日"为核心的轻量夫妻连接App（注：另有同名单人AI心理治疗产品，此处按夫妻版拆解）。
- **算法拆解**：
  - **Daily Love Sign-In**：每日打卡，任一方/双方打卡后heart状态更新，streak计数；
  - **Private Chat Room**：双人专属消息空间，text+里程碑卡片；
  - **Anniversary Timer & Widgets**：在一起天数+桌面widget；
  - 无复杂AI算法，核心是习惯+纪念。
- **机制拆解**：
  - 触发：每日打卡提醒；
  - 双人协同：共享签到状态+私聊；
  - 核心循环：打卡→streak涨→私聊→里程碑纪念。
- **设计拆解**：
  - 极简粉色心形UI；
  - 反馈：心形状态+streak+里程碑卡片；
  - 异步。
- **理论拆解**：
  - 隐含 **Gottman"仪式"（rituals of connection）**——每日小仪式；
  - streak=行为科学习惯养成；
  - 无深度心理学框架。
- **对LoveAI的借鉴点**：
  1. **桌面widget/桌宠打卡**——LoveAI桌宠可做"今日打卡"按钮，一键给对方发个心心；
  2. **里程碑卡片**——桌宠在纪念日自动弹出动画；
  3. 功能轻，但情绪价值直给——LoveAI不要堆功能，要"每天点一下就开心"。

---

### 14. Arya — Vice/Oprah Daily推荐关系助手
- **一句话定位**：自称"Intimacy Concierge"（亲密关系礼宾）的夫妻wellness平台，获Vice/Oprah Daily报道，$8.5M A轮。
- **算法拆解**：
  - 定位"亲密关系礼宾"——不只解决冲突，还主动策划亲密体验；
  - 联合Gigi Engle做了"2026 State of Intimacy Report"（30万人样本），用数据反哺产品；
  - AI个性化建议+专家内容结合；
  - 具体算法未公开。
- **机制拆解**：
  - 触发：用户主动咨询；
  - 双人协同：以单方咨询为主，建议落地到双人互动；
  - 核心循环：问→建议→行动→反馈。
- **设计拆解**：
  - 对话式，偏"礼宾"风格（高端、私密）；
  - 反馈：AI建议+内容推荐。
- **理论拆解**：
  - 隐含 **Esther Perel**（情欲与亲密分裂理论）；
  - **Gottman共享意义**+亲密仪式；
  - "Intimacy Concierge"概念跳出"修冲突"，转向"主动经营亲密"。
- **对LoveAI的借鉴点**：
  1. **不只修冲突，还要经营亲密**——LoveAI桌宠可主动推"今晚试试XX"，不只是出问题才介入；
  2. **用大规模数据反哺**——LoveAI可匿名聚合用户修复案例，持续优化小模型；
  3. "礼宾"定位比"治疗"更轻，付费门槛低。

---

### 15. FeelPair — 夫妻情感配对
- **一句话定位**：共享聊天框里的AI调解员——双方就在同一个chat里说话，AI实时介入降温、翻译指责背后的需求。
- **算法拆解**：
  - 核心：**AI mediator坐在双人共享chat里**，双方同时在场；
  - 实时监测：语气升级（escalation）、一方感觉没被听到、指责（accusation）→介入；
  - 介入方式：把"你从来不做家务"翻译成"你需要被看到/被分担"；
  - **记忆recurring patterns**——记住你们反复吵架的模式；
  - 建议具体exercises改善沟通。
- **机制拆解**：
  - 触发：双方进入shared chat开始对话；
  - 双人协同：**实时同时在线**，AI听双方；
  - 核心循环：对话→AI介入降温→重新表达→达成共识→布置练习。
- **设计拆解**：
  - 共享chat UI，AI作为中立第三方出现；
  - 反馈：实时打断+引导提问；
  - 强调"everyday support, not clinical service"。
- **理论拆解**：
  - **非暴力沟通NVC**（Marshall Rosenberg）：观察→感受→需要→请求，把指责翻译为需要；
  - **Gottman"冲突调节"**——降温而非解决；
  - **EFT**——"被听到"是核心修复动作。
- **对LoveAI的借鉴点**：
  1. **共享chat+实时AI介入**——LoveAI桌宠可做"双人对话窗口"，AI在旁边听，发现升级就插嘴；
  2. **指责→需要翻译器**——这是小模型最容易落地的prompt工程，把"你从不XX"重写为"我需要XX"；
  3. **recurring patterns记忆**——结合微信解密，自动识别"你们这是第3次因为XX吵了"。

---

### 16. Resolve — AI冲突教练，跨争吵模式检测
- **一句话定位**：上传吵架截图/文本，AI立刻分析——检测操控信号、指责转移、煤气灯效应，给出冲突温度评分。
- **算法拆解**：
  - 输入：截图/粘贴文本/手动描述；
  - AI做"reads the room"：
    - 检测**manipulation signals**（操控信号）；
    - 检测**blame-shifting**（指责转移）；
    - 检测**gaslighting**（煤气灯效应）；
    - 输出**conflict temperature score**（冲突温度分）；
    - 指出冲突根源+各方表现；
  - 适用范围：情侣/家庭/职场通用。
- **机制拆解**：
  - 触发：吵架后用户主动上传；
  - 双人协同：单方上传分析，可选择给对方看；
  - 核心循环：上传→AI分析→理解→学怎么回应不激化。
- **设计拆解**：
  - 截图上传+文本分析，极简；
  - 反馈：温度分+操控信号标注+建议回应方式；
  - 单人使用为主。
- **理论拆解**：
  - **Gottman四骑士**（criticism/contempt/defensiveness/stonewalling）模式识别；
  - **煤气灯效应**（Cocker & Ellsworth 2018心理学定义）；
  - 隐含 **CBT**——改变认知再改变反应。
- **对LoveAI的借鉴点**：
  1. **微信解密后自动扫描吵架记录**——LoveAI可自动识别"煤气灯/指责转移"信号，标红提示；
  2. **冲突温度分**——滚动24h情绪温度，温度高时桌宠弹出"先别发消息"；
  3. **"怎么回应不恶化"**——生成3种回应草稿，选最不易激化的。

---

### 17. LoveFix — 24-48h冲突修复窗口
- **一句话定位**：专为"吵架后2-48小时修复窗口"设计的AI教练，AI角色名"Sage"，双方各自私下聊。
- **算法拆解**：
  - 核心定位：post-conflict repair tool，专门服务2am吵架后那一夜；
  - AI角色"Sage"：
    - 两人各自私下和Sage聊，**Sage不把你私下说的给伴侣看**；
    - Sage帮你理解对方视角，但不泄露你的话；
  - **修复时间窗方法论**：
    - 0-6h：The Pause（暂停，情绪最高时）；
    - 6-24h：双方冷静后开始修复对话——gentle start-up, take turns, listen；
    - 24-48h：继续修复，观察是否回到正常；
    - >48h未解决：建议外部支持。
- **机制拆解**：
  - 触发：吵架后立刻打开；
  - 双人协同：**各自私下和Sage聊**，Sage做"桥接但不泄密"；
  - 核心循环：吵架→Pause→各自倾诉→Sage引导→修复对话→观察恢复。
- **设计拆解**：
  - 极简、私密、24/7；
  - 反馈：分阶段引导（Pause/Repair/Return）；
  - 异步私聊。
- **理论拆解**：
  - **Gottman repair attempt**（修复尝试）；
  - **情绪physiology**——吵架时心率>100无法理性沟通，必须Pause；
  - **EFT**——双方各自触及脆弱后再对话。
- **对LoveAI的借鉴点**：
  1. **分时间窗干预**——LoveAI检测到吵架后，0-6h只做"暂停建议"，6h后才推"修复话术"；
  2. **Sage桥接不泄密**——桌宠端老婆吐槽完，AI生成"给老公看的软化版"，但不把原话给他；
  3. **48h未解决升级**——自动建议找真人咨询。

---

### 18. VerdictBuddy — 双方各自陈述，AI写中立判决
- **一句话定位**：4步流程的AI冲突调解——双方各自陈述，AI写一份"中立判决"，不偏不倚。
- **算法拆解**：
  - 4步：
    1. **Describe**：各自描述发生了什么；
    2. **Reflect**：AI生成深挖问题， uncover深层视角；
    3. **Analyze**：AI处理双方观点，找common ground；
    4. **Resolve**：输出个性化建议+前进路径；
  - 支持Solo/Couple/Group三种模式；
  - **Couple Mode**：双方独立提交视角，谁都不能控制叙事；
  - AI分析框架：Gottman + EFT + 哈佛谈判法 + NVC；
  - 识别**四骑士**+需要分析（表面冲突下的真实需要）。
- **机制拆解**：
  - 触发：冲突后双方各自打开；
  - 双人协同：**独立提交→AI汇总→共同看判决**；
  - 核心循环：各自说→AI问→AI判决→双方一起读。
- **设计拆解**：
  - 像"法庭判决"——AI是法官；
  - 反馈：中立判决文书+"Partner A对在X，错在Y；Partner B对在W，错在Z"；
  - 异步。
- **理论拆解**：
  - **Gottman四骑士识别**；
  - **NVC**（Rosenberg）——表面指责下的需要；
  - **哈佛谈判项目**（Fisher & Ury《Getting to Yes》）：立场vs利益；
  - **EFT**——情绪表层下的依恋需求。
- **对LoveAI的借鉴点**：
  1. **中立判决书**——LoveAI可把微信吵架记录自动生成"双方各打五十大板"的判决书，比单方说教易接受；
  2. **4步流程**（描述→反思→分析→解决）可直接做成本地状态机；
  3. **双方独立提交**避免"我说完你才能说"的权力失衡。

---

### 19. Adoree AI — 异步关系助手，私下和双方对话，桥接视角
- **一句话定位**：双视角架构的AI关系助手——和ChatGPT只听单方不同，Adoree分别听双方，再帮每方看清对方。
- **算法拆解**：
  - **每人一个private channel**：A和Adoree聊，B和Adoree聊，两边不互通；
  - AI综合两个视角，给每方honest feedback："对方实际在经历什么""你们之间的模式是什么"；
  - **跨session记忆**：记住完整对话历史；
  - **voice-first**；
  - 危机路由（crisis routing）：识别高危话题转介真人；
  - 由心理学PhD参与构建。
- **机制拆解**：
  - 触发：任何时候想聊就打开；
  - 双人协同：**异步双私聊**，AI做综合；
  - 核心循环：A倾诉→AI整理→B倾诉→AI综合→分别反馈→行动。
- **设计拆解**：
  - 对话式，$9.99/mo；
  - 反馈："对方视角"摘要+行动建议；
  - 强调"not a generic suggest to communicate better"。
- **理论拆解**：
  - **Gottman + EFT + Esther Perel**三框架；
  - 双视角=EFT的"hold both sides"（治疗师同时持有双方情绪）；
  - 危机路由=伦理合规（自杀/家暴识别）。
- **对LoveAI的借鉴点**：
  1. **双private channel**——LoveAI桌宠（老婆端）+老公手机端，各自私聊AI，AI综合；
  2. **跨session记忆**是核心——LoveAI小模型必须记住上次吵架的事；
  3. **危机路由**——检测到家暴/自杀关键词，强制弹窗引导真人求助。

---

### 20. Smush — 关系冲突处理（注：实为亲密游戏为主）
- **一句话定位**：以"亲密游戏"为主的夫妻App，用游戏化方式重启连接——Truth or Dare/Fantasy Match/Heat Check/Meltdown。
- **算法拆解**：
  - **Fantasy Match**：双方各自swipe欲望卡片，**只reveal匹配项**——你点头我没点，我永远不知道；
  - **Heat Check**：双方各自答同一组问题，App算匹配度；
  - **Truth or Dare**：用游戏包裹脆弱；
  - **Meltdown**：一方控制heat slider，另一方看卡片升级，松手锁定+角色互换；
  - 三级spice level（soft/medium/spicy），可中途切换；
  - LDR模式：双手机通过invite code联机。
- **机制拆解**：
  - 触发：双方想重启连接时；
  - 双人协同：**同屏/联机同时玩**；
  - 核心循环：选spice level→玩游戏→reveal匹配→线下行动。
- **设计拆解**：
  - 游戏化、低门槛；
  - 反馈：匹配reveal+任务卡；
  - 强调"play not treatment"。
- **理论拆解**：
  - **Gottman"bids for connection"**——游戏替代主动发起bid；
  - **Esther Perel**——欲望与亲密分裂，用游戏绕开尴尬；
  - "soft spice first"对应 **暴露疗法阶梯**——从低风险开始。
- **对LoveAI的借鉴点**：
  1. **只reveal匹配项**——LoveAI可做"欲望清单"：双方各自勾想做的事，只显示共同项，避免尴尬；
  2. **spice level分级**——桌宠可按关系温度推荐"今天玩软/中/辣"；
  3. 游戏化比"修复对话"门槛低——LoveAI桌宠可内置小游戏。

---

### 21. Coupla — 三方对话夫妻治疗，双方同时在线，AI调解员居中，轮流发言强制
- **一句话定位**：真正的三方session——两人同屏同时对话，AI调解员居中，轮流发言，强制降温。
- **算法拆解**：
  - **同一session同一link**：双方各自手机加入，可打字可语音，可同城可异地；
  - AI mediator功能：
    - 保证双方声音都被听到；
    - **温度升高时放慢节奏**；
    - **引导话题向前**（steers the conversation forward）；
    - 轮流发言强制（turn-taking）；
  - 不是"给单方建议"，是"三方对话"。
- **机制拆解**：
  - 触发：一方发link邀请，双方同时进入；
  - 双人协同：**实时同时在线**；
  - 核心循环：轮流说→AI总结→AI问下一步→达成共识。
- **设计拆解**：
  - 像远程视频治疗，只是AI是治疗师；
  - 反馈：AI实时interject+总结；
  - 强调"not a chatbot giving one person advice"。
- **理论拆解**：
  - **Gottman冲突调解**；
  - **EFT**——AI做"holding environment"；
  - 轮流发言= **非暴力沟通NVC**的"一人说一人听"规则。
- **对LoveAI的借鉴点**：
  1. **三方对话是LoveAI桌宠的终极形态**——老婆电脑前，老公手机加入，桌宠居中调解；
  2. **轮流发言强制**——技术上简单：监听语音活跃度，一方说话时另一方麦克风静音；
  3. **温度升高时放慢**——情绪检测词触发"pause 30秒"。

---

### 22. Bridge — Gottman Method 5阶段（理解双方→找共同点→具体下一步）
- **一句话定位**：夫妻私人对话空间，AI调解员居中，每次session严格走5个清晰阶段。
- **算法拆解**：
  - **5阶段session结构**：
    1. 理解双方各自视角（understand each side）；
    2. 软化hot moments；
    3. 帮双方真正听见对方；
    4. 找common ground；
    5. 落地concrete next steps；
  - 基于Gottman Method数十年研究；
  - AI mediator角色：calm, neutral, 不偏不倚，不无谓建议；
  - 不偏袒（"No taking sides without reason"）。
- **机制拆解**：
  - 触发：双方发起session；
  - 双人协同：同屏对话，AI引导；
  - 核心循环：5阶段走完→输出具体next steps→线下执行。
- **设计拆解**：
  - 结构化、阶段化；
  - 反馈：每阶段AI总结+引导问题；
  - 强调"no vague advice"。
- **理论拆解**：
  - **Gottman Method**：soft start-up, accept influence, repair attempts；
  - **Gottman speaker-listener technique**（一人说≤2分钟，另一人复述后再回应）；
  - 5阶段对应Gottman冲突解决5步法（soft start-up→accept influence→regulate→repair→post-conflict debrief）。
- **对LoveAI的借鉴点**：
  1. **5阶段状态机**可直接做成桌宠内的本地流程：1-你先说 2-对方说 3-复述 4-找共同点 5-写下一步；
  2. **"具体next steps"是硬指标**——每次session结束必须输出2条双方都同意的行动；
  3. 不偏袒——AI prompt要强制"双方各打五十大板"。

---

### 23. TwoSync — Gottman+CBT+EFT+Aron 36问，每日问题+AI教练+共享日历
- **一句话定位**：memory-aware的couple-mode AI教练，记得纪念日、对方咖啡偏好、上次吵架，给出针对性建议。
- **算法拆解**：
  - 理论栈：**Gottman + CBT + EFT + Aron 36问 + 依恋理论**；
  - **Memory-aware**：记住anniversary/对方最爱咖啡/上月吵架/对方家人过敏；
  - **Sentiment Shield**：镜像你发消息的语气（不评判，只展示）；
  - **Shared Calendar**：Google/Apple日历同步+AI date night建议；
  - **Places & Events**：基于位置推荐附近活动；
  - **Gamification**：streaks/badges/relationship tree共同成长；
  - 分模式：Post-argument repair / Gift idea / Date night / Solo mode；
  - 透明声明："not therapy, 严重危机转介持证专业人士"。
- **机制拆解**：
  - 触发：每日问题+随时问AI；
  - 双人协同：共享记忆+共享日历；
  - 核心循环：每日问题→AI教练建议→日历排date→共同成长树。
- **设计拆解**：
  - dashboard式，多功能；
  - 反馈：记忆召回+建议+游戏化树。
- **理论拆解**：
  - **Gottman Love Maps**——记住对方内心世界；
  - **CBT**——认知重构；
  - **EFT**——依恋模式调节；
  - **Aron 36问**（1997）——逐步自我暴露。
- **对LoveAI的借鉴点**：
  1. **Memory-aware是核心壁垒**——LoveAI桌宠必须记住"老婆上周三说想要XX"，下次主动提；
  2. **Sentiment Shield**——发消息前预览"对方看到这句话可能什么感受"，基于微信聊天历史校准语气；
  3. **Relationship tree游戏化**——桌宠桌面上一棵树，关系好就长大，吵架就枯萎。

---

### 24. Maara AI — 实时三方对话AI，双方同时加入，AI听双方表面模式
- **一句话定位**：自称"世界首个实时三方AI对话"——双方加入同一个Couple Space，AI同时听两边，浮现表面模式。
- **算法拆解**：
  - **Couple Space**：双方加入同一空间；
  - AI同时听两边说话；
  - **surfaces the patterns underneath**——浮现表面模式；
  - 提供calm, balanced guidance；
  - 定位"Love isn't the hard part. Talking is."。
- **机制拆解**：
  - 触发：双方同时进入Couple Space；
  - 双人协同：**实时同时在线**；
  - 核心循环：各自说→AI听→AI指出模式→引导。
- **设计拆解**：
  - 实时语音/文字三方对话；
  - 反馈：AI实时插话指模式；
  - 与Coupla类似，但更强调"surface patterns"。
- **理论拆解**：
  - **EFT**——循环(unfinished business)识别；
  - **Gottman"反复吵架的表面议题下是未解决的梦想/需求"**；
  - 学术背景：Taylor & Francis 2025论文"AI as Group Mediator: Triadic Chat-Based Therapy"——算法追踪turn-taking、鼓励沉默方、抑制强势方。
- **对LoveAI的借鉴点**：
  1. **surface patterns**——AI不只调解单次对话，要指出"你们这是第3次因为XX绕回来了"；
  2. **turn-taking公平性算法**——统计双方发言时长/字数，不平衡时提示"该让对方说了"；
  3. **Couple Space**概念——LoveAI桌宠可做一个"双人房间"，老婆电脑+老公手机同时进。

---

### 25. CoupleWork（Maxine版）— 30年临床经验，Maxine语音AI咨询师
- **一句话定位**：BetterLabs AI的旗舰产品，由语音AI咨询师Maxine主导，结合30年夫妻治疗临床经验。
- **补充说明**：与#9为同一产品，此处聚焦Maxine语音层与临床细节。
- **算法拆解**：
  - **Maxine语音AI咨询师**：语音/文字对话，30年夫妻治疗数据训练；
  - **root cause识别**：data-driven识别recurring arguments的根本原因；
  - 框架：Gottman Method + EFT；
  - 私人session+共享session双空间；
  - Plans跟进练习。
- **机制拆解**：
  - 用户流程：描述摩擦→Maxine语音session→布置Plans→下次复盘；
  - 单人/双人模式皆可；
  - 24/7可用。
- **设计拆解**：
  - 语音优先，像和真人咨询师通话；
  - 反馈：结构化session总结+Plans。
- **理论拆解**：
  - **Gottman Method**；
  - **EFT（Sue Johnson）**；
  - 自称"coaching not therapy"。
- **对LoveAI的借鉴点**：
  1. **语音是关键差异**——LoveAI桌宠+Live2D必须开口说话，比文字更有治疗感；
  2. **30年临床经验压缩进prompt**——LoveAI小模型system prompt可塞Gottman+EFT核心要点；
  3. **Plans练习**必须可追踪完成率。

---

### 26. Lumi — Couple Mood Tracker，关系花园游戏化（种子→大树）
- **一句话定位**：把情绪日记+每日任务+mood log种成"关系花园"——从种子长成大树，双人共浇。
- **算法拆解**：
  - **Relationship Garden**：
    - journaling+每日任务+log mood = 浇水施肥；
    - 种子→大树成长曲线；
    - 邀请伴侣共浇shared garden；
  - 高级个人journal；
  - 无复杂AI，核心是游戏化成长可视化。
- **机制拆解**：
  - 触发：每日打卡；
  - 双人协同：共享花园，双方都能浇水；
  - 核心循环：记录→浇水→树长大→庆祝。
- **设计拆解**：
  - 治愈系植物UI；
  - 反馈：树的成长阶段+视觉庆祝；
  - 异步。
- **理论拆解**：
  - **积极心理学**（Seligman）：感恩日记；
  - **行为科学**：可变强化+可视化成长；
  - 隐含 **Gottman情感账户**——每次记录=存款。
- **对LoveAI的借鉴点**：
  1. **桌面养树**——LoveAI桌宠旁边养一棵小树，微信聊天正面互动自动浇水，吵架掉叶子；
  2. **不需要用户主动记**——LoveAI自动从聊天日志"浇水"，零负担；
  3. 游戏化情绪价值>说教。

---

### 27. Unsaid — 100%本地优先AI反思室，MIT开源
- **一句话定位**：100% local-first的AI反思室，MIT开源，让你说出"一直没能说出口的话"。
- **算法拆解**：
  - 三种运行模式：
    - **Hosted**：chat relay一次给LLM后立即丢弃；
    - **BYOK**：浏览器直连用户自己的API key，不经过后端；
    - **On-device (WebGPU)**：LLM完全跑在浏览器本地，chat不离开设备；
  - **WhatsApp Chat Analyzer**：导入聊天记录分析；
  - 核心：private journaling + guided reflection；
  - MIT许可证。
- **机制拆解**：
  - 触发：用户想反思时；
  - 双人协同：单人反思为主；
  - 核心循环：写→AI引导反思→识别模式→下次更深。
- **设计拆解**：
  - 极简、私密；
  - 反馈：AI反思性提问+模式识别；
  - 完全本地。
- **理论拆解**：
  - **反思性实践**（Donald Schön）；
  - **叙事疗法**（White & Epston）——重写自己的故事；
  - 隐私设计= **知情同意伦理**。
- **对LoveAI的借鉴点**：
  1. **MIT开源+本地优先**——LoveAI 4G显存定位可直接借鉴WebGPU/本地小模型路线；
  2. **WhatsApp Chat Analyzer**概念——LoveAI微信解密导入后做同样的事；
  3. **反思室**作为桌宠的"单人模式"——老婆想吐槽但不想让老公看到时，只跟AI说。

---

### 28. SpeakSoftly — NVC脚手架，LLM即时干预，夫妻冲突文本调解
- **一句话定位**：学术研究原型（arXiv 2604.05382，CHI 2026）——用LLM在夫妻冲突文本对话中做just-in-time NVC干预。
- **算法拆解**：
  - **两大核心功能**：
    1. **NVC-Prompt**：检测verbal aggression（言语攻击），建议改写版本，防止升级；
    2. **NVC-Guide**：分析对话，uncover用户的feeling和need，培养self-awareness和perspective-taking；
  - **三档干预深度**：
    - Basic Reminder（基础提醒）；
    - Neutral Guide（中立引导）；
    - Empathetic Guide（共情引导）；
  - 研究：18对夫妻混合方法实验，模拟+真实冲突场景；
  - 结论：Empathetic Guide显著改变行为+认知；Neutral Guide在真实冲突中因认知负荷低反而更有效。
- **机制拆解**：
  - 触发：检测到言语攻击词；
  - 双人协同：文本对话实时side-panel提示；
  - 核心循环：用户打字→检测攻击→建议改写→用户采纳/忽略→复盘。
- **设计拆解**：
  - 嵌入聊天side-panel；
  - 反馈：改写建议+感受/需要标注；
  - 三种干预强度可调。
- **理论拆解**：
  - **非暴力沟通NVC**（Marshall Rosenberg 2003《Nonviolent Communication: A Language of Life》）：观察→感受→需要→请求；
  - "Jackal vs Giraffe ears"——豺耳（批评/指责）vs长颈鹿耳（听需要）；
  - HCI in-situ intervention理论。
- **对LoveAI的借鉴点**：
  1. **微信聊天side-panel实时检测**——LoveAI解密微信后，在用户打字时实时标红攻击词，给改写建议；
  2. **三档干预强度**——关系好时只Basic Reminder，关系差时Empathetic Guide；
  3. **NVC四要素拆解**是小模型最容易做的prompt：observation/feeling/need/request四槽位填充。

---

### 29. Giraffe — Obsidian NVC插件，感受/需要词汇表
- **一句话定位**：Obsidian笔记插件，把CNVC（Center for Nonviolent Communication）官方感受/需要词汇表做成可插入的脚手架。
- **算法拆解**：
  - **感受词汇分类**：Angry/Sad/Joyful…；
  - **需要词汇分类**：Connection/Autonomy/Play…；
  - 可按类别浏览，也可一次聚焦一个词；
  - 每个词带helpful definitions；
  - 数据来源：**Center for Nonviolent Communication (CNVC)**官方词汇表；
  - 用途：journaling，或"sit with something that happened"——搞清楚自己到底在感受什么/需要什么。
- **机制拆解**：
  - 触发：用户写日记/反思时；
  - 双人协同：单人使用；
  - 核心循环：卡住→打开插件→浏览感受词→找到那个词→浏览需要词→找到那个需要→写进笔记。
- **设计拆解**：
  - 侧边栏词汇浏览器；
  - 反馈：词+定义；
  - 完全本地。
- **理论拆解**：
  - **NVC词汇表**（Rosenberg）：Faux Feelings翻译表——把"被抛弃"翻译成"terrified/sad/lonely"，把"需要被接纳"翻译成"inclusion/connection"；
  - "Giraffe"=NVC象征（长颈鹿心脏最大，代表共情；豺代表批评）；
  - 情绪粒度理论（Lisa Feldman Barrett）——越能精确命名情绪，越能调节情绪。
- **对LoveAI的借鉴点**：
  1. **内置中文感受/需要词库**——LoveAI小模型做NVC翻译时，必须基于这个词库而不是自由发挥；
  2. **"帮你找那个词"**——桌宠在用户说不清感受时，弹出词汇表让他点选，比"你现在感觉如何"有效；
  3. Obsidian插件证明：纯词汇表+本地笔记就有价值——LoveAI桌宠可做一个极简版"感受需要选词器"。

---

## 信息不足清单

- **#9 CoupleWork（与#25合并）**：经核实为同一产品（BetterLabs AI / Maxine），已合并说明。
- **#13 Lovon**：存在多个同名产品（夫妻check-in版 vs 单人AI心理治疗版），本拆解按夫妻版（App Store id6772937744）描述；单人治疗版未展开。
- **#14 Arya**：具体算法未公开，公开资料多为融资新闻+Vice/Oprah报道，技术细节不足。
- **#10 Kindred**：存在多个同名产品（findkindred.app约会版 / kindredconnect.app周check-in版 / kindred.flai.chat跨文化版），本拆解按"夫妻关系追踪"最匹配的kindredconnect.app描述。
- **#26 Lumi**：存在多个同名产品（Lumi Couple Mood Tracker / Hushli / Luma+Sol），本拆解按App Store id6757752792描述。
- **#27 Unsaid**：存在多个同名产品（unsaidbyrahulps.lovable.app本地反思室 / myunsaid.com / getunsaidapp.com / Unsaid Couple Talk），本拆解按任务清单指定的"100%本地优先AI反思室MIT开源"描述（即Rahul PS的lovable.app版）。

## 统计

- 完成项目数：29/29（其中#9与#25为同一产品，已在条目内说明）
- 写入路径：F:\LoveAI_Portable\LoveAI-v2\docs\_dig4parts\part04_夫妻修复.md
