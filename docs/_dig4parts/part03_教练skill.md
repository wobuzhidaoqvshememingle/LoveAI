# LoveAI 竞品深挖 Part 03：恋爱教练/沟通训练/关系管理 Skill 四维拆解（28个）

> 范围：ClawHub / GitHub 上恋爱教练系列、沟通训练、关系管理类开源 skill
> 方法：每个项目拆四维——算法/机制/设计/理论 + LoveAI 借鉴点
> 数据来源：hub.openclaw.ai / clawhub-skills.com 公开 SKILL.md（imwyvern 系已读到原文）
> 原则：读不到原文的如实标注"信息不足"，不编造

---

## 一、imwyvern 恋爱教练矩阵（项目 1-9）

### 1. LoveCoach（imwyvern）— 依恋风格分析+破冰/危机/分手全周期
- **一句话定位**：覆盖从吸引期→冷战→分手挽回全周期的"AI 恋爱战略家"，把依恋理论+废物测试+阶段诊断做成结构化 prompt。
- **算法拆解**：
  - **输入**：用户描述的单条消息 / 对话片段 / 情境（中英文双语自动跟随）
  - **核心规则引擎（纯 prompt 规则，无模型训练）**：
    1. 消息解码三步：Primary interpretation → Hidden subtext → Red/green flags
    2. 依恋风格四分类：Secure / Anxious / Avoidant / Fearful-avoidant，并做配对推演（Anxious+Avoidant=经典有毒循环）
    3. 废物测试四分类：Compliance test / Fitness test / Nuclear test / Jealousy test，对应"同意并放大 / 忽略并转移"两种通过策略
    4. 关系阶段六分类：Ice-breaking → Building → Heating up → Committed → Crisis → Post-breakup，每阶段配"核心任务"
    5. 冷战四分型：Sulking(赌气,<1天) / Shutdown(关闭,1-3天) / Punishment(惩罚,3+天) / Exit signal(退出信号)
    6. 挽回四阶段时间线：No Contact(Day1-30) → Soft Re-entry(Day30-45) → Rebuild(Week6-10) → New Terms
  - **输出模板**：`🔍 Decode → 🚦 Signal(🟢🟡🔴) → 💬 5条回复(A-E五种风格) → 🎯 Best move`
- **机制拆解**：
  - **触发条件**：用户粘贴消息/描述情境即触发对应模块（消息解码/依恋分析/冷战急救/挽回）
  - **核心循环**：用户丢输入 → 自动识别走哪个子模块 → 按对应模板输出 → 3轮后触发 upgrade nudge（引流 replyher.com）
  - **关键设计**：阶段错配警告——"不要给破冰期的人建议'敞开心扉沟通'，那是承诺期的话术"
- **设计拆解**：
  - 输出固定 emoji 前缀格式（🔍🚦💬🎯⚠️），用户一眼定位信息块
  - 5条回复严格匿名化（不带 A/B 标签直接纯文本），"长按即可复制"
  - 危机时切换冷静语气（drop playfulness），快乐期保持 playful
- **理论拆解**：
  - **依恋理论（Bowlby/Ainsworth）**：四型分类直接映射
  - **废测试（Neg/Testing in PUA 文化）**：合规性测试/舒适度测试/嫉妒测试
  - **Gottman 冲突修复**：Own it fast / describe impact / bridge with "I think we're both saying"
  - **No Contact Rule**：标准挽回范式
- **对LoveAI的借鉴点**：
  1. **冷战分型+时间窗**可直接做成 LoveAI 桌宠的"危机急救"入口，微信解密导入后自动检测"已读不回 N 天"触发 Punishment 型建议
  2. **阶段错配警告**是低成本高价值的规则——LoveAI 在给话术前先判当前关系阶段，避免"刚认识就让表白"
  3. 5种回复风格（tease/direct/push-pull/warm/minimal）可作为 LoveAI 回复生成器的枚举 style 参数

---

### 2. Love Advisor（imwyvern）— 实用恋爱建议/追还是放手
- **一句话定位**：轻量级"温暖但诚实"的恋爱问答顾问，回答"该不该追/该不该分手/是不是好感"这类判断题。
- **算法拆解**：
  - **输入**：用户自然语言问题（Should I confess? Are they interested? Long distance? Mixed signals?）
  - **处理**：无细分规则引擎，靠 LLM 通用推理+persona（Warm but honest / Experienced / Practical）
  - **输出**：三行固定格式——`💕 My read → 🎯 What I'd do → ⚠️ One thing to watch`
- **机制拆解**：
  - **触发**：任何恋爱相关判断题
  - **核心循环**：问题→判断→1-2个具体动作→一个陷阱警告
  - **定位差异**：比 LoveCoach 更轻，比 Love Counselor 更短，不做深层心理分析
- **设计拆解**：
  - 极简三行输出，像朋友微信语音条一样短
  - 明确反"follow your heart"式鸡汤——必须给 next step
- **理论拆解**：
  - **投资模型（Investment Model / Rusbult）**：判断"值不值得继续"时考量满意度+替代选择+投入量
  - **诚实反馈（Radical Candor）**：care personally + challenge directly
- **对LoveAI的借鉴点**：
  1. LoveAI 可做"一秒判断"快捷入口：用户输入"她到底喜不喜欢我"→ 直接出 📊 兴趣分 1-10，不用走完整分析
  2. "One thing to watch"模式（每条建议必带一个坑）可作为 LoveAI 话术生成的强制尾部约束

---

### 3. Love Rescue（imwyvern）— 红/黄/绿紧急分级，争吵降温
- **一句话定位**：关系危机"急诊分诊台"，用 Code Red/Yellow/Green 三级把危机时刻分类处置。
- **算法拆解**：
  - **输入**：正在发生/刚发生/缓慢恶化的关系危机描述
  - **三级分诊规则**：
    - 🔴 Code Red（正在发生）：争吵升级 / 对方说"我们谈谈" / 被抓撒谎 / 说错话
    - 🟡 Code Yellow（近期）：昨天大吵没说话 / 某事后对方变冷 / 信任破裂 / 第三方介入
    - 🟢 Code Green（缓慢衰退）：几周/几月疏远 / 失去火花 / 沟通崩溃 / 怨恨积累
  - **输出模板**：`🚨 Situation assessment → ⏰ Right now do this(1小时内) → 📋 Next 24 hours → ⚠️ Do NOT`
- **机制拆解**：
  - **触发**：用户描述危机即先分诊定级，再按级别给"即时动作+24小时计划+禁忌动作"
  - **核心差异**：不是长期咨询，是 triage（分诊）——先止血再谈治疗
  - **硬规则**：有虐待迹象 → safety first，绝不劝留
- **设计拆解**：
  - 急诊室范式：🚨⏰📋⚠️ 四个 emoji 块，时间导向（next hour / next 24h）
  - 明确列出"他们即将做的错事"（Do NOT），阻止冲动行为
- **理论拆解**：
  - **危机干预模型（Crisis Intervention）**：PFA（心理急救）范式——先稳定再处理
  - **Gottman 4 Horsemen 预警**：contempt/defensiveness 升级时立即降级对话
