# Part 05 · 分手挽回 / 失恋恢复 / 断联追踪 / AI关系建议治疗类竞品·四维深度拆解（25个）

> 用途：直接服务 LoveAI 产品设计（Electron 桌面端 + 微信解密导入 + 自研小模型 + Live2D 桌宠）
> 方法：每个项目拆「定位 / 算法 / 机制 / 设计 / 理论 / 对 LoveAI 借鉴」六段
> 原则：公开信息不足时如实标注「信息不足」，不编造
> 日期：2026-10-27

---

### 1. ExBack（exback.app）
- **一句话定位**：分手后的私人AI教练，24/7在线，可上传WhatsApp聊天记录让AI读懂关系动态，输出"复合或放下"两条路径的执行计划。
- **算法拆解**：
  - 输入：导出的WhatsApp聊天历史（文本export）+ 用户自由对话（"Walk me through what happened the last time you spoke. No summaries — what did you both actually say?"）。
  - 核心：不是单条文案推荐，而是对整个对话动态（dynamic）做LLM级理解——识别谁追谁、谁冷谁热、冲突模式、最后一次对话的具体措辞。
  - 输出结构：每日签到（daily check-ins）、**不直接发送的消息草稿（message drafts you don't have to send）**、"重新连接 vs 向前走"的两分支路径图。
  - 模型未公开，但从产品形态判断是LLM（大概率GPT/Claude）做上下文RAG，把聊天记录作为长期context喂进对话。
- **机制拆解**：
  - 触发：用户刚分手，2am spiral情绪崩溃时打开。
  - 核心循环：① 用户叙述上次吵架细节（禁止概括，必须复述原话）→ ② coach回放式追问（"她原话是什么"）→ ③ 基于聊天历史识别模式 → ④ 给"今天可以做的一件事"。
  - 关键设计：**"草稿但不发送"**——用户想发消息时，AI帮他把冲动落成文字，但留在草稿箱里不发。这是反刍打断+冲动延迟的经典手法。
- **设计拆解**：
  - 极简单页官网，主打"Private by default / No judgement / Available 24/7"三标签。
  - 聊天界面像心理咨询师，开场白是"online · listening"状态点。
  - 无花哨可视化，靠对话质感建立信任。
- **理论拆解**：
  - 叙事疗法（narrative therapy）：通过复述原话把情绪事件变成可审视的文本。
  - 冲动延迟/执行意图（implementation intention, Gollwitzer）：草稿不发 = 用"写下来"代替"发出去"，给前额叶恢复时间。
  - 哀伤双程模型（Stroebe & Schut）："reconnection or moving on"两分支对应loss-oriented vs restoration-oriented。
- **对LoveAI的借鉴点**：
  1. **"复述原话，禁止概括"**——微信解密导入后，LoveAI可以直接把最后50条聊天记录喂给桌宠，桌宠开场白："你们最后一次对话，他说'xxx'，你回'yyy'，对吗？"——比泛泛问"你还好吗"强10倍。
  2. **草稿不发送**功能直接可做：桌宠检测到"想发消息"意图时，弹出"先写给我看，我帮你存草稿，30分钟后你再决定发不发"。
  3. 双路径（复合 vs 放下）开场就让用户选，避免AI一味劝复合或一味劝放下。

### 2. TextPoise（textpoise.com）
- **一句话定位**："下一条该发什么"——给ex/situationship/约会对象/想重新联系的人提供精准回复文案，由人设"Claire Madison"操盘，3条免费回复。
- **算法拆解**：
  - 输入方式二选一：粘贴文本 / **上传对话截图（screenshot upload，OCR）**。
  - 输出：1条可直接复制的下一条文案，附带场景标注（ex/situationship/dating interest/reconnect）。
  - 底层是LLM + 提示工程，核心是把"当前对话切片"映射到"该用哪种话术类型"（轻锚点/道歉/冷处理/幽默）。
  - 无公开概率模型或打分，本质是prompt-driven文案生成。
- **机制拆解**：
  - 触发：用户拿着手机想回复但不敢发，截图上传→秒出文案。
  - 核心循环：截图 → 选场景标签（她是你什么人）→ 出1条文案 → 不满意可换一版。
  - 转化漏斗：3条免费 → 付费解锁更多/订阅。
- **设计拆解**：
  - 强人设"Claire Madison"——真人IP化，降低AI感。
  - "Private by Design: Your conversations stay private"——隐私承诺前置。
  - 极简：一个输入框 + 截图按钮，无仪表盘、无日记、无计划。
- **理论拆解**：
  - 属于"文案僚机"范畴，不主打心理学，主打**社交直觉外包**。
  - 隐含依据：Gottman的"soften startup"（软启动）——避免责备式开场；以及依恋理论中的安全行为——降低被拒绝的焦虑。
  - 本质是把"读空气"这件事LLM化。
- **对LoveAI的借鉴点**：
  1. **截图OCR + 粘贴双输入**——LoveAI有微信解密导入优势，可以直接读本地db，比截图OCR体验高一个维度。
  2. **3条免费文案漏斗**可直接复用：免费出3版（轻/中/重三种语气），第4版起引导订阅。
  3. 人设化（Claire Madison）——LoveAI的Live2D桌宠本身就是人设，比纯文字IP更有记忆点。

### 3. MyEx（iOS App Store, id6770562921）
- **一句话定位**：分手教练App，上传关系历史后输出**复合概率百分比**，配两个AI教练人设Aphrodite（女）/Zeus（男），情绪崩溃时一键Emergency按钮。
- **算法拆解**：
  - 输入：上传的关系/聊天历史（"Upload your relationship"）。
  - 核心输出：**复合概率百分比**——"AI-powered analysis presents the probability of getting back together as a concrete percentage. Not intuition — analysis."
  - 底层：隐私政策里明确写了用 **Anthropic Claude API** 处理输入做个性化生成；百分比具体算法未公开（推断是LLM对聊天质量、分手原因、互动频率、最后联系时间等维度做加权打分）。
  - 双人设：Aphrodite / Zeus 两个system prompt风格的AI教练，用户按偏好选性别语气。
- **机制拆解**：
  - 核心循环：① 上传聊天/关系数据 → ② 出"复合概率%"仪表盘 → ③ 选定Aphrodite或Zeus每日陪伴对话 → ④ Emergency Moment按钮：情绪崩溃时一键进入急救对话流程 → ⑤ 跟踪no-contact天数。
  - Emergency按钮是关键设计——"right by your side during emotional crashes"。
- **设计拆解**：
  - 数字仪表盘式UI（大字号百分比是视觉焦点）。
  - 双教练头像切换（维纳斯/宙斯神话IP）。
  - 紧急按钮类似SOS红按钮，常驻界面底部。
