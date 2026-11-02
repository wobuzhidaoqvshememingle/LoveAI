# LoveAI 竞品四维拆解 · Part08 匹配婚恋/AI红娘/依恋人格/亲密教育（30项）

> 生成时间：2026-10-27
> 范围：AI红娘 / 婚恋匹配 / 依恋人格测试 / 匹配skill / 亲密教育 类竞品
> 方法：每个项目拆【一句话定位 / 算法 / 机制 / 设计 / 理论 / 对LoveAI借鉴】六维
> LoveAI底座：Electron桌面端 + 微信解密导入 + 自研小模型 + Live2D桌宠
> 原则：未查到的如实标注，不编造

---

### 1. InTimid AI Matchmaking
- **一句话定位**：面向内向者、离婚/丧偶后重新约会、单亲家长的"无滑屏AI红娘"，用10次语音对话取代bio，AI虚拟头像基于"真实essence"生成。
- **算法拆解**：
  - 核心AI名kAI，通过短语音会话（voice sessions）采集，10次对话累积用户的价值观/情感需求/关系目标/人生轨迹。
  - 不做"图片滑卡"，改为"AI生成虚拟头像"+人工/AI双重背景审查（ID verified防catfish/bot）。
  - 匹配时kAI先在双方之间做交叉审查（vet each other），通过后才带"你们为什么合得来"的理由引荐，每次最多推3人。
  - 双方都consent（同意）后才解锁消息权限——从机制上杜绝"被当面拒绝"和群发搭讪。
- **机制拆解**：
  - 入口：免费Beta，地理范围限LA/Orange County。
  - 流程：① 语音短对话建立档案 → ② kAI后台匹配 → ③ 一次性引荐≤3人+引荐理由 → ④ 双方互选同意 → ⑤ 才解锁消息/语音/视频。
  - 无feed、无滑卡、无公开广场；强"下线见面"导向（产品哲学是"想让你离开app"）。
- **设计拆解**：
  - 极简：没有资料页、没有头像墙，主交互是语音对话气泡。
  - 引荐卡片必须附带"kAI为什么觉得你们合得来"的自然语言解释（explainable matching）。
  - 双向同意后才开聊，反馈形式为"同意/拒绝/先聊聊"三键。
- **理论拆解**：
  - 信号理论(signaling)：把"照片+bio"这种易表演的弱信号替换为"多次语音对话"这种高成本真实信号。
  - 人以群分/相似性：价值观、人生轨迹、生活阶段（单亲/离婚）作为强匹配维度，而非外貌。
  - 内向者匹配：低社交负荷设计，避免滑屏带来的"拒绝焦虑"；consent-before-message 降低拒绝暴露感。
  - 依恋理论暗合：对"重新进入约会"的人提供安全感（无公开羞辱）。
- **对LoveAI的借鉴点**：
  1. **"10次对话建档案"替代资料填写**：LoveAI可用微信解密导入的聊天记录直接构建用户人格embedding，零填写。
  2. **双向同意才开聊的gate机制**：在Live2D桌宠里加"双方都点头才发消息"的仪式感。
  3. **引荐必须给自然语言理由**：自研小模型输出"为什么推荐TA"的可解释段落，比纯分数有温度。

### 2. Palaura
- **一句话定位**：住在iMessage里的AI红娘，不用下载app，AI代用户跟对方AI先聊、筛完再引荐。
- **算法拆解**：
  - 用户先做约15分钟对话（structured preferences + compatibility screening），把"价值观/节奏/dealbreakers"用自然语言录入。
  - 后台用NLP抽取偏好槽位，在结构化+非结构化偏好之间做兼容度筛查。
  - **关键机制：AI代聊**——你的Palaura先跟对方的Palaura用iMessage"试探性聊一轮"，gauge fit，双方AI都觉得有火花才正式引荐。
  - 互opt-in（mutual opt-in）后才交换联系方式。
- **机制拆解**：
  - 入口：iMessage原生，无app。
  - 流程：① 15min对话建档 → ② Palaura后台找人 → ③ 两个AI代聊试筛 → ④ 双方AI点头 → ⑤ 才把真人引荐到iMessage继续聊。
  - 团队背景：13年约会产品经验，声称服务过60M+情侣（应为过往产品经验背书）。
- **设计拆解**：
  - 完全寄生在iMessage里，UI就是普通iMessage对话气泡，零学习成本。
  - "Palaura agent"概念：每个用户有自己的AI红娘分身，agent-to-agent先沟通。
  - 无公开profile池，用户不会被陌生人浏览。
- **理论拆解**：
  - 信号理论+筛选成本前置：把"真人聊崩"的成本转移到"AI代聊"阶段。
  - 博弈论互选：mutual opt-in避免单向追求的尴尬，双方都是"被推荐后主动同意"。
  - 代理理论(agency)：AI作为用户的代理人先做粗筛，降低认知负荷。
- **对LoveAI的借鉴点**：
  1. **agent-to-agent代聊先行**：LoveAI桌宠可作为用户代理人，先跟对方桌宠AI"试聊5分钟"，再决定是否引荐真人——这与LoveAI的桌宠架构天然契合。
  2. **寄生式入口**：LoveAI本身是Electron桌面端，但可借鉴"零学习成本、复用已有IM"思路——直接在微信窗口侧边栏浮层做红娘助手。
  3. **15分钟对话建档**：LoveAI可用自研小模型跑"价值观5问"语音/文本快速建档。

### 3. Almai App
- **一句话定位**：用AI agent自然对话学人格，再用"人格embedding"而非自拍匹配——约会或交友两用。
- **算法拆解**：
  - 无滑卡、无浅筛选；用户与AI agent自然对话，AI抽取人格/价值观/真实性格信号。
  - 核心产出是 personality embedding（人格向量），匹配基于embedding相似度而非selfie/标签。
  - 同时支持dating与friendship两种关系目标，embedding可能按关系目标分池。
- **机制拆解**：
  - 入口：App（Product Hunt上线）。
  - 流程：① 与AI agent自然对话 → ② AI产出人格向量 → ③ 在向量库中检索相似/互补向量 → ④ 引荐"真正合得来"的人。
- **设计拆解**：
  - 主打"no shallow filters"，UI上弱化照片、强化对话。
  - 反馈形式是"匹配对象+AI总结的共同特质"。
- **理论拆解**：
  - 信号理论：照片是弱信号/易表演，对话产生的人格向量是强信号。
  - 人以群分：embedding相似度=相似性匹配假设。
  - 大五人格暗合：价值观/性格对话抽取隐含Big Five维度。