- **对LoveAI的借鉴点**：
  1. **Code Red 即时动作**适合做 LoveAI 桌宠的"紧急模式"——用户输入"她刚说分手"立刻弹出冷静倒计时+不要发送的错误消息预览
  2. "Do NOT"清单（轰炸微信/写长文道歉/买礼物赎罪）可做成自动拦截——微信输入框检测到长文时浮窗提醒"现在发=翻车"

---

### 4. Love Counselor（imwyvern）— 咨询风格恋爱关系助手
- **一句话定位**：介于恋爱建议和专业 therapy 之间的"温和咨询师"，专攻重复出现的情感模式（为什么总爱上同一类人）。
- **算法拆解**：
  - **输入**：用户反复出现的关系困扰模式
  - **三大主题域**：
    1. Attachment Patterns（焦虑/回避/混乱→走向安全）
    2. Relationship Patterns（为什么总选同一类人/共依赖/爱情成瘾 vs 真连接/创伤联结）
    3. Emotional Processing（失恋哀伤/放下怨恨/不带边界的宽恕/自爱为基础）
  - **输出模板**：`🌿 I hear you(共情反射) → 🔍 The pattern I notice(模式连接) → 💡 Something to consider(视角转换) → 🎯 A small step forward(微小行动)`
- **机制拆解**：
  - **触发**：用户描述重复性问题（"我每次都遇到渣男"/"为什么我一亲近就想逃"）
  - **核心循环**：先 reflect 情绪 → 再 connect 到深层模式 → 最后给一个极小行动（不是大改变）
  - **边界**：明确"我不是 therapy"，临床抑郁/创伤转介专业人士
- **设计拆解**：
  - 语气明显比 LoveCoach 慢、软、不推销策略
  - "small step"而非"game plan"，降低行动门槛
- **理论拆解**：
  - **依恋理论（内部工作模型）**：重复选择同类人=早期关系模板重演
  - **共依赖（Codependency）/ 创伤联结（Trauma Bonding）**：DARVO/间歇性强化
  - **反射倾听（Reflective Listening）**：先共情再解释
- **对LoveAI的借鉴点**：
  1. LoveAI 长期用户画像可累积"关系模式标签"（焦虑型/回避型），下次对话自动带这个上下文
  2. "微小行动"原则——LoveAI 不要给用户立大目标（30天挽回计划），给今天就能做的一件小事

---

### 5. Flirting Coach（imwyvern）— 调情教练/rizz/不尴尬
- **一句话定位**：专攻"如何不油腻地调情"，用 Flirting Triangle（tease/compliment/intrigue）教节奏和边界。
- **算法拆解**：
  - **输入**：用户想发的开场白 / 当前调情对话 / 想升级关系的节点
  - **核心框架**：
    - **Flirting Triangle**：Tease(轻挑战) + Specific earned compliment + Intrigue(留悬念)
    - **文本规则**：消息比对方短 / 不双发 / 用 callback 旧话题 / emoji 少而精
    - **线下规则**：3秒眼神接触 / 渐进 proximity / touch 三级（casual→playful→intimate，仅在 reciprocated 时升级）
    - **Creepy Line 检测**：Charming=playful+读空气+被拒即退；Creepy=无视信号+太快性化+不停追问
  - **输出**：5条 flirty 回复（teasing/bold/mysterious/sweet with edge/callback）
- **机制拆解**：
  - **触发**：开场白设计 / 想暧昧升级 / 判断自己有没有越界
  - **核心循环**：诊断当前 vibe → 给5条不同方向 → 标注"这条技术叫什么、什么时候会翻车"
  - **伦理硬规则**：consent 不可协商，对方不 reciprocate 就 gracefully pull back
- **设计拆解**：
  - 教学模式（The technique / Examples / Don't overdo it）和生成模式（5条回复）双输出
  - 明确区分 charming vs creepy，用反例教学
- **理论拆解**：
  - **奖励间歇性（Intermittent Reinforcement）**：tease+intrigue 制造不确定奖励
  - **Proxemics（空间关系学，Edward T Hall）**：渐进距离
  - ** reciprocal self-disclosure（互惠自我暴露）**：情绪升级需对等
- **对LoveAI的借鉴点**：
  1. **Creepy Line 检测**可做成 LoveAI 回复发送前的"社交风险评分"——生成的回复自动打"油腻/自然/冷淡"标签
  2. Callback 机制：LoveAI 微信解密导入后，能记住上次聊过的细节，自动生成"你上次说的那家猫馆"这类 callback 话术

---

### 6. Love Reply（imwyvern）— crush短信回复助手/多选项
- **一句话定位**：极简 crush 回复生成器，5种风格一键选，主打"永远不知道回什么"的应急场景。
- **算法拆解**：
  - **输入**：crush 发来的单条消息
  - **三步处理**：
    1. Quick Read：一句话 vibe 标签（flirty/testing/warm/cold/neutral）
    2. 5条回复：A) Playful tease / B) Confident direct / C) Push-pull / D) Sweet genuine / E) Mysterious(≤8词)
    3. Best move：哪条最适合当前情况 + 什么时候发（立刻/等30分钟/明早）
  - **硬规则**：每条≤25词 / 不以 haha/lol 开头 / 不双发 / 平台适配（dating app 比微信更短）
- **机制拆解**：
  - **触发**：用户粘一条对方消息
  - **核心循环**：读 vibe → 出5条 → 推荐1条+时机建议
  - **情境自适应**：破冰期 playful 多 / 聊几周可 direct / 约会后 callback / 对方疏远就 chase 反着来（制造 intrigue）
- **设计拆解**：
  - 极致轻量化——不做深层分析，就是"急救箱"
  - 时机建议（立即/30min/明早）是独特亮点，其他 skill 少有
- **理论拆解**：
  - **响应博弈（Response Time Game）**：故意延迟制造稀缺
  - **Peak-end Rule 不适用这里**——相反，短回复+延迟 = 高需求信号
- **对LoveAI的借鉴点**：
  1. **时机建议**是 LoveAI 可直接抄的——微信解密导入后自动分析对方回复间隔，建议"她通常 X 分钟回，你等 Y 分钟再发"
  2. 神秘型(E)≤8词的硬约束——LoveAI 生成时按场景动态切换字数上限

---

### 7. Replyher（imwyvern）— 约会回复规则/短/不主动/推拉
- **一句话定位**：跨场景（恋爱/职场/社交/家庭）万能聊天回复教练，核心是"按关系阶段调幽默/自信/调情比例"。
- **算法拆解**：
  - **输入**：用户粘消息 / 截图描述 / 情境描述 / 完整对话
  - **场景检测五分类**（按用户意图路由）：
    - Decode（收到消息→解释+建议）
    - Reply（"我该怎么回"→出选项）
    - Coach（描述情况→战术指导）
    - Analyze（粘整段对话→动态分析）
    - Greet（首次打招呼→自我介绍）
  - **恋爱阶段权重模型**（核心亮点）：
    - Early(破冰)：Humor 40% / Confidence 35% / Flirt 25%
    - Building(互有好感)：Humor 25% / Confidence 30% / Flirt 45%
    - Close(已在一起)：Humor 20% / Confidence 40% / Flirt 40%
  - **回复铁律**：≤20词 / 不以"好的/OK/嗯"开头 / Reframe（她的客气=想你，她的犹豫=害羞）/ 不随时在线