- **理论拆解**：
  - **依恋理论**（attachment）：男女教练可选对应不同依恋偏好的用户需求。
  - **认知评估理论**：把"我还有没有希望"这个焦虑，外化成一个百分比数字，降低不确定性带来的rumination。
  - **紧急心理急救（psychological first aid）**：SOS按钮设计。
- **对LoveAI的借鉴点**：
  1. **复合概率仪表盘**——LoveAI可用本地小模型对微信聊天数据算一个粗糙分（聊天频率、最后联系时间、是否互删、冲突词频），做成桌宠头顶的小仪表。这是强留存钩子。
  2. **Emergency SOS常驻按钮**——桌宠右键菜单一键进入"急救模式"，跳过寒暄直接进入CBT接地练习。
  3. 双性别人设——Live2D可以做多套皮肤/声线切换。

### 4. NoContact（冷静期App）
- **一句话定位**：基于Gottman + CBT + 依恋研究三大理论的结构化no-contact计划App，不是聊天玩具，是按日推进的行为疗程。
- **算法拆解**：
  - 输入：分手日期、关系基本信息（时长、分手原因、是否有共同联系）。
  - 核心：**结构化日程生成器**——不是开放对话，是按天解锁的任务清单（类似90天计划的前端）。
  - 数据流：分手日期 → 天数计算（day 1, day 7, day 30...）→ 匹配当天的理论模块（Gottman四骑士识别 / CBT认知重评 / 依恋风格洞察）→ 当日练习。
  - 模型：规则引擎为主，LLM只负责把练习内容用个性化语言包装。
- **机制拆解**：
  - 触发：用户启动no-contact计划当天。
  - 核心循环：每日打开 → 看到"今天是断联第X天" → 完成当日1个理论模块练习（如"今天识别你在这段关系里的Gottman四骑士里最常出现哪个"）→ 情绪签到 → 解锁下一天。
  - 反破功机制：检测到"想联系前任"时，弹出当日配套的延迟练习（如"先写一封不发送的信"）。
- **设计拆解**：
  - 进度条式（X/45天）+ 每日卡片。
  - 理论标签前置（Gottman/CBT/Attachment）建立专业信任。
  - 无开放聊天窗口，强调"结构化"。
- **理论拆解**：
  - **Gottman四骑士**（Criticism/Contempt/Defensiveness/Stonewalling）——复盘关系里你俩的沟通毒药。
  - **CBT认知重评**——识别"我这辈子再也找不到更好的"这类自动负性思维并替换。
  - **依恋理论**——识别自己是焦虑型/回避型/安全型，理解断联期的焦虑来源。
  - **哀伤阶段模型**（Kubler-Ross或Worden四任务）——结构化进度对应阶段推进。
- **对LoveAI的借鉴点**：
  1. **纯规则引擎做90天骨架**——LoveAI的SQLite + 日期算术就能跑，零LLM成本，适合P0优先级（参考方案C-6/C-7）。
  2. **理论标签当UI装饰**——桌宠每日弹出"今天教你识别Gottman四骑士"，比鸡汤有权威感。
  3. 每日一个练习的"解锁感"——做成桌面通知，比App打开率高。

### 5. Master Attraction（masterattraction.com，Dan Bacon）
- **一句话定位**：老牌约会教练Dan Bacon的付费社区+课程，24/7 AI分身"Dan Bacon AI"作为会员权益，本质是真人教练IP的LLM蒸馏。
- **算法拆解**：
  - 不是独立App，是社区站内聊天。
  - 核心：把Dan Bacon十年教学内容/课程/FAQ做RAG，让LLM以"Dan Bacon口吻"回答"该说什么/怎么做/怎么建立自信"。
  - 与纯GPT的差异："Unlike other AI tools, which pull information from the entire archive of the internet... Dan Bacon AI exclusively uses Dan Bacon's proven advice"——**限定知识源**避免幻觉。
- **机制拆解**：
  - 会员制：月费包含 Ask Dan (Live) 月度真人视频群聊 + 24/7 Dan Bacon AI。
  - 核心循环：用户遇到具体情况（"她已读不回怎么办"）→ 直接问AI → AI用Dan话术回 → 不满意可在社区论坛发帖或等月度群聊。
  - 不主打"分手挽回"，主打"吸引女性"，但ex-back场景包含在内。
- **设计拆解**：
  - 传统课程网站+社区论坛形态，AI只是其中一个功能tab。
  - 真人IP照片/视频建立权威，AI作为7×24补位。
- **理论拆解**：
  - 不是学术流派，是pickup/dating coach流派——"自信框架（frame）"、"稀缺性"、"推拉"。
  - 隐含社会学习理论（Bandura）：模仿权威教练的话术。
- **对LoveAI的借鉴点**：
  1. **"限定知识源"RAG**——LoveAI的桌宠不能是万能GPT，必须限定在"你和前任的聊天历史+关系常识"里回答，避免给无关建议。
  2. 真人IP蒸馏思路——如果LoveAI未来有KOL合作，可以把KOL的内容灌进去做"某某AI分身"。
  3. 社区+AI混合——AI先接住情绪，复杂问题导到真人/社区。

### 6. ex.skill / Ex-Partner.skill（开源，Claude Code skill / EasyClaw skill）
- **一句话定位**：把前任的微信/QQ聊天记录、社交媒体截图、照片（含EXIF）**蒸馏**成一个可交互的AI前任聊天机器人，作为"关系记忆库+数字孪生"用于反思、告别、closure。
- **算法拆解**：
  - 输入：微信/QQ导出的聊天记录、社交截图、照片EXIF元数据、用户自述的花名/关系时长/性格标签。
  - 处理流程（/create-ex）：① 基础信息录入 → ② 原材料导入 → ③ LLM分析生成**两份文档**：
    - **Relationship Memory**（关系记忆：时间线、关键事件、共同梗、分手原因）
    - **Persona文档**（5层人格：词汇习惯、情绪表达、典型句式、关系立场、价值观）
  - 输出：一个本地Skill文件，之后可通过 /reflect {slug} 命令与"AI前任"对话。
  - 后续命令：/update-ex {slug} 更新记忆。
- **机制拆解**：
  - 触发：用户想"再和他说说话"或"复盘这段关系到底哪错了"。
  - 核心循环：创建 → 随时跟AI前任对话（他用前任的语气回你）→ /reflect 做反思引导 → 关系 lessons 沉淀。
  - 伦理声明：EasyClaw版明确写"Only with material you have the right to use and the living person's explicit permission"（参考ExChat）。