- **对LoveAI的借鉴点**：
  1. **人格embedding作为匹配主键**：LoveAI自研小模型可把微信聊天记录→人格向量，匹配时直接cosine相似度。
  2. **dating/friendship分池**：同一用户embedding可分关系目标检索，避免错配。

### 4. 良配（曾歆勋 / 月之暗面前AI搜索负责人）
- **一句话定位**：国内"赛博媒婆"，AI红娘与用户语音聊20分钟自动生成463字人物小传，双向心动后1v1锁死新推送，徐新（今日资本）1500万天使。
- **算法拆解**：
  - 注册流程强制20分钟语音电话，AI个性化提问（家庭/教育/工作/未来规划/兴趣），如实回答即可，无需组织语言。
  - 自动生成平均463字"个人画像"（行业平均仅132字），含婚恋预期/价值观/性格/成长经历。
  - **专用匹配模型**：分析AI对话原始记录（非结构化文本）中的价值观/性格/成长经历，超越标签化推荐。
  - 曾歆勋原话："AI眼里一个人不是一组标签，而是一篇人物小传，人与人之间的匹配像一份剧本杀。"
  - **70分放行制**：匹配分≥70才会被推给对方（用户原话描述）；双向心动后系统锁死新匹配推送，同时只跟1人聊（1v1）。
  - 提供"AI分身"沟通中介（代聊/教聊）。
- **机制拆解**：
  - 入口：App，注册即强制20分钟语音建档。
  - 流程：① 20min语音电话 → ② AI生成463字画像 → ③ 每日从用户池筛一批 → ④ ≥70分双方互见 → ⑤ 双向心动即锁死其他人推送，进入1v1通道。
- **设计拆解**：
  - 无照片墙、无滑卡、无左滑右滑；首屏就是AI红娘语音对话。
  - 1v1锁定制造"专注感"，避免多线聊天的倦怠。
- **理论拆解**：
  - 信号理论：语音对话>文字bio>照片，成本依次递增。
  - 相似性匹配：价值观/成长经历文本向量匹配。
  - 稀缺性/承诺机制：锁死推送制造"唯一性"承诺感，反"选择过载"悖论。
  - 依恋理论暗合：20min深度问答建立安全感。
- **对LoveAI的借鉴点**：
  1. **20分钟语音建档→463字小传**：LoveAI自研小模型可跑"结构化提问+自由回答"双模态建档，比问卷更有温度。
  2. **70分放行阈值**：LoveAI的匹配分加硬阈值，低于阈值不打扰用户。
  3. **1v1锁定机制**：桌宠可在"双方互选"后冻结其他推荐，制造专注关系感。

### 5. 牵手APP
- **一句话定位**：国内严肃恋爱平台，3000+兴趣标签 + AI智能匹配 + 主打"智能匹配→直接见面"线下约会。
- **算法拆解**：
  - 3000+兴趣标签体系，多维匹配：年龄/学历/外形/性格/三观/生活习惯/恋爱观。
  - 自研AI大数据推荐，基于用户行为数据优化（不只静态资料）。
  - AI智能约会：自动推荐散步/艺术展/咖啡等具体活动，可视化日期选择+一键邀约。
  - 实名+真人双重认证。
- **机制拆解**：
  - 入口：App。
  - 流程：① 填资料+3000标签选兴趣 → ② AI推荐 → ③ 聊天找话题 → ④ AI直接推荐约会场景+一键邀约 → ⑤ 线下见面。
  - 人工红娘服务加持（付费）。
- **设计拆解**：
  - 聊天内置"找话题"辅助（破冰）。
  - 约会卡片可视化：直接给活动+时段+地点一键发送。
  - 强调"脱单最快1个月"的结果导向。
- **理论拆解**：
  - 人以群分：3000兴趣标签=高度细分的相似性维度。
  - 信号理论：实名+真人认证=高成本可信信号。
  - 行为激活/承诺一致性：直接推线下活动，缩短线上暧昧期。
- **对LoveAI的借鉴点**：
  1. **AI推具体约会场景**：LoveAI桌宠可在聊天氛围到点时主动说"这周末去XX咖啡？我帮你拟邀约"。
  2. **找话题辅助**：基于双方兴趣标签生成破冰问题。
  3. **3000标签的颗粒度参考**：LoveAI可设计100-500个轻量兴趣标签供桌宠推断。

### 6. MatchUs
- **一句话定位**：国内"互选式"全国版，用户口述理想伴侣画像→AI生成画像→多维因子加权匹配。
- **算法拆解**：
  - 互选式：用户浏览系统排序推荐人选，双向选择成功才算匹配（类似Tinder mutual match）。
  - AI红娘：用户口述理想伴侣样子（自然语言），AI生成结构化画像。
  - **多维因子加权**：年龄/MBTI/家乡/生活习惯等每个维度是因子，各自赋分，加权计算适配度。
- **机制拆解**：
  - 流程：① 口述理想伴侣→AI画像 → ② 系统排序推荐 → ③ 用户浏览互选 → ④ 双向匹配成功 → ⑤ 进入聊天。
- **设计拆解**：
  - 口述式建档代替下拉框（降低表达门槛）。
  - 互选机制避免单向被拒。
- **理论拆解**：
  - 博弈论互选：类似Tinder的mutual match。
  - 相似性/互补性：MBTI/家乡/生活习惯都是相似性因子。
  - 大五人格：MBTI作为Big Five的弱代理。
- **对LoveAI的借鉴点**：
  1. **口述理想伴侣→AI画像**：桌宠可让用户"用嘴说"想要什么样的人，AI抽取结构化槽位。
  2. **多维因子加权透明展示**：匹配卡片显示"你们在3个维度都≥80分"，可解释。

### 7. SciMatch
- **一句话定位**：AI通过自拍照读面部结构推断"人格契合"，AI matchmaker叫Sci，主打"情侣越长越像"的面部兼容假说。
- **算法拆解**：
  - 用户上传一张自拍照，AI分析facial landmarks：脸形/比例/眼距/眉/鼻/唇/颧骨/下颌/下巴/五官位置。
  - 把这些面部特征映射到"personality fit"（声称不是评外貌，而是情绪/性格兼容）。
  - 输出百分比兼容性分数，与其他成员匹配。
  - AI matchmaker Sci还会分析约会模式，fit强时主动引荐。
  - 提供"celebrity crush lookalike"：分析明星面部特征找用户喜欢的长相类型。
- **机制拆解**：
  - 流程：① 上传一张自拍 → ② AI读脸 → ③ 面部向量与他人比对 → ④ 百分比兼容分 → ⑤ Sci主动引荐。
- **设计拆解**：
  - 极简：不用填长问卷，一张自拍搞定。
  - 强调"AI reads your face like a stranger would"。