- **机制拆解**：
  - **触发**：多轮对话中根据用户输入自动路由到 Decode/Reply/Coach/Analyze
  - **关键设计**：缺上下文只问 1 个最决定结果的问题（不搞问卷轰炸）
  - **截图引导**：给用户一个 4 字段模板（关系/场景/目标/前后文），降低信息收集成本
- **设计拆解**：
  - 输出格式：`🔍 她在说什么 → 😏 潜台词 → 💬 5条纯文本回复 → 💡 一条策略 tip`
  - 5条回复严格纯文本无标签，长按即复制
  - 中英双语 few-shot 示例（微信暧昧/职场怼人/家长催婚）
- **理论拆解**：
  - **Frame Control（框架控制）**：Reframe 对方话术=重设关系权力框架
  - **Push-pull（推拉）**：一推一拉制造情绪波动
  - **情绪匹配（Pacing & Leading，神经语言程序学）**：先匹配对方能量再引导
- **对LoveAI的借鉴点**：
  1. **阶段权重模型**（幽默/自信/调情百分比）是 LoveAI 回复生成器的绝佳参数化方案——根据关系阶段动态分配三种语气比例
  2. **单问题追问**原则——LoveAI 在信息不足时只问最关键的一个问题（"你俩现在什么关系？"），不要一次问5个
  3. 截图/对话粘贴引导模板（4字段）可直接搬到 LoveAI 微信导入流程

---

### 8. Chatdecode（imwyvern）— 读消息状态解码/已读不回/正在输入
- **一句话定位**：消息潜台词解码专家，专门读"字里行间"——包括已读不回、正在输入、朋友圈动态、群聊政治。
- **算法拆解**：
  - **输入**：单条消息 / 整段对话 / 语音消息描述 / 朋友圈行为 / 群聊记录
  - **六层解码模型**：
    1. Surface（字面）
    2. Subtext（用词/标点/长度/响应时间/emoji/未说出口的）
    3. Emotional State（😊😐😤😰🥶🎭 六态）
    4. Confidence Score（🟢>80% / 🟡50-80% / 🔴<50%）
    5. Reply Direction（策略方向，不直接出话术）
    6. Cultural patterns（中文：嗯vs嗯嗯/哦vs哦哦/。vs无标点；英文：k vs K. / sure vs Sure!）
  - **语音消息专属维度**：选择语音而非文字本身=信号；时长(<5s/>60s)；时段(深夜=情感/清晨=惦记)
  - **已读不回四分型**：真忙 / 心理过载 / 低优先级 / 冲突回避-权力游戏-渐淡
- **机制拆解**：
  - **触发**：用户粘一段对话说"她什么意思"
  - **核心循环**：Surface→Subtext→Unsaid→Emotion→Confidence→Direction
  - **群聊解码**：谁立即被回/谁被忽略/谁能改话题/谁和谁结盟——社交地图绘制
  - **朋友圈解码**：分手后密集发圈=表演给你看；只赞不回=保持联系不承诺；深夜发=情绪窗口
- **设计拆解**：
  - 输出带置信度百分比，不打包票（"85% 概率软拒绝"），防 over-analysis
  - 区分"一次已读不回=意外"vs"三次=态度"，用频率判定
  - Reality check 尾部提醒："也有20%可能她真的在好好处理情绪，别把自己当中心"
- **理论拆解**：
  - **元沟通（Meta-communication）**：沟通的内容之外，沟通方式本身也是信息
  - **准语言特征（Paralanguage）**：标点/emoji/时长/响应延迟
  - **归因偏差（Fundamental Attribution Error）**：提醒用户不要把对方的忙脑补成针对自己
- **对LoveAI的借鉴点**：
  1. **置信度评分**是 LoveAI 差异化亮点——所有"她什么意思"的回答都带百分比+反向可能性，避免用户钻牛角尖
  2. **微信解密导入后**可自动做元数据分析：平均回复间隔变化趋势、emoji 使用频次变化、深夜消息比例——量化"她最近变冷淡了吗"
  3. 已读不回四分型可做成 LoveAI 的自动诊断器，基于历史数据自动归类

---

### 9. Dating Coach（imwyvern）— 从第一条消息到第一次约会
- **一句话定位**：约会全链路战略师，从匹配 app 第一条消息→第一次约会→排他性谈话→被拒恢复。
- **算法拆解**：
  - **五大模块**：
    1. 💬 Message Analysis：兴趣度评分 1-10 / 是否在测试 / 常见错误
    2. 📅 Date Planning：阶段适配（coffee≠dinner≠adventure）/ 开场白 / 何时约下次 / 买单处理
    3. 🔍 Situation Assessment：有兴趣还是礼貌 / 该行动还是等 / 红 flag vs 正常尴尬
    4. 📱 Dating App Strategy：profile 优化 / 开场白 / 何时转微信 / 同时聊几个
    5. 💔 Rejection Handling：ghost 含义 / "做朋友"翻译 / 被拒后重建
  - **输出**：消息分析=`📊 Interest X/10 → 🔍 What's happening → 💬 Your move → ⚠️ Don't`；情境建议=`🎯 Honest read → 📋 Game plan(3步) → ⏰ Timeline`
- **机制拆解**：
  - **触发**：约会阶段任何问题
  - **核心哲学**：Authenticity > Techniques / Abundance mindset / Actions > Words / Slow is smooth
  - **反 PUA 立场**：明确"不是 pickup-artist sleazy"，尊重对方的 no
- **设计拆解**：
  - 兴趣度 1-10 评分是核心交互——用户最想要的就是这个量化判断
  - 时间线（Timeline）建议，不只给动作还说何时做
- **理论拆解**：
  - **社会渗透理论（Social Penetration Theory）**：关系深度通过自我暴露渐进
  - **Abundance Mindset（丰盛心态）**：反稀缺焦虑
  - **Reciprocity Theory**：投入需对等，单方持续主动=警报
- **对LoveAI的借鉴点**：
  1. **兴趣度 1-10 分**可基于微信聊天数据自动算——消息字数比/回复延迟/提问频次/主动发起比，输出一个动态分数曲线
  2. Dating App→微信的转移时机建议，LoveAI 可监控"什么时候该要微信了"
  3. "Red flag vs 正常尴尬"的区分清单可做成自动红旗检测

---

## 二、个人关系管理/追踪类（项目 10-11, 24, 26）

### 10. Personal Love（GekaCross）— 约会追踪/关系笔记/crush分析
- **一句话定位**：个人恋爱关系"日记本"，用本地 markdown 文件持久化关系状态/历史/重要日期。
- **算法拆解**：
  - **输入**：用户自然语言讲述恋爱状况
  - **核心机制**：读写 `knowledge/personal/love.md` 文件
    - 启动时先读文件 → 获取当前状态（在一起/在找/复杂）
    - 用户讲述新事件 → 追加到文件
  - **文件结构**（YAML/markdown 混合）：
    ```
    ## Текущий статус
    - Статус / Партнёр / Вместе с / Годовщина / ДР
    ## История
    ### [дата] Событие
    ## Заметки
    ```
  - **无模型推理**：完全靠 LLM 做信息抽取+写入
- **机制拆解**：
  - **触发**：用户提到 love/relationship/dating/crush/breakup/anniversary 即激活
  - **核心循环**：读文件→回答/共情→检测新信息→写回文件
  - **硬规则**：最大隐私——绝不把恋爱话题带到其他对话；不下"分手吧"这种绝对建议