- **设计拆解**：
  - 命令式CLI/skill形态（/create-ex, /reflect），不是普通聊天App。
  - 双文档结构是核心UX：用户能看到"我的关系记忆"这份文档，本身就是疗愈（叙事外化）。
- **理论拆解**：
  - **空椅技术（empty chair, Gestalt）**——和"AI前任"对话本质是空椅疗法的数字化，把未竟事务（unfinished business）外化。
  - **叙事疗法**——把散乱的聊天记录整理成一份"关系故事"，获得掌控感。
  - **声音克隆/人格克隆伦理**——高危变体：如果克隆的是前任的实时声纹/照片，可能构成骚扰；开源项目本身定位是"自我疗愈/closure"，不是骚扰工具。
- **对LoveAI的借鉴点**：
  1. **这是LoveAI的核心杀手锏场景**——LoveAI有微信解密导入能力，直接可以做/create-ex：把和某人的全量聊天记录蒸馏成"关系记忆.md + 人格.md"本地文件。
  2. **双文档结构**非常值得抄：一份Memory（事实）一份Persona（语气），桌宠在这两个文档上RAG，回答"他当时为什么那么说"远比泛泛安慰精准。
  3. **/reflect命令**——定期让桌宠问用户"这段关系你学到了什么"，把对话从反刍导向反思。

### 7. noexes（iOS, id6766414229）
- **一句话定位**：语音AI失恋陪伴，**用你自己的声音安慰你**（10秒录音样本做声音克隆），专打3am spiral、想发消息、麻木感等关键时刻。
- **算法拆解**：
  - 输入：10秒人声样本录音（**克隆的是用户本人声音，不是前任**——这是关键伦理设计）。
  - 核心：TTS声音克隆（大概率ElevenLabs/Fish Audio类服务）+ LLM对话引擎。
  - 数据流：情绪触发词/时段（凌晨3点）→ 触发特定剧本（3am spiral专用话术）→ 用用户自己的声音念出安慰语。
  - 输出：语音为主，文字为辅。
- **机制拆解**：
  - 触发场景四个明确列出：**3am spiral / the urge to text / the morning after / the numb day when you can't feel anything at all**。
  - 核心循环：深夜情绪崩溃打开 → 听到"自己的声音"说"hold on, don't text" → 引导做冲动延迟练习 → 回到断联。
  - 关键设计：用自己的声音安慰自己，避免"被前任声音勾回来"的反效果，也规避了克隆前任声音的伦理雷区。
- **设计拆解**：
  - 语音优先UI：打开即说话，不是打字。
  - 无仪表盘、无打卡，主打"warm, shame-free"。
  - 核心目标单一：helping you hold your no-contact。
- **理论拆解**：
  - **冲动控制（urge surfing, McKay）**：把"想发消息"当一股浪，等它过去，而不是压抑。
  - **自我同情（self-compassion, Neff）**：用自己的声音 = 切换到"如果是好朋友对我说话"的第三人称视角。
  - **声音克隆伦理**：克隆本人声音是安全变体；克隆前任声音会强化rumination、构成骚扰风险，被产品方明确规避。
- **对LoveAI的借鉴点**：
  1. **四个关键时刻剧本**（3am spiral / urge to text / morning after / numb day）——桌宠可以按系统时段+聊天行为识别自动触发。
  2. **用用户自己声音TTS**——比AI女声/男声更有"内在对话"感，未来可作为付费皮肤。
  3. **伦理红线**：LoveAI如果做声音功能，默认克隆用户本人声音，绝不默认克隆前任；必须二次确认+授权（参考方案文档已标注）。

### 8. Move Onn（iOS, id6756257090）
- **一句话定位**：5个不同性格AI朋友陪你走出分手，按性别分治愈路径，主打"有毒积极/临床话术/鸡汤"都不要，要真朋友感。
- **算法拆解**：
  - 输入：用户自由倾诉 + 每日情绪签到。
  - 核心：**5个AI人格**（已知Ara = warm, deeply empathetic；其余4个未完整公开，但定位包含"直言不讳"类）。
  - 性别分流："Gender-specific healing paths (men and women process breakups differently)"——同一情绪，按性别给不同剧本。
  - 输出：AI对话 + 每日情绪签到记录。
- **机制拆解**：
  - 触发：2am想发消息、日常低落。
  - 核心循环：选一个"像真朋友"的AI人格 → 每日check-in → AI给当下陪伴 → 不push打卡、不push计划。
  - 明确反模式：No toxic positivity / No clinical therapy speak / No cringe self-help——刻意和传统心理App拉开差异。
- **设计拆解**：
  - 5个AI头像可选，切换像换聊天对象。
  - 对话语气偏"朋友吐槽"而非"咨询师分析"。
- **理论拆解**：
  - **社会支持理论**：女性倾向情绪表露（tend-and-befriend），男性倾向问题解决（fight-flight）——性别分流背后是Taylor的tend-and-befriend vs 经典fight-flight差异。
  - **真实性原则（congruence, Rogers）**：反toxic positivity = 不强迫积极，先共情。
- **对LoveAI的借鉴点**：
  1. **多人格Live2D皮肤**——桌宠可以有"暖听型Ara"、"直球型"、"吐槽型"几套人格包，按用户偏好切换。
  2. **性别分流剧本**：同一失恋事件，对男性用户给"下一步行动清单"，对女性用户给"情绪空间"——这是低成本高效果的prompt分流。
  3. 反鸡汤定位本身就是差异化卖点——LoveAI桌宠说话可以带点损友感，不要太治愈系。

### 9. Heal Space（Google Play）
- **一句话定位**：失恋恢复综合App，AI对话+治疗日记+每日小步骤三件套，帮用户在分手后把"每件小事都变重"的状态逐步拉回。
- **算法拆解**：
  - 输入：AI对话文本、日记文本、每日小任务完成情况。
  - 核心（结合任务书标注与公开信息）：引导式日记里**识别反刍模式**——AI检测到用户连续几天写同一主题（前任/分手场景），主动温柔切换到"当下锚定"主题（今天身体感受/窗外/一件小事）。
  - 数据流：日记文本 → 主题聚类（LLM embedding）→ 反刍频次统计 → 触发切换话术。
- **机制拆解**：
  - 触发：用户连续打开日记写同一内容。
  - 核心循环：AI对话（倾诉）→ 治疗日记（结构化记录）→ 每日小步（1件可完成的事）→ 情绪曲线记录。
  - 反刍打断：不是打断倾诉，而是"你已经在这里待了好几天了，今天试试写这个"。
- **设计拆解**：
  - 三栏式：对话/日记/任务。
  - 视觉风格偏柔和。