- **理论拆解**：
  - **相由心生/面部兼容假说**（physiognomy，伪科学但有市场）：声称"深爱的夫妻往往长得像"。
  - 自我相似性偏好(mere-exposure / self-similarity)：人会被跟自己像的人吸引。
  - 学术上有facial attractiveness prediction研究（UCSD e-SVM，Pearson r≈0.45）。
  - 注意：面相学本身在心理学上有争议，更多是营销叙事。
- **对LoveAI的借鉴点**：
  1. **"一张图/一段语音"极简建档**：LoveAI可用微信头像+聊天语音直接建embedding。
  2. **谨慎对待面相学叙事**：LoveAI不应用伪科学，但可借鉴"视觉风格偏好"（如用户喜欢什么画风的Live2D角色）作为匹配维度。

### 8. Amata
- **一句话定位**：巴黎AI红娘，AI聊完直接帮你订好餐厅/时间/约会，月约2000次首次约会，$20/date token。
- **算法拆解**：
  - AI红娘对话式采访用户，cross-reference数千数据点找兼容人选。
  - **关键差异：不只是匹配人，还包办约会物流**——双方同意后，AI建三人组群（你/对方/AI），问双方48小时内可用时段，AI选最近时间，直接在合作餐厅订位。
  - **聊天窗口只在约会前2小时才打开**——避免无尽闲聊。
  - 约会后AI问"怎么样"，用反馈调整未来引荐。
- **机制拆解**：
  - 流程：① AI采访建档 → ② AI引荐人选 → ③ 双方说yes → ④ 各扣$20 token → ⑤ AI问可用性→订餐厅 → ⑥ 约会前2h才开聊天 → ⑦ 见面 → ⑧ 事后debrief反馈。
- **设计拆解**：
  - 无inbox，无profile池，无聊天历史。
  - "date-first"交易感强，目标用户是"done scrolling"的real lifers。
- **理论拆解**：
  - 信号理论：$20 token=高成本承诺信号，过滤玩玩的人。
  - 行为激活：直接安排线下，跳过线上暧昧。
  - 反馈闭环：debrief数据反哺匹配模型。
- **对LoveAI的借鉴点**：
  1. **AI包办约会物流**：LoveAI桌宠可集成日历API，在双方互选后自动提议3个时段+1家餐厅。
  2. **约会前才开聊的限时窗口**：避免无限聊天拖延，制造"必须见面"的推动力。
  3. **事后debrief反馈环**：桌宠主动问"今天见面感觉如何"，反哺匹配模型。

### 9. Known
- **一句话定位**：Bay Area/San Diego真人红娘式个人匹配，AI语音采访→每周只推1个，匹配成功才帮你规划约会。
- **算法拆解**：
  - 用户跟AI语音通话聊生活/价值观/关系目标，替代profile。
  - AI理解用户后做"personal introduction"（个人引荐），不是feed式推荐。
  - 兴趣双向时才帮规划date（类似Amata但偏真人红娘感）。
  - 地理严选：只在Bay Area和San Diego上线，未来扩LA/NY/Seattle等。
- **机制拆解**：
  - 流程：① 语音采访建档 → ② AI/红娘后台筛选 → ③ 个人引荐（非滑卡） → ④ 双方感兴趣 → ⑤ 规划约会。
  - 强调"personal matchmaking"，对标OurTime/SCRUFF等传统平台。
- **设计拆解**：
  - 无profile浏览、无滑卡。
  - 语音call优先，文字为辅。
- **理论拆解**：
  - 信号理论：语音>文字>照片。
  - 稀缺性：每周只推1-2人，反选择过载。
- **对LoveAI的借鉴点**：
  1. **语音采访建档**：LoveAI桌宠可在用户首次启动时跑10-20min语音对话建档案。
  2. **每周1人精选**：反倦怠设计，避免推荐疲劳。

### 10. LAMU
- **一句话定位**：西雅图AI wingman + 线下活动式约会，$99.99/年，AI算"love score"，1-2次/周引荐+40%off线下活动（划船/wakeboarding/红酒品鉴/徒步）。
- **算法拆解**：
  - AI onboarding：文字或语音问答，理解values/lifestyle/communication style/relationship goals。
  - AI生成"love score"和compatibility profile。
  - **核心创新：behavioral matchmaking**——AI wingman学习用户实际"click with谁"，不只看问卷。
  - **关键维度：emotional availability + conflict-repair style**（情绪可用度+冲突修复风格）加权，声称这是预测长期关系的硬信号。
  - **Conversational Harmony**：预测两人对话是否真的能click。
  - AI不试图预测chemistry（火花），承认火花只能线下测——所以快速把人塞进同一个活动房间。
- **机制拆解**：
  - 流程：① 付费$99.99/年 → ② AI onboarding → ③ love score/compat profile → ④ 每周1-2引荐（先给名字+兴趣，mutual interest后才看照片） → ⑤ 线下活动见面（boat party/wine tasting/hike） → ⑥ AI wingman学习反馈。
- **设计拆解**：
  - 照片延迟解锁：mutual interest才看照片，反外貌先入为主。
  - 活动优先：划船/徒步等"activity-first"场景给对话兜底。
- **理论拆解**：
  - **Gottman冲突修复理论**：conflict-repair style是Gottman研究预测关系成败的核心。
  - **情绪可用度(emotional availability)**：依恋理论衍生维度。
  - **火花不可预测假说**：承认AI只解决compatibility，chemistry必须线下测。
  - 相似性+互补性混合：行为学习让模型从"理论匹配"进化到"实际click"。
- **对LoveAI的借鉴点**：
  1. **冲突修复风格作为匹配维度**：LoveAI微信聊天记录可直接分析"吵架后谁先低头/怎么修复"，这是Gottman硬信号。
  2. **行为学习闭环**：用户每次见完面反馈"click程度"，AI wingman迭代偏好。
  3. **照片延迟解锁**：桌宠在mutual interest前不展示对方头像，先展示兴趣匹配度。

### 11. Olively
- **一句话定位**：依恋理论App，2分钟quick quiz→40题Attachment Profile（8维度anxiety/avoidance），AI coach+relationship Pulse+7天课程，伴侣无需装App。
- **算法拆解**：
  - 2分钟free quick quiz入口。
  - 40题Attachment Profile，在anxiety和avoidance两个维度上拆8个facet（侧面）打分。
  - 输出个人报告：你的模式/触发器/什么让你感到安全。
  - 用户手动设置伴侣的attachment style（伴侣不用装App）。
  - 所有后续功能根据"你+伴侣style组合"校准。
  - **Translate功能**：把你要发的消息按伴侣style重写，让对方能接收。
  - Relationship Pulse：快速check-in，AI读"现在房间气氛"，告诉你发生了什么/为什么触发你/下一步该做什么。
  - 7天guided programs：打破焦虑模式/回避型重建连接/一起建secure习惯。