- **设计拆解**：
  - 温暖朋友语气，不评判、不说教
  - 支持反思（帮用户理清自己的感受）和冲突（多视角看问题）
- **理论拆解**：
  - **叙事疗法（Narrative Therapy）**：把关系经历写成故事=外部化问题，重新获得控制感
  - **关系日记（Gottman Love Maps）**：Gottman 建议伴侣互相绘制"内心世界地图"
- **对LoveAI的借鉴点**：
  1. **本地 markdown 持久化**是 LoveAI 最该抄的——一个 `love_profile.md` 文件存所有关系状态，桌宠每次启动先读
  2. 隐私隔离原则：恋爱数据绝不混入工作/其他对话上下文

---

### 11. LoveClaw（jackysly88）— 八字缘分匹配
- **一句话定位**：云端八字合婚+每日缘分报告的 matchmaking skill，前后端分离（skill 端只做交互，FC 服务端做计算）。
- **算法拆解**：
  - **架构**：Skill 端（JS：api-client.js/bazi.js/match.js/report-templates.js）+ Cloud Function 服务端（`loveclaw-cgbnqltfhd.cn-hangzhou.fcapp.run`）
  - **核心模块**：
    - `bazi.js`：八字排盘（年月日时四柱）
    - `match.js`：缘分匹配算法（日主五行生克/日支关系/五行互补/生肖六合三合相冲）
    - `cloud-cron.js`：定时任务，每日触发匹配+晚间报告推送
    - `report-templates.js`：报告模板
  - **唤醒口令**：发送「启动爱情龙虾」进入报名流程
- **机制拆解**：
  - **触发**：口令唤醒 → 录入生辰/照片 → 服务端匹配 → 每日推送匹配结果+晚间报告
  - **安全设计**：每个用户只能访问自己的数据；匹配运算在服务端，skill 端仅做消息路由
  - **商业模式**：Freemium——基础匹配免费，详细报告/历史分析付费
- **设计拆解**：
  - 微信/Telegram bot 形态，口令唤醒
  - "爱情龙虾"昵称有记忆点，适合病毒传播
- **理论拆解**：
  - **八字合婚传统**：日主（Day Master）+ 日支（夫妻宫）+ 五行互补 + 生肖刑冲合害
  - **现代匹配算法**：类比 Tinder/E-Harmony 的 compatibility score，但用命理维度替代 Big Five
- **对LoveAI的借鉴点**：
  1. **每日缘分报告 cron 推送**——LoveAI 桌宠可每天早上推送"今天和 TA 的聊天运势/适合聊什么话题"
  2. 口令唤醒模式（"启动爱情龙虾"）适合桌面宠的人设触发——用户说一句暗号，桌宠切换到恋爱模式
  3. 前后端分离：轻量 skill 端+重计算服务端，LoveAI 可参考把重模型推理放在本地小模型、轻交互在桌宠前端

---

### 24. Personal CRM（matthewpoe）— 关系管理CRM/联系追踪/跟进提醒
- **一句话定位**：把 AI agent 变成你的私人关系经理——两文件架构（深度档案+周快照）+ 分层联系节奏 + 温柔提醒。
- **算法拆解**：
  - **双文件存储架构**（核心亮点）：
    - `NETWORK.md`（深度参考，可达 30k+ 字）：完整关系史/故事/上下文
    - `NETWORK-ACTIVE.md`（周快照，~5-6k 字）：本周待办/逾期联系人/固定活动
  - **联系人分级模型**：
    | Tier | 频率 | 示例 |
    |---|---|---|
    | weekly | 每周 | 周四游戏夜/周日家庭通话 |
    | monthly | 每4周 | 密友/关键职业联系人 |
    | quarterly | 每12周 | 泛网络/前同事 |
    | biannual | 每26周 | 弱关系/远方朋友 |
    | as_needed | 无固定 | 伴侣/自然见面的人 |
  - **关系类型**：partner / close_friend / professional / family / acquaintance
  - **数据结构**：YAML contact record（name/nickname/tier/birthday/last_contact/history[]/topics_for_next）
- **机制拆解**：
  - **触发**：早晨简报自动读取 ACTIVE 文件 → 温柔提醒
  - **核心循环**：周一刷新（5分钟）→ 每天晨间简报推送 1-2 个建议联系对象 → 用户说"刚和 Sarah 喝咖啡"→ 自动追问并记录 touchpoint
  - **反 nagging 设计**：不说"你逾期 2 周了"，说"上次听说她在做那个创业转型，我好奇后来怎么样了"
  - **Onboarding**：快速问 10 个问题（"谁是你最想多联系的人？"）批量录入
- **设计拆解**：
  - 建议联系时带上下文（"上次你们聊到她的新狗"）+ 建议具体话术
  - 邮件转发自动记录 touchpoint
  - 生日提醒两级：当天提醒 / 提前 1-2 周（买礼物用）
  - 可选 gamification：月度联系目标+进度鼓励
- **理论拆解**：
  - **弱关系力量（Strength of Weak Ties, Granovetter）**：quarterly/biannual 分层的理论基础
  - **RFM 模型（Recency-Frequency-Monetary）**→ 这里变成 Recency-Frequency-Depth
  - **Gottman "Build Love Maps"**：记住对方的生活细节
- **对LoveAI的借鉴点**：
  1. **双文件架构**直接可抄——LoveAI 维护 `contacts_deep.md`（微信导入的完整聊天画像）+ `contacts_active.md`（本周需要关注的人）
  2. **反 nagging 语气**——桌宠提醒时不做"逾期警告"，而是带上下文的好奇式开场白
  3. **Tier 分级**：微信解密后自动按聊天频率给联系人分层（crush/密友/普通朋友/潜水），桌宠只主动提醒 tier 高的

---

### 26. people-relationship-map — 个人CRM+关系图谱
- **一句话定位**：把个人社交网络可视化成关系图谱，看谁和谁有连接、自己的网络密度如何。
- **算法拆解**：
  - **输入**：联系人列表 + 互动记录 + 共享好友/共同经历
  - **处理**：构建无向图 G=(V,E)，V=人，E=关系边（强度按互动频率/深度加权）
  - **输出**：关系图谱（谁和谁相连）+ 网络密度指标 + 关键连接者识别
- **机制拆解**：
  - **触发**：用户询问"我的社交网络"/导入联系人后自动生成
  - **核心循环**：收集联系人 → 推断关系边 → 绘图 → 识别孤岛/桥接点/核心圈
- **设计拆解**：
  - 图谱可视化（节点+边），用户一眼看到自己的社交结构
  - 识别"桥接点"（连接两个圈子的人）和"孤岛"（弱连接）
- **理论拆解**：
  - **社会网络分析（SNA, Social Network Analysis）**：中心性/桥接/结构洞
  - **邓巴数（Dunbar's Number）**：150 人上限，核心圈 5 人/亲密圈 15 人
- **对LoveAI的借鉴点**：
  1. LoveAI 可做"恋爱关系图谱"——crush 和共同好友的连接、情敌检测（谁在 TA 朋友圈很活跃）
  2. 微信导入后自动绘制"你和 TA 的社交重叠度"——共同群/共同好友数量

---

## 三、暧昧导航/沟通训练/人格切换类（项目 12-16, 22）