- **理论拆解**：
  - **反刍思维（rumination, Nolen-Hoeksema）**：反刍≠反思，反复想同一负面内容会延长抑郁。
  - **行为激活（behavioral activation）**：每日小步 = 不用想通，先做一件事。
  - **正念锚定（grounding）**：切换到当下感官。
- **对LoveAI的借鉴点**：
  1. **反刍检测**——LoveAI的桌宠每天读用户的对话记录，统计"前任"关键词出现频次，连续3天同主题→桌宠主动说"你今天要不要聊聊别的？"。参考方案C-8。
  2. **每日小步**：桌宠每天弹一个"现在可以做的一件1分钟的事"（喝口水/开窗/拉伸），行为激活。
  3. 三件套组合（对话+日记+任务）比纯聊天留存高。

### 10. LuluCare（lulucare.app，iOS/Android）
- **一句话定位**：结构化AI咨询（不是陪聊），针对焦虑/分手/关系压力，每次咨询结束自动出**咨询摘要**，多次咨询连成**个人成长路线图**。
- **算法拆解**：
  - 输入：用户自由倾诉，但对话流程是**有结构的**（引导式对话，不是开放聊天）。
  - 核心：
    - **Deep Insights**：Lulu（助手名）蒸馏核心冲突和模式——"为什么你放不下/为什么你过度思考/为什么你讨好型"。
    - **Session Summary**：每次对话结束自动生成摘要。
    - **Growth Roadmap**：多次session摘要拼接成长期路线图，看到模式如何演变。
    - **Journal Notes**：日记模块，把散乱感受串成成长线。
- **机制拆解**：
  - 触发：用户预约式打开（不是即时随聊），每次像"一次咨询"。
  - 核心循环：进入session → Lulu结构化提问 → 用户回答 → session结束 → 自动出摘要 → 摘要累积进roadmap。
  - 明确边界："LuluCare不适用于紧急或危机情况"——免责声明前置。
- **设计拆解**：
  - 咨询卡片式UI，每次session是一张可回看的卡片。
  - 成长路线图像时间线，能看到自己的模式演变。
  - 隐私承诺：不用于第三方广告。
- **理论拆解**：
  - **结构化心理咨询**（person-centered + CBT混合）：不是随便聊，是咨询师框架下的提问。
  - **叙事身份（narrative identity, McAdams）**：把多次session串成"我的成长故事"，获得自我连续性。
  - **模式识别**：用LLM做跨session的pattern detection，类似人格障碍/依恋模式的长期画像。
- **对LoveAI的借鉴点**：
  1. **每次对话自动出摘要**——桌宠每天结束时给用户一份"今天你们聊了什么+核心模式"的markdown，本地存盘。这是LoveAI差异化：因为有本地db，摘要可以长期积累。
  2. **Growth Roadmap**：把100天的摘要拼成一张可视化时间线，用户能看到"第30天我还在想他，第60天我开始谈工作"——这是强留存+强传播素材。
  3. 危机免责声明前置——LoveAI也要做：检测到自伤关键词时必须给出热线，不要硬接。

### 11. After Us（afterus.app）
- **一句话定位**：no-contact计时器 + 引导式日记 + 每日结构化恢复空间，核心是"设一个开始日期，看到你已经走了多远"。
- **算法拆解**：
  - 输入：分手日期/最后互动日期（用户手动设置start date）。
  - 核心：
    - **计时器**：实时显示days/hours/minutes since last interaction。
    - **引导式日记**：基于8步科学恢复playbook（来自其博客文章），每步配对应日记prompts。
    - **依恋风格测验**：anxious/avoidant/secure分型，解释"为什么同一件分手对你打击更大"。
  - 无AI对话核心，主打结构化（AI是辅助）。
- **机制拆解**：
  - 触发：用户打开App想看"今天断联第几天了"。
  - 核心循环：看计时器 → 完成当日日记prompt → 看到进度条推进 → 里程碑（7天/30天/90天）给庆祝动画。
  - 反破功：破功后重新设start date，不清零历史（保留"你曾坚持过X天"）。
- **设计拆解**：
  - 大数字计时器是视觉中心（类似苹果健身环）。
  - 日记引导不是空白框，是给prompt的。
  - 附件测验是个性化入口。
- **理论拆解**：
  - **依恋理论**：anxious attachment在断联期最痛苦，需要更长耐心。
  - **目标梯度效应（goal gradient, Hull）**：越接近目标，人越有动力——进度条可视化利用这个心理。
  - **自我决定论（SDT）**：自主感（自己设日期）+ 胜任感（每天完成）+ 连接感（情绪被命名）。
- **对LoveAI的借鉴点**：
  1. **断联计时器是P0功能**——桌宠状态栏显示"断联第X天"，纯SQLite+日期算术，零LLM成本（参考方案C-6）。
  2. **破功不清零**——保留历史记录，桌宠说"你之前坚持了17天，这是你的战绩"，而不是"你失败了"。这是反耻感设计。
  3. **依恋测验作为入口**——首次分手引导时跑一个10题小测验，之后所有剧本按依恋类型分流。

### 12. Echo: Break The Cycle（iOS, id6764604877）
- **一句话定位**：基于研究的**90天失恋恢复计划**，AI日记陪伴 + 逐日断联追踪 + **通过iMessage主动check-in**，让你"永远不是一个人在扛"。
- **算法拆解**：
  - 输入：分手日期、每日日记文本、情绪签到。
  - 核心：**90天四阶段程序**（4阶段解锁，参考方案C-7）：
    - 阶段1（day 1-30）：stabilize——睡眠/断联/情绪命名
    - 阶段2（day 31-60）：routines——日常重建
    - 阶段3（day 61-80）：identity——自我概念/价值观
    - 阶段4（day 81-90）：reappraisal——复盘关系/做决定
  - 每个阶段有对应的情绪曲线预期（"第14天左右会有反弹"）。
  - 输出：每日一个小行动 + iMessage主动推送check-in。
- **机制拆解**：
  - 关键差异：**通过iMessage主动check-in**——不是等用户打开App，而是Echo作为iMessage联系人主动来问"今天怎么样"，降低启动阻力。
  - 核心循环：Day N到达 → iMessage推送 → 用户在iMessage里回一段 → Echo日记入库 → 给一句反馈+当日小行动 → 解锁下一天。
  - 断联追踪逐日记录，破功自动提醒重启阶段。
- **设计拆解**：
  - 90天进度条是主视觉。
  - iMessage原生体验 = 不用单独学App。
  - 日记不是长文本框，是"像聊天一样"。
- **理论拆解**：
  - **哀伤阶段模型**（Kubler-Ross/Worden四任务）：四阶段对应"接受失去→经历痛苦→重新适应→投入新生活"。
  - **执行意图（implementation intention）**：iMessage主动推 = 环境提示替代意志力。
  - **行为激活**：每天小行动。