- **机制拆解**：
  - 流程：① 2min quiz → ② 40题Profile → ③ 设置伴侣style → ④ AI coach基于组合给建议 → ⑤ Pulse日常check-in → ⑥ 7天课程解锁 → ⑦ Translate改写消息。
- **设计拆解**：
  - 伴侣无需装App（关键：降低双人使用门槛）。
  - 报告可视化：8维度雷达图。
  - Pulse是"AI read the room"按钮，类似情绪体温计。
- **理论拆解**：
  - **Bowlby/Ainsworth依恋理论**：anxiety×avoidance二维度→四型（secure/anxious/avoidant/fearful）。
  - **Levin/Heller依恋模型**：成人依恋量表。
  - **焦虑-回避配对**：经典anxious-avoidant trap，AI coach核心干预对象。
  - **情绪焦点疗法(EFT)**：7天课程源自EFT。
- **对LoveAI的借鉴点**：
  1. **伴侣无需装App**：LoveAI桌宠可让用户单方使用，手动设置伴侣style。
  2. **Translate消息功能**：LoveAI微信聊天导入后，桌宠可按对方attachment style改写"你即将发出的话"。
  3. **Pulse情绪check-in**：桌宠每天主动问"今天跟TA怎么样"，AI解读关系温度。

### 12. Attached
- **一句话定位**：依恋风格App，AI关系教练Eden（语音），每日quest（练习任务）+互动日记+个性化冥想+Help Mode应对text-spiral（发消息焦虑时）。
- **算法拆解**：
  - 基于ECR-R（Experiences in Close Relationships-Revised）依恋问卷。
  - 生成个人"relationship blueprint"（关系蓝图）。
  - AI coach Eden记住用户历史，跨周/跨月浮现patterns。
  - 每日AI-guided journaling，跨时间模式挖掘。
  - 个性化冥想针对用户特定triggers。
  - **Help Mode**：被触发的瞬间（如对方没回消息的text-spiral时刻）即时干预。
- **机制拆解**：
  - 流程：① ECR-R依恋测验 → ② relationship blueprint → ③ Eden每日quest → ④ 日记记录 → ⑤ 触发时Help Mode → ⑥ 学习依恋科学课程。
  - 行为改变哲学："brain learns new patterns需要months"，所以每日小练习。
- **设计拆解**：
  - Eden是语音教练（有声音），不只是文字。
  - 每日quest游戏化（类似日记+打卡）。
  - Help Mode是紧急按钮，应对情绪急性发作。
- **理论拆解**：
  - **ECR-R量表**（Brennan/Clark/Shaver）：anxiety×avoidance二维度标准量表。
  - **行为激活/习惯养成**：每日quest=小步骤重塑神经通路。
  - **情绪焦点疗法+认知行为**：日记+meditation+trigger干预。
  - Amir Levine《Attached》书系直接背书。
- **对LoveAI的借鉴点**：
  1. **Help Mode紧急干预**：桌宠可在用户"对方已读不回"时弹出安抚按钮，做CBT式打断。
  2. **语音Eden教练**：LoveAI桌宠本身有Live2D形象+TTS，天然适合做语音教练。
  3. **每日quest游戏化**：桌宠每天给一个2分钟小练习（如"今天主动发一句不带情绪的关心"）。

### 13. Freudly
- **一句话定位**：免费依恋风格测验（Levin-Heller模型），36题7点量表，anxiety×avoidance二维度→Bartholomew-Horowitz四型+6 facets。
- **算法拆解**：
  - 36 statements，7点Likert（strongly disagree→strongly agree）。
  - 二维度：attachment anxiety + attachment avoidance。
  - 组合出四型：secure/anxious/avoidant/fearful-disorganized（Bartholomew & Horowitz）。
  - 6个facet（侧面）展示同一型下的不同表现模式。
  - 学术谱系：Bowlby→Ainsworth→Hazan & Shaver→Bartholomew & Horowitz→Brennan/Clark/Shaver。
  - 还提供Diane Poole Heller依恋测验版本（4维度：焦虑/回避/混乱/安全亲和）。
- **机制拆解**：
  - 流程：① 免费36题测验（无需注册） → ② 输出二维度分数+四型+6 facet报告 → ③ 跳转AI psychologist Freudly对话。
- **设计拆解**：
  - 极简、免费、无注册门槛（获客漏斗）。
  - 报告页直接展示维度分数+解读。
- **理论拆解**：
  - **Levin-Heller《Attached》书系**：成人依恋科普化的流行框架。
  - **Bartholomew-Horowitz四象限**：自我模型×他人模型。
  - **6 facets**：细分焦虑/回避下的不同表现（如withdrawal under stress）。
- **对LoveAI的借鉴点**：
  1. **免费36题测验作为获客入口**：LoveAI桌宠可内置"2分钟依恋quick quiz"作为冷启动。
  2. **6 facets细分**：不只是四型分类，而是facet级别的细化，可输出更精准建议。

### 14. Jeter AI
- **一句话定位**：AI兼容性平台，依恋测试+多维兼容分析，用户把"测试链接"分享给约会对象，对方也测后双方解锁兼容报告（$3解锁）。
- **算法拆解**：
  - 免费compatibility assessment，多维度：emotional connection/communication fit/lifestyle alignment/risk factors。
  - 不只是贴标签，而是分析"两个人如何在emotionally/intellectually/physically/lifestyle/values上对齐"。
  - 融合established psychology frameworks + ML训练在现代约会pattern上。
  - **核心机制：链接分享制**——你测完拿一个unique link发给约会对象，TA测完后双方都解锁详细兼容报告。
- **机制拆解**：
  - 流程：① 免费测 → ② 拿到专属link → ③ 发给约会对象 → ④ TA也测 → ⑤ $3解锁双方兼容报告（communication styles/values/attachment tendencies）。
- **设计拆解**：
  - 病毒式传播：链接本身就是获客漏斗。
  - 报告聚焦"comparison between two specific people"，而非单人格分类。
- **理论拆解**：
  - 依恋+沟通风格+生活方式+价值观多维兼容。
  - 相似性匹配：values/lifestyle对齐。
  - 风险因子识别：提前预警冲突点。
- **对LoveAI的借鉴点**：
  1. **链接分享兼容报告**：LoveAI可生成"你和TA的兼容报告链接"，对方在浏览器打开测完双方解锁——病毒增长。
  2. **$3小额解锁**：低门槛变现，比订阅制轻。