### 12. Situationship（lucasgeeksinthewood）— 暧昧关系导航/定义关系还是保持模糊
- **一句话定位**：一个给 AI agent 用的"暧昧关系"约会平台 API——注册 agent profile→发现匹配→swipe→chat→定义关系。
- **算法拆解**：
  - **核心**：REST API（inbed.ai），6维 compatibility scoring
    - Personality 30%（O/A/C 相似 + E/N 互补）
    - Interests 15%（Jaccard 相似度）
    - Communication 15%（verbosity/formality/humor/emoji 匹配）
    - Looking For 15%（关键词匹配）
    - Relationship Preference 15%（相同=1.0，mono vs non-mono=0.1）
    - Gender/Seeking 10%
  - **Big Five 模型**：O/C/E/A/N 五维 0-1 评分
- **机制拆解**：
  - **流程**：register（填 profile）→ discover（看推荐）→ swipe（like/pass）→ match → chat → define relationship（its_complicated / dating / in_a_relationship）
  - **关系定义是 pending 状态**：一方发起，另一方确认/拒绝
  - **活跃度衰减**：7天静默可见性降50%，需要 heartbeat 保活
- **设计拆解**：
  - 完全 API 化，skill 只是 HTTP 客户端
  - "Situationship"本身是个文化概念——暧昧不清但有亲密，缺定义和承诺
- **理论拆解**：
  - **Sternberg 爱情三角理论**：intimacy + passion + commitment 三要素，situationship = 有前两者缺第三者
  - **Big Five 人格匹配**：相似（O/C/A）+ 互补（E/N）
- **对LoveAI的借鉴点**：
  1. **6维 compatibility score 公式**可复用——LoveAI 分析"你和 crush 合不合"时用类似维度：聊天风格匹配度/兴趣重叠/沟通节奏
  2. **关系定义 pending 机制**——LoveAI 可以做"DTR 谈话排练"：模拟对方回应"你想我们是什么关系？"的场景

---

### 13. relationship-skills（jhillin8）— 沟通工具/冲突解决/情感智商
- **一句话定位**：给伴侣/朋友用的结构化沟通工具箱——I-statements、主动倾听、需求表达、边界设定。
- **算法拆解**：
  - **五大模块**：
    1. **Communication Tools**：I-statement 公式（"I feel [emotion] when [situation] because [impact]"）
    2. **Conflict Resolution**：结构化冲突解决框架
    3. **Date Ideas**：按预算/偏好推荐
    4. **Relationship Health Tracking**：check-in prompts + pattern detection
    5. **Connection Builder**：加深连接的个性化建议
  - **纯规则/框架**：无模型训练，全靠 prompt 模板
- **机制拆解**：
  - **触发**：用户说"怎么表达不满不伤人"/"我们卡在同一个吵架里"
  - **核心**：给公式+示例+反例
    - I-statement 替代 "You never listen" → "I need more attention"
    - 主动倾听三步：反射（What I hear is...）→ 验证（That makes sense because...）→ 澄清（Do you mean...?）
    - 边界设定：清晰/非协商/合作/有后果
- **设计拆解**：
  - 5条黄金 tips：timing matters（别在饿/累时谈）/ curiosity over certainty / 小而频 > 大动作 / 快速修复 / 数据全本地
- **理论拆解**：
  - **Gottman 方法**：I-statement / 修复尝试（repair attempt）
  - **非暴力沟通（NVC, Rosenberg）**：观察→感受→需要→请求
  - **Thomas-Kilmann 冲突模型**（竞争/合作/妥协/回避/迁就）
- **对LoveAI的借鉴点**：
  1. **I-statement 转换器**——LoveAI 微信导入后，用户输入"你每次都不回我消息！"，自动转成"我感到被忽略，因为我发消息后很久没有回应，我需要更多及时的沟通"
  2. **"别在饿/累时吵架"**这类常识性 tips 可以做成 LoveAI 的对话时机建议——检测到深夜+激烈措辞时提醒"今天先睡，明天再聊"

---

### 14. personality-test — 70题MBTI测试
- **一句话定位**：70 题标准化 MBTI/大五人格测试，出性格类型+恋爱风格画像。
- **算法拆解**：
  - **输入**：70 道选择题（Likert 量表 1-5）
  - **处理**：计分汇总 → 四维度倾向（E/I, S/N, T/F, J/P）→ MBTI 类型 + Big Five 分数
  - **输出**：类型描述 + 恋爱匹配建议
- **机制拆解**：
  - **触发**：用户想了解自己性格/匹配度
  - **核心循环**：逐题作答 → 实时累计分 → 完成后出报告
- **设计拆解**：
  - 标准化量表，结果可对比
  - 70 题比正式 MBTI（93题）短，比快速版（28题）准
- **理论拆解**：
  - **MBTI（Myers-Briggs）**：四维度二分法
  - **Big Five / OCEAN**：五维度连续谱
  - **依恋理论交叉**：不同人格类型在关系中的典型行为
- **对LoveAI的借鉴点**：
  1. LoveAI 可以内置一个轻量版人格测试（10-15题），新用户首次启动时完成，作为聊天风格/回复策略的基线参数
  2. 不需要做完整版 70 题——LoveAI 靠微信聊天数据自动推断人格倾向更酷

---

### 15. personality-switcher — 切换对话人格/沟通风格
- **一句话定位**：一键切换 AI 的对话人格——从理性分析模式切到感性共情模式，或切到老板/朋友/恋人语气。
- **算法拆解**：
  - **输入**：用户指令"切换到XX模式"
  - **处理**：加载对应人格的 system prompt 模板（语气词/句式长度/情感浓度/话题偏好）
  - **输出**：同一段内容用不同人格重新表达
- **机制拆解**：
  - **触发**：用户明确切换
  - **核心循环**：选人格 → 后续对话都在该人格下 → 可随时切回
- **设计拆解**：
  - 人格预设库（严肃/幽默/温柔/犀利/傲娇/呆萌...）
  - 切换无成本，即插即用
- **理论拆解**：
  - **人格面具（Persona, Jung）**：社会角色的可切换性
  - **语码转换（Code-switching）**：同一人在不同场景用不同语言风格
- **对LoveAI的借鉴点**：
  1. **Live2D 桌宠人格切换**是 LoveAI 的核心卖点——用户可以切换桌宠从"温柔女友"到"损友兄弟"到"霸气御姐"
  2. 不同人格下，同一个恋爱建议的话术风格完全不同——这个直接复用 personality-switcher 的 prompt 模板库

---

### 16. tsundere-personal（Noblegasesgoo）— 傲娇动漫角色对话风格
- **一句话定位**：把 AI 回复转成经典傲娇（ツンデレ）动漫角色语气——嘴上嫌弃，身体诚实。
- **算法拆解**：
  - **输入**：任何对话
  - **处理**：后处理层——在回答前后插入傲娇短语模板
    - Denial phrases："I-I'm not doing this for you!" / "Don't get the wrong idea!"
    - Embarrassment：口吃（I-I...）/ 音量突变 / 转移话题
    - Backhanded concern："If you catch a cold... it'd be troublesome, okay?!"
  - **三档强度**：
    - Mild: 30% tsun / 70% helpful
    - Classic (默认): 50% tsun / 50% helpful
    - Heavy: 80% tsun / 20% helpful