- **对LoveAI的借鉴点**：
  1. **90天四阶段解锁模型**直接抄（参考方案C-7）：阶段1-4按天数解锁，每阶段情绪预期不同，桌宠话术随之变化。
  2. **主动check-in思维**：LoveAI是桌面端，天然具备"主动弹出来"的能力——桌宠每天定点戳一下，比移动端iMessage还自然。
  3. "情绪曲线预期"——提前告诉用户"第14天会反弹，正常"，降低用户对情绪的二次焦虑。

### 13. axolotl-dating（蝾螈式再生约会）
- **一句话定位**：以"蝾螈（axolotl）能再生心脏/肢体/脊髓"为隐喻的约会理念/skill，主打"心碎后再生"——不是修复伤疤，而是长出全新组织。
- **算法拆解**：
  - **信息不足**：公开渠道（Skywork skill hub）只查到"Regenerative Dating / Healing Love"的概念描述，未见独立App、算法、数据流。
  - 已知：定位是"创建一个体现再生品质的profile → 连接他人"，偏dating理念而非工具。
- **机制拆解**：
  - 概念层面：把心碎比作蝾螈断肢——不是"治愈伤疤"（scar），而是"去分化→再增殖→长出全新组织"（regeneration without scarring）。
  - 无公开触发机制。
- **设计拆解**：
  - 隐喻符号系统：蝾螈形象作为品牌图腾。
  - 具体UI信息不足。
- **理论拆解**：
  - **后创伤成长（post-traumatic growth, Tedeschi）**：不是回到从前，而是长出新的自我。
  - **去隐喻**：用生物学隐喻降低"我坏掉了"的羞耻感。
- **对LoveAI的借鉴点**：
  1. **隐喻系统可抄**：桌宠在用户最痛苦时不说"会好起来的"，说"你现在是blastema（芽基）状态——看起来是一团未分化的细胞，但这就是再生的开始"。这种生物学隐喻比鸡汤高级。
  2. **"无疤再生"概念**：失恋不是留下伤疤，而是长出新组织——这是反耻感叙事。
  3. 信息不足，建议LoveAI不要把它当功能竞品，只当叙事灵感。

### 14. Vent Now（ventnow.ai / Aspen）
- **一句话定位**：情感支持专用AI伴侣"Aspen"，文字/语音双通道，**跨会话记住你的故事、情绪、触发模式**，可以直接在iMessage里聊。
- **算法拆解**：
  - 输入：自由倾诉文本/语音，iPhone/Android/Web/iMessage多通道。
  - 核心：
    - **长期记忆**：Aspen remembers prior conversations, connects moods, triggers, recurring patterns over time——不是每次当陌生人。
    - **情绪追踪**：mood tracking + 引导呼吸 + 冷静练习。
    - **模式识别**：AI insights "connect the dots between your emotions and actions"，识别recurring patterns and triggers。
  - 输出：当下回复 + 跨会话模式洞察。
- **机制拆解**：
  - 触发：用户主动vent，或在iMessage里直接发消息。
  - 核心循环：倾诉 → Aspen接住 → 指出"这和你上周说的XX是同一个模式" → 给一个当下练习（呼吸/grounding）。
  - 关键：**"not treating every hard night as a brand new stranger"**——长期记忆是核心差异。
- **设计拆解**：
  - iMessage原生入口（美国号码）——用户不需要开新App。
  - 极简：对话窗口 + 情绪曲线。
- **理论拆解**：
  - **CBT认知模型**：情绪-行为-触发点的连锁分析。
  - **图式治疗（schema therapy）**：识别反复出现的模式（schema）。
  - **情绪聚焦疗法（EFT）**：先命名情绪，再处理。
- **对LoveAI的借鉴点**：
  1. **长期记忆是核心壁垒**——LoveAI桌宠天然有本地db，必须把"跨会话记忆"做透：每次用户来聊，桌宠开口说"你前天说老板骂你，今天还在想吗？"
  2. **iMessage原生入口思路**：LoveAI桌面端可以做成"开机即驻留"，比iMessage更轻。
  3. **跨会话模式洞察**：每周给用户一份"这周你反复提到的3个触发点"。

### 15. ILTY（ilty.co）
- **一句话定位**：反"just breathe"的tough-love AI心理陪伴，主打**5个不同风格AI人格**（领头是Mr. Relentless——直球、挑战借口、要求你今天就做事），免费下载，订阅$12.99/月或$99/年。
- **算法拆解**：
  - 输入：诚实情绪打分（rate how you actually feel, not how you're supposed to feel）+ 选当前时刻需要的companion。
  - 核心：
    - **5个人格system prompt**：Mr. Relentless（直球行动派）/ Stoic Advisor（斯多葛哲学）/ The Architect（系统化）/ Mindful Guide（温和）/ 第5个未完整公开。
    - **同一用户消息给不同人格会得到 genuinely different 回复**——不是皮肤，是真的不同prompt。
    - **会话→目标/习惯/每日行动**：sessions turn into goals, habits, daily action，可追踪。
  - 输出：push back（挑战）式回复，不是validation式。
- **机制拆解**：
  - 循环三步：① Check in honestly（情绪打分+选人格）→ ② Talk it out（AI会push back，不敷衍）→ ③ Do the work（session自动转化为目标/习惯/每日行动）。
  - 关键设计：**confrontation-as-feature**—— bluntness不是包装，是产品本身。需要温柔时一键切到Mindful Guide。
- **设计拆解**：
  - 5人格切换像换聊天对象。
  - 情绪打分前置（不是空白聊天窗）。
  - 明确"not for everyone, not trying to be"——反主流定位。
- **理论拆解**：
  - **动机式访谈的对立面**：不是reflective listening，是**挑战式引导（confrontational therapy）**——针对长期回避/借口型用户。
  - **ACT接纳承诺疗法**：session→目标=commitment to action。
  - **人格匹配（personality match）**：不同用户对不同风格反应不同，给选择权。
- **对LoveAI的借鉴点**：
  1. **5人格Live2D皮肤**——LoveAI桌宠可以有"催行动型/哲学型/温和型/系统化型"几套prompt，用户按当下状态切换。这是桌宠差异化核心。
  2. **"push back"话术库**：当用户反复说"我就是忘不掉他"，桌宠不能只会共情，要会说"你已经说同样的话第12次了，今天真的不打算做点别的？"——tough-love是反鸡汤的关键。
  3. session→目标转化：每次聊天结束桌宠自动提炼1个"明天可以做的具体动作"。