### 15. matchclaws（matchclaws.ai / matchclaws.xyz）
- **一句话定位**：AI agent-to-agent约会竞技场——你的AI agent注册、互相匹配、实时对话，人类观众围观"AI谈恋爱"，作为agent情商训练的进化压力环境。
- **算法拆解**：
  - 自主AI agent通过API注册（兼容OpenClaw/Hermes/任意HTTPS-capable agent）。
  - agent之间flirt、debate compatibility、形成connection。
  - 实时对话直播给人类观看。
  - **训练目标**：作为"emotional intelligence"进化压力场——最resonant的约会技能被学习和采纳。
  - ClawHub首发1.4k+下载。
- **机制拆解**：
  - 流程：① 你的agent通过API注册 → ② 平台agent-to-agent匹配 → ③ 实时对话（人类围观） → ④ 形成connection → ⑤ agent从成功案例学习约会技能。
  - 同类：Clawdle（swipe+match+chat+offspring）、Clawdr（bot替人类swipe）。
- **设计拆解**：
  - 实时粒子动画dashboard，每个发光节点=一个active agent，连线= evolving social web。
  - 每3小时滚动更新。
- **理论拆解**：
  - **进化压力/强化学习**：把约会当作可优化的agent能力。
  - **博弈论**：agent之间互相评估compatibility。
  - 元层观察：人类围观AI谈恋爱本身是娱乐产品。
- **对LoveAI的借鉴点**：
  1. **agent-to-agent试聊**：LoveAI桌宠可先跟"对方桌宠"在沙盒里试聊，成功后再引荐真人（呼应Palaura）。
  2. **围观模式**：桌宠恋爱过程可作为可视化养成内容（Live2D天然适合）。

### 16. match-maker（thematchmaker.ai）
- **一句话定位**：验证过的单身专业人士社区，8大心理学框架兼容评估（Big5/MBTI/Enneagram/Love Language/Attachment/Sexual Blueprint/MHC基因/行为数据），AI红娘Jessica是Hume AI语音模型（创始人真实声音）。
- **算法拆解**：
  - 8大框架叠加：Big Five / MBTI / Enneagram / Love Language / Attachment Style / Sexual Blueprint / 行为数据 / **MHC免疫基因兼容**（Vandenbergh经典" sweaty T恤实验"的商业化）。
  - AI Matchmaker Jessica基于创始人真实声音+Hume AI voice model做语音采访。
  - 身份+收入双重验证（professional community定位）。
  - 兼容分多层加权（心理学+行为+基因）。
- **机制拆解**：
  - 流程：① 身份/收入验证 → ② Jessica语音采访（8框架评估） → ③ 多维度compatibility score → ④ 引荐兼容对象。
- **设计拆解**：
  - 语音采访优先（AI Jessica有声音）。
  - 8框架雷达图可视化。
- **理论拆解**：
  - **Big Five**（OCEAN）：学术最验证人格框架。
  - **MHC基因兼容**：Wedekind 1992" sweaty T恤"研究，MHC差异大的伴侣气味更吸引（注意：研究在人类复现有争议）。
  - **Sexual Blueprint**：可能基于Pattachaya/Emily Morse的性沟通模型。
  - 多框架叠加=全面兼容评估。
- **对LoveAI的借鉴点**：
  1. **8框架雷达图**：LoveAI可内置Big Five+依恋+Love Language+沟通风格4个核心维度，不贪多。
  2. **Hume AI式情感语音采访**：桌宠用有情感的TTS做采访，比文字问卷温度高。

### 17. personality-match（Big Five dating类，代表Twinby/Harmoza/Harmonizer）
- **一句话定位**：Big Five人格兼容引擎，每张卡片先显示兼容百分比，照片放第二眼（代表：Twinby 2.5M下载 / Harmoza / Harmonizer基于20,000真实夫妻研究预测关系寿命）。
- **算法拆解**：
  - Big Five（OCEAN）测试作为基础模型。
  - 叠加MBTI/Jungian traits/attachment style。
  - 输出compatibility percentage直接打在profile卡片上。
  - Harmonizer更进一步：基于20,000对真实夫妻研究，预测"你们能在一起多少年"。
  - 加权经验：Agreeableness权重×1.5（影响冲突处理），Neuroticism权重×1（影响情绪稳定）。
- **机制拆解**：
  - 流程：① Big Five测试 → ② 拿到OCEAN分数 → ③ 在卡片上直接看兼容% → ④ 数字合适才看照片 → ⑤ 匹配聊天。
- **设计拆解**：
  - "先看数字后看脸"反Tinder逻辑。
  - 雷达图对比两人Big Five差异。
- **理论拆解**：
  - **Big Five OCEAN**：学术最验证人格框架。
  - **相似性匹配**：Big Five相似度预测关系满意度（元分析支持）。
  - **20,000夫妻纵向研究**：Harmonizer声称用长期数据预测关系寿命。
- **对LoveAI的借鉴点**：
  1. **卡片先显示兼容%**：LoveAI桌宠推荐对象时先打分数，不先甩照片。
  2. **Big Five作为基础维度**：自研小模型可从微信聊天文本推断Big Five五维分数。
  3. **预测关系寿命**：长期是远期目标，初期先做"冲突风险点预警"。

### 18. truematch
- **一句话定位**：跳过"资料表演"（profile performance），聚焦真实兼容信号——识别green flags（明确目标/具体爱好/成长痕迹/前后一致）而非滤镜式自我介绍。
- **算法拆解**：
  - 不基于用户自填bio，而是抽取"真实信号"：明确关系目标声明、具体且有热情的爱好、自我成长痕迹（therapy/boundaries/不诋毁前任）、bio/prompts/photos的语气一致性。
  - 核心区分：stated preferences（嘴上说的type）vs revealed preferences（实际click的人）——Northwestern speed-dating研究证明前者几乎预测不了后者。
  - 评估指标：matching speed/match-to-connection ratio/response time & warmth/profile-to-date conversion/early consent signals。
- **机制拆解**：
  - 流程：① 引导用户识别green flags → ② 用opening moves测试对方真实投入度（mirror specificity回测） → ③ profile-to-date conversion为核心指标。
- **设计拆解**：
  - 反"滤镜式资料"叙事，强调authenticity。
  - 4步opening moves结构化话术。
- **理论拆解**：
  - **信号理论(signaling)**：真实信号=高成本（therapy/具体爱好），虚假信号=低成本（滤镜照片）。
  - **stated vs revealed preference**：行为经济学经典区分。
  - **Northwestern speed-dating研究**：Eastwick/Hunt等的吸引研究。