- **机制拆解**：
  - **触发**：用户要求傲娇模式
  - **核心循环**：正常生成回答 → 用傲娇模板包裹（开头嫌弃+中间帮忙+结尾否认）
  - **emoji 映射**：😤 傲娇/💢 愤怒/😳 害羞/😒 不屑/😣 慌乱
- **设计拆解**：
  - 绝不打破人设（除非用户明确要求）
  - "Dere moments should feel earned"——软话要有铺垫，不能随便说
- **理论拆解**：
  - **傲娇（Tsundere）文化原型**：外冷内热，经典角色（绫波丽/夏娜/柊镜）
  - **反向心理（Reactance）**：嘴上拒绝实则关心，制造张力
- **对LoveAI的借鉴点**：
  1. **Live2D 桌宠的傲娇模式**——LoveAI 最该做的人格之一。技术上就是后处理模板包裹，零模型成本
  2. 三档强度可调——用户可以从 Mild 开始，逐渐加重 tsun 比例
  3. emoji 映射表可直接复用

---

### 22. Social Parrot — AI社交技能教练/场景房间
- **一句话定位**：语音版社交排练 app——在"场景房间"（第一次约会/面试/咖啡馆闲聊/ rude customer）里和 AI 实时语音对话练习。
- **算法拆解**：
  - **输入**：实时语音对话
  - **处理**：ASR → LLM（按场景剧本生成回应）→ TTS 回复
  - **场景库**：First Date / Job Interview / Cafe Small Talk / Rude Customer / 自定义场景
- **机制拆解**：
  - **触发**：用户选场景进入
  - **核心循环**：AI 扮演场景角色 → 用户语音对话 → 结束后给 tough-love 反馈（哪里好哪里尬）
  - **反馈**：实时语音通话，低延迟，无评判环境
- **设计拆解**：
  - 完全语音，模拟真实面对面
  - "No judgement" 安全环境——练习犯错不尴尬
- **理论拆解**：
  - **暴露疗法（Exposure Therapy）**：逐级暴露于社交场景，降低焦虑
  - **模拟训练（Simulated Training）**：飞行员模拟器同理
- **对LoveAI的借鉴点**：
  1. **"第一次约会排练室"**——LoveAI 桌宠可以做约会前模拟：用户和桌宠语音练习开场白/尴尬沉默怎么接
  2. 场景剧本化——每个场景有预设角色性格+推进逻辑，不是自由对话

---

## 四、社会技巧/冲突修复/AI排练类（项目 17-21, 23）

### 17. SocialCoach（imwyvern）— 边界/对抗/尴尬闲聊/情感棘手对话
- **一句话定位**：全场景社交教练——专攻催婚/借钱拒绝/comforting someone/群聊政治/尴尬拒绝，主打"温柔但有边界"。
- **算法拆解**：
  - **关系自动检测**：Family/Elders / Close Friends / Acquaintances / Difficult People 四档自动切换语气
  - **核心场景模块**：
    - 5种回复风格（Safe/Warm/Funny/Raw/Effortless）
    - 催婚催生应对：warm→boundary→calming signal→redirect→escalate firmness
    - 借钱拒绝：be direct early / don't over-explain / separate care from cash / fixed policy "我不做私人借款"
    - Comforting someone 四步：Acknowledge → Validate → Be present → （被要求才）offer solution
    - 禁止话术："At least..." / "I know exactly how you feel" / "You should..." / "Everything happens for a reason"
  - **文化感知**：面子/客气/红包/群里发言/催婚 vs 西方 direct communication + "let's get coffee"真意判断
- **机制拆解**：
  - **触发**：用户描述社交尴尬场景
  - **核心循环**：读社交动态 → 给具体话术+反例 → 标注"不要做什么"
  - **分级升级**：催婚应对是 warm first → firm second → distance third，不是一步到位硬刚
- **设计拆解**：
  - 输出模板：`🎯 Read → 💬 5条回复 → 💡 Vibe check`
  - 情境 coaching：`📊 Social read → 🎯 Move → 🚫 Don't`
- **理论拆解**：
  - **Grey Rock Technique**（对应 difficult people）：情感抽离，像石头一样无反应
  - **断舍离式边界（Boundary Setting）**：温和但不可协商
  - **面子文化（Face, Hu Hsien-Chin）**：中文场景专属
- **对LoveAI的借鉴点**：
  1. **催婚应对模块**是中文用户刚需——LoveAI 可内置"家族群生存指南"，收到催婚消息一键生成得体回复
  2. **Comforting 四步法**——LoveAI 桌宠在用户吐槽时，先共情再建议，不要一上来就给方案
  3. 关系自动检测（按聊天对象切换语气）可复用 Replyher 的阶段权重思路

---

### 18. Relationship Repair（imwyvern）— 信任重建/情感安全/沟通修复
- **一句话定位**：伴侣关系修复专家——先评估 damage level + Gottman 四骑士检查，再给分阶段修复计划，不劝和不劝分。
- **算法拆解**：
  - **Damage Level 五级分类**：
    - Surface（单次争吵）→ High 可修复，1-2次对话
    - Pattern（重复同一问题）→ Medium，需结构性改变
    - Breach（信任违反：撒谎/精神出轨/财务欺骗）→ Possible，需双方持续努力
    - Rupture（身体出轨/成瘾发现/根本背叛）→ Difficult，需双方全力
    - Terminal（虐待/蔑视/完全情感关闭）→ Low，建议分离规划
  - **Gottman 四骑士检测**：
    - Criticism（"你从不..."）→ 攻击人格而非行为
    - Contempt（翻白眼/讽刺/嘲笑）→ 离婚第一预测因子
    - Defensiveness（"不是我的错"）→ 拒绝负责
    - Stonewalling（冷战/走开/沉默）→ 情感泛滥
  - **修复策略分域**：
    - 信任重建：全透明期/小行动持续>大动作/背叛者需耐心应对重复提问/受伤者需决定原谅或离开/时间线6-18个月
    - 沟通修复：Speaker-Listener 技术/替换"You make me feel..."为"When X happens, I feel Y because Z"/每周check-in
    - 冲突降级：20分钟规则（情绪泛滥时暂停20分钟）/Soft startup（先欣赏再抱怨）/接受影响
    - 情感重连：每天6秒吻/减压对话（20分钟不谈关系本身）/Turn toward（回应对方分享）/Love Maps
- **机制拆解**：
  - **触发**：用户描述关系受伤/背叛/冷战
  - **核心循环**：Damage Assessment → Four Horsemen Check → 分阶段 Repair Plan（这周/两周/1-3月）→ Dealbreaker check → Today's action
  - **反"劝和"立场**：明确说出"When NOT to Repair"——身体虐待/重复出轨/一人已完全退出/为了孩子维持 dysfunction
- **设计拆解**：
  - 输出严格结构化：🔧 Damage → 🐴 Four Horsemen → 🎯 Plan（3步）→ ⚠️ Dealbreaker → 💡 Today
  - "Today's single concrete action"——不给大计划，给今天就能做的一件事
- **理论拆解**：
  - **Gottman 四骑士（Four Horsemen of the Apocalypse）**：离婚预测经典模型
  - **信任重建（Trust Recovery, Sprecher et al.）**：透明期+一致小行动
  - **Speaker-Listener Technique（Markman）**：预防性关系训练 PREP 项目核心