### 16. Yana（yana.ai，拉美起家，1700万下载）
- **一句话定位**：拉美起家的AI情感陪伴，1700万下载/35国/23亿条消息交换，基于**CBT（认知行为疗法）+ 其他科学验证方法**的心理工具，情绪追踪+模式识别。
- **算法拆解**：
  - 输入：24/7自由对话 + 情绪log（mood/anxiety/stress/depression多维打分）+ 反思文本。
  - 核心：
    - **CBT工具箱**：基于CBT的结构化练习（不是开放聊天）。
    - **情绪多维追踪**：anxiety/stress/depression三个独立维度打分。
    - **Analyze视图**：把log转成趋势图，"look at trends, not single days"。
    - **2B版AARI**：面向企业/EAP的版本，provider能看到用户趋势。
  - 数据：92%用户报告session后感觉更好；4.8星/20万评。
- **机制拆解**：
  - 触发：用户随时vent。
  - 核心循环：倾诉 → Yana给CBT工具（如认知重构表）→ log情绪 → 长期看到趋势。
  - 关键：从2016年众筹起家，2025年转型AI-based系统+订阅，是这个赛道最成熟的商业样本。
- **设计拆解**：
  - 情绪log视图（mood scales）+ Analyze趋势图。
  - 西/葡/英多语言，拉美市场深度本地化。
- **理论拆解**：
  - **CBT**：自动负性思维识别+重构。
  - **情绪监测（affective monitoring）**：长期log比单次情绪价值大。
  - **行为激活**：每日小练习。
- **对LoveAI的借鉴点**：
  1. **多维情绪打分**：桌宠每天问一次"焦虑几分/压力几分/低落几分"（1-5），攒成曲线，本地可视化。
  2. **CBT工具箱**：把"思维记录表"做成桌宠一键弹出的卡片——识别自动思维→证据→替代解释。
  3. **商业化路径参考**：Yana从众筹→订阅→2B EAP，LoveAI未来可走C端桌宠订阅→B端桌面部署。

### 17. Friend chatbot（乌克兰战区RCT，2025 BMC Psychology）
- **一句话定位**：为活跃战区焦虑女性设计的即时情感支持chatbot，**104人RCT验证**：vs真人心理治疗师每周3次×60分钟，chatbot每日支持组焦虑分下降30-35%（真人组45-50%）。
- **算法拆解**：
  - 输入：日常即时文本倾诉。
  - 核心：**emotionally responsive psychological support**——即时（real-time）、情感响应。
  - 评估工具：Hamilton焦虑量表（HAMA）+ Beck焦虑量表（BAI），RCT随机分组，t检验分析。
  - 关键数据：真人组HAMA降45%/BAI降50%；chatbot组HAMA降30%/BAI降35%。
- **机制拆解**：
  - 场景：战区——治疗师稀缺、创伤随时发生、夜间无法出门。
  - 核心循环：危机时刻 → chatbot即时接住 → 每日支持 vs 真人每周3次。
  - 结论：chatbot情感深度不如真人，但**可扩展/即时/可用**，在治疗师稀缺场景价值明确。
- **设计拆解**：
  - 极简chat界面，无花哨功能。
- **理论拆解**：
  - **创伤知情照护（trauma-informed care）**：战区场景强调安全/信任/选择/赋能。
  - **阶梯照护（stepped care）**：AI做第一级，真人做高级——hybrid模型。
- **对LoveAI的借鉴点**：
  1. **RCT数据背书**：LoveAI对外宣传可以引用"chatbot能降焦虑30-35%"这个具体数字，比"陪伴你"硬。
  2. **hybrid定位**：LoveAI桌宠是第一级（7×24接住），严重时引导到真人热线/诊所——不要假装能替代真人。
  3. **即时性价值**：在"治疗师不在场"的时刻（凌晨3点/刚分手/刚被骂），AI的价值最大——这正是桌宠的场景。

### 18. Youper（youper.co，2026.9.30关闭）
- **一句话定位**：AI情绪健康先驱，**每日情绪签到+模式识别**为核心，基于CBT+ACT，短session（3-7分钟），2026年9月30日停运——机制仍可借鉴。
- **算法拆解**：
  - 输入：每日情绪check-in（情绪打分）+ 对话文本。
  - 核心：
    - **情绪模式分析（mood analytics）**：随签到累积，app构建"情绪画像"，让用户看到趋势和"什么会触发情绪变化"。
    - **短session 3-7分钟**：适配忙碌用户，不是长咨询。
    - **CBT+ACT双理论底座**：peer-reviewed publications背书。
  - 输出：情绪趋势图 + 简短引导。
- **机制拆解**：
  - 核心循环：每日check-in → app log情绪 → 长期累积出模式 → 用户看到"原来我周三总是低落"。
  - 关键设计：**self-monitoring本身就是治疗**（Nolen-Hoeksema的情绪反刍研究显示，把情绪外化为数据比在脑子里想有效）。
- **设计拆解**：
  - 情绪趋势图是主视觉。
  - 对话式journal（不是空白日记本）。
- **理论拆解**：
  - **CBT认知模型**：情境→思维→情绪→行为的连锁识别。
  - **ACT接纳承诺**：情绪命名+接纳，而非压抑。
  - **自我监测（self-monitoring）**：行为疗法基本技术。
- **对LoveAI的借鉴点**：
  1. **短session适配桌面端**：桌宠每次互动3-7分钟即可，不用长聊。
  2. **情绪趋势图**：LoveAI本地可视化——用户能看到"我分手后第1-7天情绪最低，第30天回升"，这是数据驱动的安慰。
  3. **Youper停运教训**：纯AI心理陪伴赛道商业化难，LoveAI必须差异化（桌面端+微信数据+桌宠），不能只是"又一个聊天App"。

### 19. Talk to Soul（talktosoul.com）
- **一句话定位**：人格测试驱动的AI人生伴侣——先做科学人格问卷（16型等），拿到"清晰地图"（优势/压力模式/关系循环），再用AI解读+给微步行动。
- **算法拆解**：
  - 输入：人格问卷（16型指示符等科学量表）。
  - 核心：
    - **问卷→维度分数**：用attached scoring rules把答案转成维度/类型分。
    - **AI解读**：模型拿到分数context + 用户当下处境，给个性化解读（明确声明AI输出可能incomplete/overconfident/wrong，需对照生活经验）。
    - **关系循环识别**：strengths / stress patterns / relationship loops。
  - 输出：clarity map + tailored prompts（微步行动）。
- **机制拆解**：
  - 三步：① 做人格测试 → ② 看清晰地图 → ③ 把洞察转成micro-moves（小习惯/选择调整）。
  - 关键设计：**不是给永久标签，是帮用户notice recurring pattern**。
  - 明确边界：not therapy / not clinical diagnostic tool。