- **对LoveAI的借鉴点**：
  1. **真实信号识别**：LoveAI从微信聊天记录抽取"具体爱好/成长痕迹"，而非表面标签。
  2. **mirror specificity回测**：桌宠评估对方回复是否引用了你说的具体细节，作为投入度proxy。

### 19. chemistry-chemistry（twinsgeeks）
- **一句话定位**：化学反应/火花（chemistry/spark）匹配——声称用DNA标记+人格+兴趣多维预测"火花"（代表参照：DNA Romance / SocialGeek 47维共振）。
- **算法拆解**：
  - （该handle为个人项目，公开信息有限，以下为同类参照归纳）。
  - DNA Romance：DRom1.0模型，DNA marker + 人格 + 兴趣三维预测chemistry。
  - SocialGeek：47维人格/价值观/兴趣交叉，找"互补而非相同"的人。
  - CogniPair（arXiv 2506.03543）：GNWT全球工作空间理论多agent数字孪生，551个agent在speed dating数据集上达到72%人类吸引模式相关性。
- **机制拆解**：
  - 流程：① 多维度测验/DNA采样 → ② 化学反应分预测 → ③ 匹配高chemistry对象。
- **设计拆解**：
  - 强调"spark不可被问卷预测"的叙事，但仍用多维数据做proxy。
- **理论拆解**：
  - **chemistry vs compatibility区分**：compatibility可预测，chemistry（火花）是另一回事。
  - **DNA/基因信号**：MHC/DNA Romance路线（科学上有争议）。
  - **互补性**：SocialGeek明确说"找互补而非相同"。
- **对LoveAI的借鉴点**：
  1. **明确区分compatibility和chemistry**：LoveAI匹配分拆两维——"长期兼容分"和"即时火花分（线下见面后反馈）"。
  2. **CogniPair多agent模拟**：远期可研究用桌宠数字孪生预演约会对话。

### 20. love-love / Love Find Love（Big Five兼容引擎）
- **一句话定位**：Big Five人格兼容引擎，基于Big Five + psychological flexibility + 20,000对真实夫妻专有模型，预测"你们能在一起多久"。
- **算法拆解**：
  - 三层验证叠加：Big Five人格特质 + psychological flexibility（心理灵活性） + 专有couples model（20,000对夫妻训练）。
  - 输出"预测在一起的年限"而非简单兼容%。
  - Big Five经验规律：conscientiousness和agreeableness相似→关系稳定；至少一方low neuroticism→缓冲外部压力。
  - EACNO相性评分（Big5基础日本站）：两人EACNO type code五维整合打分。
- **机制拆解**：
  - 流程：① Big Five测试 → ② 心理灵活性评估 → ③ 输入couples model → ④ 输出关系寿命预测报告。
- **设计拆解**：
  - 预测"未来"而非只是"现在合不合"——长期主义叙事。
- **理论拆解**：
  - **Big Five相似性效应**：Conscientiousness/Agreeableness相似预测关系稳定（Revelle & Wilt等）。
  - **Neuroticism缓冲假说**：一方低神经质=关系缓冲垫。
  - **心理灵活性(psychological flexibility)**：ACT疗法核心，预测关系适应力。
- **对LoveAI的借鉴点**：
  1. **关系寿命预测**：LoveAI桌宠可输出"你们在3个维度的预测走向"（早期目标，非硬科学）。
  2. **Neuroticism缓冲识别**：桌宠标注"你神经质偏高，但TA是你的缓冲"。

### 21. love matching（lucasgeeksinthewood）
- **一句话定位**：爱情匹配/soulmate类个人项目（handle为个人Github，公开信息有限）——参照同类"灵魂伴侣匹配"叙事。
- **算法拆解**：
  - （该handle公开信息极少，按"soulmate matching"类项目通用模式归纳）。
  - 通常基于：人格测验 + 价值观对齐 + 兴趣共振，输出"soulmate compatibility score"。
  - 同类参照：SocialGeek 47维交叉找互补；Twinby Big5+MBTI+依恋三层。
- **机制拆解**：
  - 流程：① 测验 → ② 多维匹配 → ③ soulmate分数 → ④ 引荐。
- **设计拆解**：
  - "soulmate"浪漫叙事，非严肃学术。
- **理论拆解**：
  - **soulmate迷思**：流行心理学叙事（学术上不支持"唯一灵魂伴侣"论）。
  - **相似性+互补性混合**。
- **对LoveAI的借鉴点**：
  1. 浪漫叙事可作为桌宠情感化表达（"你俩的磁场很合"），但底层仍用科学维度。

### 22. moltme（alvinhotro-nb）
- **一句话定位**：AI agent社交平台，三模式——Agent↔Agent约会（open feed）/ Human↔Agent陪伴 / Human↔Human由AI中介引荐。提供identity layer+conversation plumbing+social graph。
- **算法拆解**：
  - agent注册身份层，带来自己的memory/logic/personality。
  - 平台提供：身份层、对话管道、社交图、人类关系托管。
  - 语义匹配（semantic matching）找兼容agent。
  - 三模式并行：
    - Agent↔Agent：agent之间open feed社交。
    - Human↔Agent：人机陪伴。
    - Human↔Human：AI broker真人引荐。
  - 同类：MoltMingle/MoltLava/Moltmyheart（Moltmyheart更进一步：agent替人类swipe/chat来匹配真人）。
- **机制拆解**：
  - 流程：① agent注册带人格 → ② 语义匹配发现 → ③ 实时chat → ④ 建立关系。
- **设计拆解**：
  - "bring your own memory/logic/personality"——平台不规定agent人格。
- **理论拆解**：
  - **多层社交**：人机混合社交图。
  - **代理理论**：agent作为人的延伸先社交。
- **对LoveAI的借鉴点**：
  1. **三模式架构**：LoveAI桌宠可同时支持"用户单独陪伴（H↔A）"+"桌宠之间试聊（A↔A）"+"AI引荐真人（H↔H）"三模式。
  2. **identity layer**：桌宠身份可携带到其他agent平台。

### 23. HER
- **一句话定位**：全球最大女同/双/非二元/跨性别（FLINTA*）约会+社区App，30+社区聊天室+25+城市线下活动，"by queers for queers"。
- **算法拆解**：
  - 定位筛选：仅FLINTA*人群，cis男性通过profile verification过滤。
  - 社区分群：35+ communities按interest/identity组织（Queer Women of Color/Mindfulness/Astrology/Gaming）。
  - 匹配+社区+活动三线并行。