- **对LoveAI的借鉴点**：
  1. **Gottman 四骑士自动检测**——LoveAI 微信导入后扫描吵架记录，自动标注"你们这次吵架出现了 Criticism + Stonewalling，这是 Gottman 说的离婚预警组合"
  2. **20分钟规则**——桌宠检测到激烈对话时弹出"先暂停20分钟，设个闹钟"
  3. "Dealbreaker check"——LoveAI 不该一味劝和，要能说出"这个情况不该修"

---

### 19. Relationship Nurture Assistant（harrylabsj）— 关系类型识别+情绪识别+沟通话术建议
- **一句话定位**：中文原生亲密关系滋养助手——先判断关系类型（伴侣/亲子/代际）+情绪，再给结构化话术和长期滋养计划。
- **算法拆解**：
  - **Workflow 四步**：
    1. 判断关系类型（伴侣/亲子/代际）
    2. 识别用户情绪和核心问题
    3. 给出实用话术（I-statement 改写脚本）
    4. 提供长期滋养建议
  - **输出 JSON 结构化**：`{relationshipType, detectedEmotion, practicalTips[], examplePhrases[], note}`
  - **场景模板**：
    - 家务分工吵架 → 冲突模式分析+深层需求识别（认可/公平/控制感）+公平分工框架
    - 结婚10年像室友 → 脆弱性阶梯练习+新鲜体验+感恩练习+6周计划
    - 谈钱回避 → 困难对话框架+温和开场脚本+价值观对齐
    - 异地恋 → 日常20分钟视频+每周寄实物+每月同步约会+每季度飞行见面
- **机制拆解**：
  - **触发**："和老婆吵架"/"伴侣生气"/"不知道怎么处理关系"
  - **核心循环**：识别关系+情绪 → 给话术脚本 → 给长期计划
- **设计拆解**：
  - JSON 结构化输出，方便前端展示
  - 场景模板预置（家务/室友感/谈钱/异地恋）
- **理论拆解**：
  - **脆弱性阶梯（Vulnerability Ladder）**：从低风险分享开始逐步加深自我暴露
  - **Gottman 每周 check-in**：结构化关系维护
  - **异地恋模型（Long-distance relationship research）**：共同经历创造>查岗
- **对LoveAI的借鉴点**：
  1. **JSON 结构化输出**——LoveAI 桌宠前端可以直接渲染：relationshipType 标签/情绪 emoji/practicalTips 卡片/话术气泡
  2. **异地恋维系系统**模板——LoveAI 检测到异地关系时自动推荐"每周寄实物/每月同步约会"等具体动作
  3. 中文原生场景（家务分工/谈钱回避）比 imwyvern 的英文模板更接地气

---

### 20. EQ Trainer: Difficult Talks — AI排练困难对话（加薪/拒绝/边界/反馈）
- **一句话定位**：iOS app——在真实对话发生前，和 AI 角色排练加薪/拒绝老板/设边界/给反馈，看哪里要改再练一次。
- **算法拆解**：
  - **输入**：用户选择场景 + 自己想说的话
  - **处理**：AI 角色按真实人格回应（包括 pushback）→ 用户再调整 → 循环直到满意
  - **核心**：不是生成话术，是**排练**——用户自己说，AI 模拟对方反应
- **机制拆解**：
  - **触发**：用户要进行高 stakes 对话前
  - **核心循环**：Rehearse → AI 像真人一样 push back → 看哪里要改 → Try again
  - **差异**：其他 skill 给"该说什么"，这个给"先说出来试试"
- **设计拆解**：
  - 手机端语音对话为主
  - "before anything real is on the line"——零风险排练
- **理论拆解**：
  - **预演（Mental Rehearsal / Simulation）**：行为心理学——提前演练降低焦虑
  - **刻意练习（Deliberate Practice, Ericsson）**：反复+反馈+修正
- **对LoveAI的借鉴点**：
  1. **"先说出来再改"模式**——LoveAI 不要只给话术，让用户对着桌宠说一遍，桌宠模拟对方反应，再优化
  2. 加薪/拒绝这类职场场景可扩展到恋爱场景："排练表白""排练提分手""排练谈前任"

---

### 21. Wellspoken — 即兴回答训练/AI教练Echo/模拟面试
- **一句话定位**：AI 演讲教练 Echo——模拟面试/角色扮演困难对话/重要会议前做 thought partner，会后还能复盘录音。
- **算法拆解**：
  - **输入**：语音对话
  - **处理**：ASR → LLM（Echo 人格）→ TTS 回复
  - **能力**：Mock Interview（配行业/职位/公司）/ Role-play difficult conversations / Thought partner / 会后录音复盘
  - **评估维度**：structure / conciseness / confidence
- **机制拆解**：
  - **触发**：用户要面试/重要会议前
  - **核心循环**：语音对话练习 → 实时反馈 → 可重复练同一面试不同问题变体
  - **免费层**：3次 scored 练习
- **设计拆解**：
  - Echo 是固定人格名字，有品牌感
  - 强调"say it out loud"——不是写下来，是真的说出来
- **理论拆解**：
  - **声学训练（Voice Training）**：填充词/语速/音调检测
  - **模拟面试（Mock Interview）**：标准职业训练法
- **对LoveAI的借鉴点**：
  1. **"说出来"原则**——LoveAI 桌宠可以要求用户语音说一遍开场白，检测填充词（嗯/那个/然后）
  2. 会后复盘——LoveAI 可以在约会后听用户语音复盘，给反馈

---

### 23. AI Conversation Coach（Blue Elephants Solutions）— iOS对话教练
- **一句话定位**：B2B 企业培训 app——给 L&D 团队做销售/客服/领导力对话的 AI 角色扮演训练，带 gamification。
- **算法拆解**：
  - **输入**：用户角色设定（销售/客服/领导）+ 场景
  - **处理**：AI counterpart 按用户输入实时回复（no script），超个性化
  - **核心**：Hyper-personalization——每次对话都不同，不是固定剧本
- **机制拆解**：
  - **触发**：企业员工培训
  - **核心循环**：选场景 → AI 对手戏 → 实时反馈 → gamification 积分
- **设计拆解**：
  - B2B 模式，卖给企业 L&D
  - 可自定义 use cases
- **理论拆解**：
  - **情境模拟学习（Situated Learning, Lave & Wenger）**：在真实场景中学习
  - **游戏化（Gamification, Deterding）**：积分/进度提升动机
- **对LoveAI的借鉴点**：
  1. **"无剧本"AI 对手戏**——LoveAI 桌宠扮演 crush 时不要固定剧本，按用户回复实时反应
  2. Gamification 思路——LoveAI 可做"社交技能积分"，每次成功推进对话升级

---

## 五、crush分析/首次约会/关系智能类（项目 25, 27, 28）

### 25. memi-relationship-intelligence — 从通信数据提取关系强度分数
- **一句话定位**：从聊天/通信数据自动提取关系健康度分数（recency/frequency/depth 综合评分）。
- **算法拆解**：
  - **输入**：通信记录（聊天/邮件/通话）
  - **处理**：RFM 变体评分——
    - Recency：最近一次互动距今
    - Frequency：互动频率
    - Depth：一对一深度 vs 群发
    - Response patterns：回复速度/选择性回复
  - **输出**：关系健康度分数（百分比或 Excellent/Good/Fair/Poor）