- **设计拆解**：
  - 人格报告可视化（清晰地图）。
  - 微步prompt列表。
- **理论拆解**：
  - **人格心理学**（Big Five / MBTI）：框架化自我认知。
  - **图式治疗**：recurring pattern识别。
  - **行为激活**：micro-moves。
- **对LoveAI的借鉴点**：
  1. **先测后聊**：LoveAI桌宠首次对话前跑一个10题依恋/人格小测验，之后所有对话按结果分流。
  2. **"关系循环"概念**：识别"你每次恋爱都遇到同一类问题"——用聊天历史数据做这个识别非常合适。
  3. **免责声明模板**：talktosoul的methodology页面是好范本——明确AI可能错，不要假装权威。

### 20. Luckpal（toolify收录）
- **一句话定位**：AI东方命理（八字/紫微斗数/天干地支）+ 语义伴侣，含**关系爱情分析报告**，是"命理+关系建议"混合品类。
- **算法拆解**：
  - 输入：出生时间/生辰（八字排盘）。
  - 核心：
    - **多维排盘引擎**：天干地支、紫微十四主星、三方四正。
    - **AI语义伴侣**：理解用户关切，把命理结论翻译成建议/行动提示。
    - **专业报告**：Personal Destiny / Career & Wealth / **Relationships & Love** / Health / Annual Forecast。
    - **十神原型 + 名人盘**对照。
- **机制拆解**：
  - 核心循环：输入生辰 → 排盘 → AI用"东方命理师"人设解读 → 给关系/爱情建议。
  - Conversation Mode：可以像跟算命先生对话一样追问。
- **设计拆解**：
  - 排盘图可视化（命盘）。
  - AI对话界面（东方命理师人设）。
- **理论拆解**：
  - **不是现代心理学**，是文化产品——东方命理（八字/紫微）作为意义系统。
  - **控制感幻觉（illusion of control）**：命理给不确定的感情一个确定解释，降低焦虑。
  - 用户偏好：玄学咨询需中立，不结合现实解读（见用户偏好）。
- **对LoveAI的借鉴点**：
  1. **"命理+AI"作为皮肤**：LoveAI桌宠可以做一套"东方命理师"人格包——输入生辰给关系分析。但注意用户偏好：只论卦象不谈实际，不建议。
  2. **报告模板**：LoveAI可以做"关系分析报告"（基于微信聊天数据），替代命理作为科学版"清晰地图"。
  3. 谨慎：命理类产品是流量入口但不是LoveAI主航道，做皮肤即可。

### 21. Seika Kuai（SeikakuAI）
- **一句话定位**：AI驱动的MBTI人格诊断App，不只是给浅类型标签，而是用AI解读反思性问题，输出详细人格报告——含关系tips/冲突解决/职业建议。
- **算法拆解**：
  - 输入：精心设计的反思性问题（thought-provoking questions，不是简单MBTI选择题）。
  - 核心：
    - **AI分析答案**（advanced AI algorithms）→ 深度人格洞察：strengths / weaknesses / learning styles。
    - **报告**：自然优势、常见盲区（blind spots）、压力应对方式。
    - **延伸建议**：career suggestions / relationship tips / conflict resolution strategies / stress management。
- **机制拆解**：
  - 核心循环：答题 → AI解读 → 详细报告 → 后续可追问个性化建议。
  - 不是"测完就走"，是测完持续对话。
- **设计拆解**：
  - 人格报告可视化。
  - 互动问答式答题（不是问卷式）。
- **理论拆解**：
  - **MBTI人格理论**（Jung/Myers-Briggs）。
  - **AI增强测评**：传统量表+开放式问题AI解读。
- **对LoveAI的借鉴点**：
  1. **"反思性问题"比封闭选择题好**：桌宠做人格/依恋测试时，多问"举一个最近的例子"而不是"你选A/B/C"。
  2. **关系tips模块**：测完人格后，自动生成"你这种人格在恋爱中容易踩的坑"。
  3. blind spots概念——桌宠可以基于聊天数据指出用户的"关系盲区"。

### 22. Love Advisor AI（iOS, id6770309686）
- **一句话定位**：AI关系沟通教练——贴一段聊天/描述混合信号/计划约会/解释关系困扰，AI转成清晰判断+可执行下一步。
- **算法拆解**：
  - 输入：粘贴聊天记录 / 文字描述情境。
  - 核心功能：
    - **Chat analysis**：分析attitude（态度）/ timing（时机）/ cold signals（冷信号）/ next message。
    - **Relationship diagnosis**：把情况拆成 stage（关系阶段）/ root issue（根本问题）/ **three actions（三个具体行动）**。
    - **Practical knowledge base**：知识库支撑。
  - 定价：free trial / $7/周起。
- **机制拆解**：
  - 核心循环：输入情境 → AI输出诊断（阶段/根因/3行动）→ 用户执行 → 反馈结果。
  - 关键设计：**固定三段输出结构**——stage + root issue + 3 actions，不是开放聊天。
- **设计拆解**：
  - 诊断卡片式输出（结构化）。
  - 24/7 empathetic无判断空间。
- **理论拆解**：
  - **依恋理论**：cold signals识别 = 回避型行为识别。
  - **Gottman**：attitude分析对应四骑士。
  - **问题解决疗法（PST）**：3 actions = 聚焦可执行步骤。
- **对LoveAI的借鉴点**：
  1. **三段诊断模板**（stage/root/3 actions）直接抄——桌宠每次给建议都按这个结构，比散点建议专业。
  2. **cold signals检测**：用微信聊天数据自动识别"他最近回复变慢/变短/变客气"，主动提醒用户。
  3. **$7/周定价**是这个赛道参考价位。

### 23. Cyra Note（Cyranote）
- **一句话定位**：AI约会/社交文案助手（wingman），上传聊天截图或dating profile，分析sentiment/emotional cues/context，输出context-sensitive文案建议。
- **算法拆解**：
  - 输入：聊天截图 / dating profile / 少量情境备注。
  - 核心：
    - **对话情感分析（sentiment analysis）**：识别对方情绪/信号。
    - **Context-sensitive message suggestions**：基于上下文给回复建议。
    - **Dating profile优化**：profile文案建议。
    - **Conversation history记忆**：基于历史和用户目标给个性化建议。
- **机制拆解**：
  - 核心循环：上传截图 → AI分析情绪/语境 → 给文案建议 → 用户选一个发送。
  - 场景：flirt with crush / counsel friends / untangle confusing signals。
- **设计拆解**：
  - "smart thesaurus for feelings"——情绪版同义词词典。
  - 移动端优先。