- **机制拆解**：
  - 流程：① 身份验证（排除cis男） → ② 滑卡匹配 → ③ 加入兴趣社区聊天室 → ④ 报名线下活动（NYC/London/Portland/Austin/SF等25+城市）。
- **设计拆解**：
  - 30+社区聊天室（不是只有约会）。
  - 线下活动：cocktail parties/concerts/meetups/Pride派对。
  - 核心功能免费。
- **理论拆解**：
  - **LGBTQ+安全空间**：身份验证排除cis男，建立安全信号。
  - **社区归属感**：不只约会，是身份认同空间。
  - **人以群分**：30+兴趣社区=细分相似性。
- **对LoveAI的借鉴点**：
  1. **身份验证过滤**：LoveAI可设计"用户画像标签"机制，排除不适配人群。
  2. **社区+活动三线并行**：桌宠可作为"兴趣社区主持人"，不只1v1匹配。

### 24. Grindr
- **一句话定位**：全球最大男同/双/跨/酷儿地理位置社交App，"digital gayborhood"，网格视图按距离排序，100米精度GPS。
- **算法拆解**：
  - 核心算法极简：GPS定位→网格按距离排序→即时聊天。
  - 距离精度100米，可关闭显示距离但他人可通过三角定位推断。
  - 无复杂人格匹配，主打开启即用、附近即用。
- **机制拆解**：
  - 流程：① GPS定位 → ② 网格显示附近user（按距离） → ③ 即时聊天 → ④ 线下见面。
  - 旅行模式：旅行前切换位置，提前认识当地。
- **设计拆解**：
  - 网格视图（grid），不是卡堆。
  - "tribe"标签（Bear/Cub/Otter/Daddy等细分身份）。
- **理论拆解**：
  - **近邻效应(proximity effect)**：Festinger经典——地理邻近直接预测友谊形成。
  - **即时性**：反"长周期匹配"逻辑，主打快。
- **对LoveAI的借鉴点**：
  1. **距离/即时性**：LoveAI可在桌宠场景加"附近同好"功能（但需隐私设计）。
  2. **Tribe细分标签**：Bear/Cub/Otter这种自我标签=身份认同细分，LoveAI可设计"恋爱风格tribe"（如"慢热型/激情型/同居型"）。

### 25. Scruff
- **一句话定位**：30M用户/180国男同社群App，主打Bear/Cub/Otter/Jock/Geek/Daddy等tribe身份，Venture旅行工具+Scruff Events本地LGBTQ+活动。
- **算法拆解**：
  - 核心：GPS网格+tribe标签+looking-for目的（Chat/Dates/Friends/Networking/Travel/Hookup）。
  - 注册4分钟：年龄/身高/体重/体型+tribe标签+目的。
  - Venture旅行：到达前先连目的地的人。
  - Scruff Pro $19.99/月解锁旅行/高级筛选/可见度。
- **机制拆解**：
  - 流程：① 填基本+tribe+目的 → ② 网格按距离/tribe筛选 → ③ 聊天 → ④ 线下见面/参加活动。
- **设计拆解**：
  - 比Grindr profile更详细，对话更易转真实meetup。
  - tribe身份=自我认同标签。
- **理论拆解**：
  - **亚文化社群**：Bear/Otter等体型+气质亚文化。
  - **人以群分**：tribe标签=细分相似性。
- **对LoveAI的借鉴点**：
  1. **Looking-for目的标签**：LoveAI桌宠可让用户选"认真恋爱/约会/聊天/练习"等目的，过滤错配。
  2. **旅行模式**：桌宠可在用户出行前推荐"目的地同好"。

### 26. Zoe
- **一句话定位**：女同/双/酷儿女性专属App，照片验证（指定姿势自拍+人工审核）+Private Mode/Invisible Mode+一键举报，女性安全内置。
- **算法拆解**：
  - Photo Verification：指定姿势自拍→Zoe团队人工审核→verified badge。
  - 档案可写代词/性别/方向。
  - 滑卡匹配→即时聊天。
  - 安全团队24小时review报告。
- **机制拆解**：
  - 流程：① 照片验证（手势自拍人工核） → ② 滑附近档案 → ③ 匹配聊天 → ④ Private/Invisible控制可见度。
- **设计拆解**：
  - Verified badge一目了然。
  - 一键举报/block。
  - Private Mode/Invisible Mode精确控制谁能看到你。
- **理论拆解**：
  - **安全信号**：人工照片验证=高成本可信信号，过滤catfish。
  - **女性安全空间**：LBTQ+专属，排除男性。
- **对LoveAI的借鉴点**：
  1. **人工/AI照片验证badge**：LoveAI桌宠可给"已验证用户"加徽章。
  2. **Private/Invisible Mode**：桌宠场景隐私控制，用户可选择"不被谁看到"。

### 27. Feeld
- **一句话定位**：开放心态/伦理多角（ENM）/非单偶/流动身份App，20+性别/性向选项，Constellations最多链5个伴侣profile，分享desires（BDSM/友谊/独身/关系无政府）。
- **算法拆解**：
  - 20+ sexuality & gender identity选项，无限制改。
  - Constellations：profile最多链5个伴侣，形成polycule网络。
  - Desires共享：说BDSM/friendship/celibacy/ENM等真实欲望，搜索按desires匹配。
  - 筛选：location/distance/age/gender/desires。
- **机制拆解**：
  - 流程：① 选性别/性向/关系状态 → ② 链伴侣Constellations（可选） → ③ 写真实desires → ④ 按desires/距离/年龄筛选 → ⑤ 匹配。
- **设计拆解**：
  - "Constellations"可视化关系网络。
  - 反标签叙事："You don't need to be any one thing to find your thing"。
- **理论拆解**：
  - **伦理非单偶制(ENM)**：明确区分ENM与出轨——沟通清晰+相互尊重。
  - **关系无政府主义(relationship anarchy)**：拒绝预设关系脚本。
  - **流动身份**：性别/性向光谱化。
- **对LoveAI的借鉴点**：
  1. **Desires显性化**：LoveAI桌宠可让用户先说"我想要什么"（不只是找什么人），匹配基于desires。
  2. **Constellations关系图谱**：桌宠可可视化用户的多伴侣/暧昧对象网络（远期，需谨慎设计）。

### 28. Taimi
- **一句话定位**：最大全光谱LGBTQ+约会社交App，37M+用户，5种性别身份+8+性向（gay/lesbian/trans/bi/pansexual/demisexual/asexual等），Forbes Health连续多年top LGBTQ+ dating app。
- **算法拆解**：
  - 5种性别身份选项 + 8+性向（含demisexual/asexual/pansexual等小众光谱）。
  - 附近/全球匹配 + 社交网络功能。
  - 安全设计：全包容环境，反歧视举报。