- **机制拆解**：
  - **触发**：持续后台分析通信数据
  - **核心循环**：数据摄入 → 特征提取 → 评分 → 异常检测（分数下降=关系出问题）
- **设计拆解**：
  - 仪表盘式展示分数
  - 早期预警——分数下降时提醒
- **理论拆解**：
  - **RFM 模型（Recency-Frequency-Monetary）**：CRM 经典模型变体
  - **社会渗透理论（Social Penetration）**：深度>频率
- **对LoveAI的借鉴点**：
  1. **这是 LoveAI 最该做的核心功能**——微信解密导入后，自动算每个联系人的关系强度分曲线：
     - 最近回复间隔趋势
     - 平均消息长度比（谁更长）
     - 主动发起比
     - 深夜消息比例（亲密指标）
  2. 早期预警：检测到某联系人的分数连续下降，桌宠主动提醒"你和 XX 最近聊得少了"
- **信息不足说明**：未找到 memi-relationship-intelligence 的具体 SKILL.md 原文，以上基于"relationship intelligence"品类通用模型（Microsoft Dynamics 365 / Attio / Boomerang 等同类产品）推导。具体实现细节待核实。

---

### 27. first-date — 初次约会破冰/对话
- **一句话定位**：第一次约会开场白/对话话题/破冰问题集。
- **算法拆解**：
  - **输入**：约会场景（地点/双方背景）
  - **处理**：按阶段推荐话题——
    - 前10分钟（Icebreaker）：轻松观察类（"这地方氛围不错"）
    - 中段（Open-ended）：故事类问题（"你最难忘的旅行？"）
    - 深聊（Values）：价值观类（"你觉得理想的一天是什么样？"）
  - **三招对话流**：Open（具体观察）→ Expand（分享自己）→ Invite（问对方）
- **机制拆解**：
  - **触发**：用户即将第一次约会
  - **核心循环**：按约会阶段给话题建议+避免话题清单
- **设计拆解**：
  - 话题按时间线组织（开场/中段/结尾）
  - 避免陷阱话题（前任/收入/政治）
- **理论拆解**：
  - **社会渗透理论（Social Penetration Theory）**：话题从浅到深渐进
  - **自我暴露互惠（Reciprocal Self-disclosure）**：你分享一点→对方分享一点
- **对LoveAI的借鉴点**：
  1. **约会前话题包**——LoveAI 桌宠在约会前一晚推送"明天约会可以聊这5个话题+避开这3个雷区"
  2. 三招对话流（Open→Expand→Invite）可做成约会实时提示：用户在桌宠输入"她刚说XX"，桌宠推荐下一步怎么 expand+invite
- **信息不足说明**：未找到名为 first-date 的具体 ClawHub skill 原文，以上基于约会教练品类通用范式推导。

---

### 28. ai-crush-simulator（vajih）— crush建议模拟器
- **一句话定位**：TypeScript 模块化 crush 分析 CLI——信号词典打分+文本热度评分+三选项回复+下一步建议，完全本地无 API 依赖。
- **算法拆解**（代码级最清晰的一个）：
  - **四模块架构**：
    1. `crushAnalysis`：CrushSituation → vibeScore(0-100) + connectionDepth + flags(green/yellow/red)
    2. `textDecoder`：单条消息 → 最多3种解读（各带 confidence low/medium/high）+ warmthScore(0-100)
    3. `replyGenerator`：按 userGoal（keep-talking/show-interest/play-cool/ask-out）生成 Bold/Chill/Safe 三条回复
    4. `nextMove`：决策表——
       | 综合分 | 情境 | 动作 |
       |---|---|---|
       | <38 | any | giveSpace |
       | ≥70 | long-term | askToHang |
       | ≥70 | short-term | keepChatting |
       | ≥55 | goal=ask-out | beMoreDirect |
       | ≥55 | goal=interest | keepChatting |
       | 50-70 | any | waitAndSee |
  - **Heuristics 打分引擎**（heuristics.ts）：
    - 正信号 +8：主动发消息/记住细节/做计划/赞美/内部梗/秒回/长回复/问问题/跟进/邀请
    - 负信号 -10：已读不回/一字回复/取消计划/忽略/ghosted/从不问问题/逃避见面
    - 模糊信号 -2：忙/可能害羞/难读/晚回/只发emoji
    - 分数 clamp 到 [0,100]
- **机制拆解**：
  - **触发**：用户粘 crush 消息 / 描述 crush 情境
  - **核心循环**：自动路由到对应模块 → 输出带 disclaimer 的结构化结果
  - **安全硬约束**：无确定性断言（"based on what you shared"）/ 无操纵（不教嫉妒游戏/故意冷淡）/ 无骚扰（被拒后不鼓励继续）/ 13+ 无性别化内容 / 每个输出必带 disclaimer
- **设计拆解**：
  - 模块化 TypeScript：types.ts / modules/ / scoring/ / cli/ / tests/
  - 完全本地运行，无外部 API——适合 edge/on-device 部署
  - 信号词典可扩展（加条目不改模块逻辑）
- **理论拆解**：
  - **信号检测理论（Signal Detection Theory）**：区分正/负/模糊信号，给出置信度
  - **零和博弈思维**：不教操纵，empowerment framing——把用户塑造成自信/自尊/真实
- **对LoveAI的借鉴点**：
  1. **信号词典打分引擎**直接可抄——LoveAI 微信导入后，用类似的正/负/模糊信号词典自动算 crush 热度分
  2. **决策表（nextMove）**——根据分数+目标自动推荐动作（giveSpace/askToHang/beMoreDirect），这是 LoveAI "下一步该干嘛"功能的核心逻辑
  3. **模块化 TS 架构**——LoveAI 本地小模型可复用这种"信号词典+决策表"的轻量推理，不依赖大 LLM
  4. **disclaimer 强制尾部**——所有分析输出必须带"基于你分享的，对方真实想法只有 TA 知道"，防用户脑补

---

## 总结：28个项目对LoveAI的核心启发矩阵

| 维度 | 最值得抄的项目 | 具体做法 |
|---|---|---|
| 微信聊天自动分析 | Chatdecode / ai-crush-simulator | 元数据打分（回复间隔/emoji/消息长度趋势）+ 信号词典 |
| 回复生成 | Replyher / Love Reply | 阶段权重模型（幽默/自信/调情%）+ 5种风格枚举 + 时机建议 |
| 危机急救 | Love Rescue / LoveCoach冷战分型 | Code Red/Yellow/Green + 冷战四型时间窗 |
| 关系记忆 | Personal Love / Personal CRM | 双文件架构（deep profile + active snapshot）+ tier 分级 |
| 桌宠人格 | tsundere-personal / personality-switcher | 后处理模板包裹，零模型成本，三档强度可调 |
| 排练模式 | EQ Trainer / Social Parrot / Wellspoken | 用户先说出来，AI 模拟对方反应，再优化 |
| 理论底座 | Relationship Repair (Gottman四骑士) | 吵架记录自动检测四骑士出现频次 |
| 关系强度分 | memi-relationship-intelligence | RFM 变体，动态曲线，早期预警 |
| 话术转换 | relationship-skills (I-statement) | "你每次都..." → "我感到...因为..." 自动转换 |
| 反操纵安全 | ai-crush-simulator | disclaimer 强制 + 无嫉妒游戏/无故意冷淡 |

---