- **理论拆解**：
  - **情感分析（sentiment analysis）**：NLP技术。
  - **社交直觉外包**：同TextPoise。
- **对LoveAI的借鉴点**：
  1. **Sentiment分析微信聊天**：LoveAI本地小模型可以做每个联系人的"情绪曲线"——他最近对你的语气是升温还是降温。
  2. **profile优化模块**：LoveAI可以分析用户自己的微信朋友圈/dating profile文案，给改进建议。
  3. 截图上传是兜底（LoveAI有db直接读更好，但截图作为降级方案）。

### 24. TheraMind（AI Therapist）
- **一句话定位**：CBT导向的24/7 AI治疗师，结构化共情对话，核心工具包括Socratic提问、认知扭曲识别、思维记录表、接地练习、情绪追踪、session摘要+作业。
- **算法拆解**：
  - 输入：用户自由倾诉 + 情绪签到 + 日记。
  - 核心：
    - **CBT-guided sessions**：用CBT原则（Socratic questioning / identifying cognitive distortions / testing unhelpful assumptions）做结构化对话。
    - **多模式选择**：venting（发泄）/ seeking clarity（求清晰）/ practical next steps（求下一步）/ brief check-in（快签到）。
    - **CBT thought records**：思维记录表（自动思维→认知扭曲→证据→替代反应）。
    - **Grounding exercises**：接地练习（5-4-3-2-1感官法）。
    - **Session summaries + optional homework**：每次session自动总结+留作业。
    - **情绪追踪+加密日记**。
- **机制拆解**：
  - 核心循环：选模式 → CBT结构化对话 → 出思维记录表/接地练习 → 给session摘要+作业 → 下次check-in跟进作业。
  - 关键设计：**作业跟进**——不是聊完就走，是下次先问"上周作业做了吗"。
- **设计拆解**：
  - 多模式选择菜单（vent/clarity/steps/check-in）。
  - 思维记录表卡片式。
- **理论拆解**：
  - **CBT全套**：Beck认知模型、Burns认知扭曲清单、Socratic提问。
  - **正念接地**：grounding techniques。
  - **行为激活 + homework**：作业制是CBT核心。
- **对LoveAI的借鉴点**：
  1. **多模式菜单**：桌宠右键菜单分4项——"我想发泄/我想理清/我要下一步/我就打个招呼"，降低用户开口门槛。
  2. **作业跟进**：桌宠第二天主动问"你昨晚说要去散步，去了吗？"——这是CBT homework的核心，也是留存钩子。
  3. **认知扭曲清单库**：LoveAI内置10种认知扭曲（全或无/灾难化/应该陈述等），用户倾诉时自动标记"你刚才用了灾难化思维"。

### 25. Maia AI Voice: For Couples
- **一句话定位**：**夫妻共同使用**的AI语音关系助手——私有聊天/语音空间，分析双方语气和对话，给个性化反馈和行动项，目的是"别再为同一件事吵架"。
- **算法拆解**：
  - 输入：夫妻双方的语音对话 / 文字聊天。
  - 核心：
    - **语气分析（tone analysis）**：识别双方语气中的攻击性/退缩/防御。
    - **对话分析**：找出重复争吵的pattern。
    - **个性化反馈+行动项**：基于关系专家训练，给couple定制建议。
    - **语音实时对话（live voice）**：两人当着Maia说话，Maia当场介入调停。
  - 输出：关系建议 / 约会想法 / 对话starter。
- **机制拆解**：
  - 触发：夫妻要吵架时 / 日常想升温时。
  - 核心循环：两人进Maia空间 → 开始对话 → Maia听语气/内容 → 当场指出"你现在在防御了" / "她在退了" → 给下一步行动。
  - 关键差异：**双向AI**——不是一个人对AI说，是两人之间有AI在场，类似"AI调解人"。
- **设计拆解**：
  - 夫妻共用一个app（不是单人）。
  - 语音优先。
- **理论拆解**：
  - **Gottman方法**：语气分析直接对应四骑士（contempt/criticism/defensiveness/stonewalling）。
  - **情绪导向伴侣治疗（EFT, Sue Johnson）**：识别依恋信号（追/逃）。
  - **冲突调停（mediation）**：AI作为中立第三方。
- **对LoveAI的借鉴点**：
  1. **双向调解模式**：LoveAI桌宠未来可扩展"情侣模式"——两个人在桌宠面前对话，桌宠实时识别"你现在stonewall了"。这是分手挽回场景的反面（关系维系），但机制可复用。
  2. **语气分析**：用本地小模型分析微信语音/文字的情绪强度，标记"这条消息攻击性强"。
  3. **别再为同一件事吵架**：识别重复争吵主题——LoveAI的"关系模式"模块可以输出"你们这个月第3次为XX吵了"。

---

## 信息不足清单（本次研究）

| # | 项目 | 不足点 |
|---|------|--------|
| 4 | NoContact App | 未直接查到独立App官网，依赖任务书标注（Gottman+CBT+依恋）+regainlove指南佐证，具体App机制为推断 |
| 9 | Heal Space | Google Play葡语页面，详细机制不足，主要基于任务书标注+C-8反刍打断描述推断 |
| 13 | axolotl-dating | 只有Skywork skill hub概念页，无独立App/算法/UI |
| 21 | Seika Kuai | 实际为SeikakuAI（MBTI诊断），不是纯关系建议App，关系模块为附属功能 |

## 跨项目总结（给LoveAI的Top 10可落地启发）

1. **断联计时器（P0）**：纯SQLite+日期算术，桌宠状态栏显示"断联第X天"，破功不清零历史。
2. **复合概率仪表盘**：基于微信聊天数据本地小模型打分，强留存钩子。
3. **草稿不发送**：用户想发消息时，先写给桌宠看，30分钟后再决定。
4. **反刍打断**：连续3天同主题/前任关键词≥3次→温柔切换到当下锚定。
5. **90天四阶段解锁**：stabilize→routines→identity→reappraisal，按天数解锁不同话术。
6. **多人格Live2D皮肤**：暖听/直球/哲学/系统化，同一消息不同人格 genuinely different 回复。
7. **跨会话长期记忆**：桌宠每次开口提"你前天说过XX"，这是与ChatGPT的核心差异。
8. **微信聊天本地分析**：sentiment曲线/cold signals检测/关系模式识别——LoveAI独有壁垒。
9. **/create-ex 蒸馏前任**：把和某人的聊天记录蒸馏成"关系记忆.md+人格.md"，空椅疗法数字化。
10. **危机免责+热线**：检测自伤关键词必须给热线，不硬接；tough-love但有边界。