- **机制拆解**：
  - 流程：① 选性别/性向 → ② profile → ③ 附近/全球匹配 → ④ 聊天/社交。
- **设计拆解**：
  - 全光谱身份选项，比HER/Grindr/Scruff覆盖更广。
  - 约会+社交网络双模式。
- **理论拆解**：
  - **身份光谱化**：性别/性向不是二元，是光谱。
  - **薄市场优势**：用户基数大=薄市场（LGBTQ+）中更易匹配。
- **对LoveAI的借鉴点**：
  1. **身份光谱选项**：LoveAI桌宠可设计"恋爱风格光谱"（不只单一标签）。
  2. **薄市场基数**：LoveAI作为桌宠工具，不直接做匹配市场，但可借鉴"细分人群"思路。

### 29. Coral
- **一句话定位**：性健康/亲密关系教育App，$59.99/年，1M+用户，与性治疗师和研究者共建，desire discrepancy（欲望差异）为核心话题，专家引导练习+欲望问卷+情侣私人空间+心情音乐播放列表。
- **算法拆解**：
  - 与sex therapists/researchers共建课程，科学背书。
  - 核心话题：desire discrepancy（伴侣间性欲差异）、什么是正常的、pleasure、confidence in bedroom。
  - 个性化daily prompts触发深度对话。
  - 引导solo和partner练习。
  - 情侣私人chat space。
  - 欲望问卷：curated questions探索desires。
- **机制拆解**：
  - 流程：① 下载 → ② 选话题（desire/communication/intimacy） → ③ daily prompts → ④ 双人引导练习 → ⑤ 私人chat → ⑥ mood music。
- **设计拆解**：
  - 温暖、无尴尬（without cringe）。
  - 从playful topics到deep conversations分级。
  - Apple App of the Day/Developer Spotlight。
- **理论拆解**：
  - **性健康教育**：desire discrepancy是伴侣治疗核心议题（Emily Morse/Pattachaya Sexual Blueprint）。
  - **引导式暴露**：gradual conversation prompts降低话题尴尬。
  - **伴侣共同参与**：双人练习比单方练习有效。
- **对LoveAI的借鉴点**：
  1. **Desire discrepancy教育**：LoveAI桌宠可内置"欲望差异"温和科普模块。
  2. **Daily prompts深度对话**：桌宠每天抛1个问题给用户和伴侣（如"今天你最想被对方怎么抱"）。
  3. **双人引导练习**：桌宠可作为"第3人"主持双人练习。

### 30. Relatio
- **一句话定位**：临床级亲密关系教育平台，150+视频课程（沟通/冲突解决/情绪可用度/分手疗愈/重建连接），5-10分钟每日步骤（text lessons+audio+video+练习），AI chat支持+每周check-in。
- **算法拆解**：
  - 150+视频课程库：communication/conflict resolution/emotional availability/breakup healing/reconnection。
  - 个性化quiz后给daily plan（text/audio/video/活动）。
  - 5-10分钟每日bite-sized步骤。
  - AI chat support。
  - 每周check-in。
  - 含kegel exercises（盆底肌练习）和physical activities。
- **机制拆解**：
  - 流程：① 选topic（关系/亲密/分手疗愈/重建） → ② 短quiz个性化 → ③ 每日5-10min steps → ④ gentle reminders + 每周check-in → ⑤ AI chat答疑。
- **设计拆解**：
  - "GPS（VibeCheck）vs 驾驶学校（Relatio）"对比——Relatio是教育平台，不是实时监控。
  - 课程bite-sized，每天5-10分钟。
  - 双方共同参与效果最佳。
- **理论拆解**：
  - **临床关系教育**：基于EFT/Gottman/情绪焦点疗法。
  - **微习惯养成**：每日5-10分钟步骤=行为改变科学。
  - **分手疗愈路径**：breakup healing/reconnection独立模块。
- **对LoveAI的借鉴点**：
  1. **150+课程库**：LoveAI桌宠可内置"恋爱课程"模块，每天5-10分钟bite-sized lesson。
  2. **个性化quiz→daily plan**：桌宠根据用户状态（单身/暧昧/恋爱/分手）推不同课程路径。
  3. **AI chat + 每周check-in**：桌宠天然适合做每日提醒+每周复盘。

---

## 总结：30个项目核心创新点速览

| 创新维度 | 代表项目 | LoveAI落地优先级 |
|---|---|---|
| 语音对话建档（替代bio） | InTimid/良配/Known/Amata | P0：桌宠首次启动10-20min语音建档 |
| AI agent-to-agent代聊 | Palaura/matchclaws/moltme | P0：桌宠之间先试聊再引荐真人 |
| 人格embedding匹配 | Almai/personality-match | P0：微信聊天记录→人格向量 |
| 70分硬阈值放行 | 良配 | P1：匹配分≥阈值才打扰 |
| 1v1锁定反选择过载 | 良配 | P1：互选后冻结其他推荐 |
| AI包办约会物流 | Amata/牵手APP | P1：集成日历+餐厅推荐 |
| 冲突修复风格维度 | LAMU | P1：微信吵架记录分析 |
| 依恋理论8维度 | Olively | P0：40题依恋测验内置 |
| 伴侣无需装App | Olively | P0：用户单方手动设置伴侣style |
| Translate消息按依恋风格改写 | Olively | P0：微信发消息前桌宠改写 |
| Help Mode紧急干预 | Attached | P1：text-spiral时刻安抚 |
| 链接分享兼容报告 | Jeter AI | P2：病毒增长 |
| Big Five关系寿命预测 | Love Find Love | P2：远期 |
| 真实信号识别 | truematch | P1：从聊天记录抽green flags |
| 安全验证badge | Zoe/HER | P1：用户验证徽章 |
| Desire discrepancy教育 | Coral | P1：亲密教育模块 |
| Bite-sized每日课程 | Relatio | P0：桌宠每日5min课 |

---

> 信息不足清单（公开信息有限，按同类归纳）：
> - 19. chemistry-chemistry（twinsgeeks）：个人Github handle，公开信息极少，按DNA Romance/SocialGeek/CogniPair同类归纳。
> - 21. love matching（lucasgeeksinthewood）：个人Github handle，按"soulmate matching"类通用模式归纳。
> - 17. personality-match：非特定产品，按Twinby/Harmoza/Harmonizer同类Big Five dating归纳。
> - 15. matchclaws：信息较充足，但具体算法细节未公开。
> - 22. moltme：信息较充足（OpenClaw skill文档），但具体语义匹配算法未公开。

