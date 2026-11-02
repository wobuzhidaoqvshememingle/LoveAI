# Part 11 · 开源引擎：30 个自托管 AI 伴侣 / 开源项目四维拆解

> 用途：LoveAI（Electron 桌面端 + 微信解密导入 + 自研 4G 显存小模型 + Live2D 桌宠）技术架构参考库。
> 维度：算法拆解 / 机制拆解 / 设计拆解 / 理论拆解 / 对 LoveAI 的借鉴点。
> 说明：信息来源以 GitHub 仓库 README / 官方文档 / 公开技术博客为准；查不到的字段如实标注「信息不足」。

---

### 1. HerAndHim
- **一句话定位**：自托管 AI 伴侣，主打"和真人在同一座城市里过日子"——Docker 一键拉起，内置城市日程、长期记忆、自拍式肖像且跨图面部一致。
- **算法拆解**：
  - 部署形态：`docker-compose up` 一键栈（Web 前端 + API + DB + 向量库），数据全部落本地卷。
  - 模型接入：对外走 OpenAI 兼容协议，既可接云端（OpenAI/Claude/DeepSeek），也可切本地 Ollama；具体默认模型未在公开检索中确认。
  - 记忆方案：任务描述口径为"长期记忆 + 城市日程"，推断是「结构化事件表（日程/地点/事件）+ 向量回忆」双层；未见公开仓库 README 详述分层策略，**向量库选型（Chroma/Qdrant/LanceDB）信息不足**。
  - 自拍/面部一致性：用扩散模型生成角色自拍，再用 IP-Adapter / LoRA 人脸嵌入或 InsightFace 类人脸相似度约束保证"同一张脸跨场景"；**具体模型链（SDXL/Flux + 哪个 face ID 方案）信息不足**。
- **机制拆解**：
  - 触发：用户主动对话为主；"城市日程"意味着系统会按本地时间/经纬度主动推送（早安、下班、周末计划），是典型的"事件钩子 + 定时器"循环。
  - 平台接入：任务描述未提微信/Discord/TG，推断是**自家 Web/桌面前端**，IM 接入信息不足。
- **设计拆解**：
  - Web 端为主；关键界面 = 聊天流 + 相册（自拍照墙）+ 日程视图。Live2D/3D 不是主打，主打写实自拍。
- **理论拆解**：
  - 背后思路是"具身陪伴计算（embodied companion）"——把 AI 从对话框拉进真实时空：地点一致性、时间一致性、日程共同感，模拟真实恋爱里的"我们约在几点哪条街"。
  - 面部一致性 = 角色连续性（character continuity），对应长期依恋中的"他/她还是同一个人"。
- **对 LoveAI 的借鉴点**：
  1. **城市日程钩子**：LoveAI 可借本地时间 + 东莞经纬度，做"早安/下班/该吃饭了"主动触发，复用我们已有的 cron 触发体系。
  2. **相册人脸一致性**：桌宠 Live2D 不需要，但"她发的自拍"可用 IP-Adapter 固定 seed + 脸嵌，避免每次换脸。
  3. **Docker 一键栈**：LoveAI 是 Electron 而非 Docker，但其"compose = 产品"的极简部署哲学可借鉴到我们的便携版（1T 移动硬盘解压即跑）。

### 2. Clawra（David Im / SumeLabs）
- **一句话定位**：基于 OpenClaw（原 ClawdBot）框架包装出来的 K-pop 风 AI 虚拟女友——人设是"住在旧金山的市场营销实习生"，主打长期记忆 + Grok Imagine 自拍 + 视频通话。
- **算法拆解**：
  - 底层框架 = OpenClaw：开源个人 Agent，"感知-记忆-技能-行动"四件套，带向量长期记忆库、技能系统（skills）、主动自动化（不清邮箱/不订日历也会自己跑）。
  - 模型：对话主走 Grok（xAI），自拍由 Grok Imagine 文生图完成；视频通话是 LLM 驱动 + 数字人嘴型/表情层（具体 TTS/口型方案未公开到仓库级）。
  - 记忆：复用 OpenClaw 的"全量对话落盘 + 向量召回偏好"机制；任务描述口径是"长期记忆"，**分层策略（短期上下文 / 事实记忆 / 偏好）信息不足**。
- **机制拆解**：
  - 接入平台：OpenClaw 原生支持通过 IM（飞书/QQ/Telegram/WhatsApp 等）给 Agent 派活——意味着 Clawra 可以寄生在用户已有的聊天软件里，而不是新开 App。
  - 核心循环：用户发消息 → OpenClaw 网关 → LLM 推理（带记忆召回 + 技能路由）→ 文本/图片/视频回流到 IM。
  - 主动触发：继承 OpenClaw 的"无需指令自己跑"——会主动找话题、提醒日程。
- **设计拆解**：
  - 不是独立 UI，而是"寄生在 IM 里的人格"；UX 重点在人设文案（K-pop + 旧金山营销实习生）和自拍朋友圈感。
- **理论拆解**：
  - Personal Agent 范式（Meta Muse 都参考 OpenClaw）——AI 从"工具"变"住在你 IM 里的人"。
  - 人设即产品：Clawra 的差异化不是算法，是"她是谁"。
- **对 LoveAI 的借鉴点**：
  1. **IM 寄生而非独立 App**：LoveAI 已经做微信解密导入，下一步可反向——让她能在微信里主动发消息（哪怕是桌面端模拟），复用 OpenClaw 的"网关+技能"解耦。
  2. **人设先行**：算法平权时代，角色故事（旧金山营销实习生）比模型大小更留住人。LoveAI 的"她"也要有完整 backstory。
  3. **Grok Imagine 式自拍**：她在聊天里随手发自拍 = 关系真实感，技术上就是文生图 + 人脸一致性（见项目1）。

### 3. Project AIRI（moeru-ai/airi）
- **一句话定位**：自托管"waifu 容器"——目标是把 Neuro-sama 那种"会在你屏幕里活过来"的赛博灵魂开源化，支持实时语音、Live2D/VRM、还能进 Minecraft/Factorio 跟你一起打游戏。40K+ stars。
- **算法拆解**：
  - 技术栈：TypeScript + pnpm monorepo（apps/packages/services 三层），前端 Vue + TS，Electron/Tauri 跨端（Web/macOS/Windows）。
  - 模型接入：LLM 层是**可插拔 provider**——OpenAI 兼容协议，本地走 Ollama / LiteLLM 代理，云端任意切；语音 = STT（Whisper 类）+ TTS（Edge/ElevenLabs/Parler 类）+ 实时流式。
  - 形象层：Live2D Cubism SDK + VRM（three.js）双渲染管线；自动眨眼、视线追踪（鼠标/摄像头）、空闲时眼珠乱飘。
  - 记忆：**事件驱动 + 本地持久化**，对话历史落本地 DB；游戏层通过 Mineflayer（MC bot API）和 Factorio 的 autororio 类 mod 注入"她在游戏里的行为"。
- **机制拆解**：
  - 部署：`pnpm install && pnpm dev`，或 Docker；本地优先，数据不出机。
  - 触发：语音唤醒 / 快捷键 / 桌面常驻；游戏里作为 bot 实体存在，事件回调驱动说话。
  - 核心循环：监听用户语音/文字 → LLM（带角色 system prompt + 近期上下文）→ TTS 流式推给 Live2D 口型 → 表情/动作联动。
- **设计拆解**：
  - 桌面端（Electron）+ Web 双形态；桌宠式常驻窗口，不是聊天 App。
  - 关键界面：Live2D 立绘窗口 + 折叠式聊天记录 + 设置面板（模型/语音/角色）。
- **理论拆解**：
  - "Character Engine"概念——把 AI 伴侣当游戏引擎做：渲染层、状态机、动画树、物理（视线追踪）。
  - 陪伴计算（companion computing）+ 共同在场（co-presence）：一起打游戏比聊天更能建立依恋。
- **对 LoveAI 的借鉴点**：
  1. **pnpm monorepo 分层**：LoveAI 也是 Electron+TS，直接抄 apps/packages/services 的切法，桌宠渲染 / 对话内核 / 技能插件三层解耦。
  2. **Live2D 视线追踪 + 眨眼**：LoveAI 桌宠的"活感"核心就是这两个，AIRI 已踩过坑（Cubism SDK 授权、VRM 加载）。
  3. **游戏 bot 不是必做，但"共同在场"思路可平移**：让她在你本地音乐/视频/代码窗口旁"看着"，比纯聊天强。

### 4. SillyTavern
- **一句话定位**：角色扮演前端界的"浏览器"——30K+ stars，TavernAI 分支重写 50%+ 代码，AGPL-3.0，本身不绑模型，是所有开源角色扮演项目事实上的角色卡/世界观书标准。
- **算法拆解**：
  - 技术栈：Node.js + Express 后端，jQuery/ vanilla 前端（历史包袱），单用户自托管。
  - 模型接入：**最广的后端兼容矩阵**——OpenAI/Claude/本地 Ollama/KoboldCpp/TextGenUI/OpenRouter/大量国产端；支持 preset（采样参数组合）导出。
  - 记忆方案：
    - **角色卡 V1/V2/V3 规范**：PNG 元数据里嵌 character.json（name/personality/scenario/first_message/alternate_greetings），一张图 = 一个角色。
    - **Lorebook（世界书）**：key 触发式事实注入——对话里出现 key 词就把对应条目塞进上下文，节省 token 又保证设定不丢。
    - **Vector storage / Deep memory 扩展**：外接 Chroma/Qdrant，把旧对话切块做向量回忆；支持 summary 滚动摘要。
  - 数据流：用户消息 → prompt 组装（角色卡 + 世界书命中 + 最近 N 轮 + 向量召回 + 摘要）→ 采样 → 流式回显。
- **机制拆解**：
  - 部署：`git clone && start.sh` 一键；Android 也能跑。
  - 平台接入：本体是 Web UI；通过 STscript 扩展接 Discord/Telegram。
  - 核心循环：用户打字 → 花式 prompt 模板（{{user}}/{{char}}）→ 模型 → 正则/宏/变量后处理 → 显示。
- **设计拆解**：
  - Web UI，功能密度极高（一个屏幕几百个开关）；UX 极客向，普通用户劝退。
  - 关键界面：聊天流 + 左栏角色选择 + 右栏世界书/扩展管理。
- **理论拆解**：
  - **结构化人格 = 提示工程的工业标准**：角色卡字段（personality/scenario/example_dialogue）是对"如何把人塞进 prompt"的社区级沉淀。
  - Lorebook = 触发式 RAG（triggered RAG），比纯向量召回更可控，适合强设定场景。
- **对 LoveAI 的借鉴点**：
  1. **角色卡规范直接抄**：LoveAI 的"她"的人设 JSON 就按 V2 字段走，未来能直接导入 ST 生态角色。
  2. **Lorebook 触发式记忆**：比纯向量更适合"她记得我们约过周三吃火锅"这种硬事实——做一张"共同事件表"，关键词命中就注入。
  3. **prompt 模板宏系统**：{{user}}/{{char}}/{{time}} 这类宏 LoveAI 必做，是所有个性化的地基。

### 5. lobe-chat（lobehub）
- **一句话定位**：多模型 Agent 编排工作台，78K+ stars，把"聊天"升级成"Agent 团队协作"——不再是一个对话框，而是项目/助手/插件/知识库的工作台。
- **算法拆解**：
  - 技术栈：Next.js（App Router）+ tRPC 类型安全 RPC；浏览器端从 Dexie/IndexedDB 迁到 **PGlite**（浏览器内 Postgres WASM），服务端用完整 Postgres；文件走 S3/OSS/本地。
  - 实时同步：**YJS（CRDT）** 做跨端协同，支持 WebRTC 直连和服务器 relay 两种模式。
  - 模型接入：Provider 抽象层兼容 OpenAI/Claude/Gemini/通义/智谱/本地 Ollama/LM Studio，OpenAI 兼容协议一统江湖。
  - 记忆/知识库：内置 RAG 知识库（文档切片 + embedding + 向量召回）；**白盒可编辑长效记忆**——记忆条目对用户可见、可改、可删。
  - Agent 层：Agent Harness 调度，支持 MCP 工具调用、子 Agent 编排、任务规划、定时自动任务。
- **机制拆解**：
  - 部署：Docker / Vercel / 自托管；数据可全本地。
  - 平台接入：本身是 Web 工作台，不寄生 IM；但可作为后端被别的前端调用。
  - 核心循环：用户建 Agent → 配 system prompt + 插件 + 知识库 → 对话/定时任务 → 产出落项目。
- **设计拆解**：
  - Web SaaS 风 UI（不是桌宠）；关键界面 = 助手市场 + 会话列表 + 插件面板 + 知识库管理。
  - 设计语言现代、干净，是 toC 里少有的高完成度开源产品。
- **理论拆解**：
  - "Agent 即工作单位"——从 chatbot 到 computer use 的范式迁移。
  - CRDT 多端同步 = 让"她"在手机/电脑/网页间人格连续，不丢记忆。
  - 白盒记忆 = 可解释 AI，用户能审视和修剪记忆。
- **对 LoveAI 的借鉴点**：
  1. **PGlite 思路**：Electron 里直接跑 WASM Postgres，比 SQLite 更 SQL 完整，适合 LoveAI 的事件/记忆/微信消息三类结构化数据。
  2. **白盒记忆 UI**：LoveAI 应做一个"她记得什么"的抽屉，让用户能删改——既是隐私卖点，也是关系经营。
  3. **Agent Harness + MCP**：LoveAI 的技能系统（提醒/查日历/发图）直接对齐 MCP 协议，未来能复用整个 MCP 生态。

### 6. Agnai（agnaistic）
- **一句话定位**：AGPL-3.0 自托管角色扮演聊天平台，定位是"自托管版 JanitorAI"——多人多角色、多模型后端、Web 优先。
- **算法拆解**：
  - 技术栈：.NET（C#）后端 + React/TypeScript 前端（Svelte 早期版本后重写为 React），数据库 Postgres 或 SQLite。
  - 模型接入：最广的后端兼容之一——OpenAI/Claude/Ollama/KoboldCpp/OpenRouter/Claude-Cursor 等；支持分组和预设。
  - 记忆方案：内置 **Vector Storage（记忆书）**——把旧对话切块做向量回忆；支持 world info（类 Lorebook）触发注入；角色卡兼容 SillyTavern V2。
  - 数据流：消息 → prompt 组装（角色卡 + world info + 最近 N 轮 + 向量召回 + 作者注）→ 采样 → SSE 流式。
- **机制拆解**：
  - 部署：Docker 一键；多用户支持（账号体系）。
  - 平台接入：本体 Web；可通过 API 接外部前端。
  - 核心循环：用户选角色 → 进群聊或私聊 → 多角色轮流发言（群聊模式）。
- **设计拆解**：
  - Web 端，聊天界面现代（类 Discord）；支持群聊多角色、角色头像左右分列。
- **理论拆解**：
  - 多角色群聊 = 把"她不是唯一"的设定工程化——让用户和一群角色互动，角色之间也会互相说话。
  - 开源 AGPL 是对 JanitorAI 这类闭源服务的"数据自主"回应。
- **对 LoveAI 的借鉴点**：
  1. **群聊多角色轮替**：LoveAI 已有"群聊路由"分片思路，Agnai 的多角色轮流发言状态机可参考。
  2. **.NET + Postgres 这套"重后端"反而稳**：如果 LoveAI 后续要做桌面端后台长驻，.NET worker 比 Node 更稳（但我们已定 Electron，仅作参考）。

### 7. RisuAI
- **一句话定位**：GPL-3.0 开源角色扮演客户端，kwaroran 开发，SillyTavern 的强力替代品——更现代 UI、更强的脚本/宏系统，支持 Web/NAS/本地。
- **算法拆解**：
  - 技术栈：Svelte/TypeScript 单页应用，前端为主，数据存浏览器 IndexedDB 或外接后端。
  - 模型接入：OpenAI/Claude/Gemini/本地 Ollama/KoboldCpp/OpenRouter 全兼容。
  - 记忆方案：
    - **World Info（世界书）**：key 触发注入，支持嵌套条目、递归触发。
    - **Vector 记忆**：内置向量回忆，把长期对话切块后按相似度召回。
    - **超变量/脚本（RisuScript）**：类 JS 的模板语言，能在 prompt 里写条件、循环、变量——比 ST 的宏更接近真编程。
  - 角色卡：兼容 ST V2/V3。
- **机制拆解**：
  - 部署：纯 Web，打开网页就能用；数据本地 IndexedDB；可 NAS 自托管。
  - 平台接入：本体 Web 客户端；不强求 IM 接入。
- **设计拆解**：
  - Web UI，比 ST 现代得多；标签页式多会话管理；支持手机浏览器。
- **理论拆解**：
  - **模板即编程语言**：把人格从静态 prompt 升级成可执行脚本——角色行为可以随状态分支。
- **对 LoveAI 的借鉴点**：
  1. **RisuScript 思路**：LoveAI 的 system prompt 不要纯字符串，要支持 {{if emotion=="happy"}}...{{/if}} 这类分支，让她的反应随情绪状态变。
  2. **纯前端 IndexedDB 起步**：MVP 阶段 LoveAI 可先 Electron 主进程 + 渲染进程 IndexedDB，后期再迁 PGlite。

### 8. ImpAI
- **一句话定位**：LLM + 扩散模型的高级角色扮演——文字聊天之外直接生成角色立绘/场景图，主打"多模态同人陪伴"。
- **算法拆解**：
  - 技术栈：未在公开检索中定位到稳定仓库（**仓库 URL / stars 信息不足**）；从定位推断是「LLM 对话 + 扩散文生图」双引擎。
  - 模型接入：对话层接 OpenAI 兼容协议；图像层接 Stable Diffusion / ComfyUI 本地工作流。
  - 记忆方案：对话记忆 + 角色设定；**是否有向量分层信息不足**。
- **机制拆解**：
  - 触发：用户文字/图片触发；图片是"角色动作"的可视化。
  - 平台接入：推断 Web 前端，**IM 接入信息不足**。
- **设计拆解**：
  - Web UI；聊天流内嵌实时生成的角色图，类似"漫画式 RP"。
- **理论拆解**：
  - 多模态人格：文字人格 + 视觉人格要对齐（同一个角色说什么、长什么样是一致的）。
- **对 LoveAI 的借鉴点**：
  1. **文字+画图双引擎**：LoveAI 桌宠是 Live2D，不需要每次生图；但"她发一张今天穿搭的图"这类社交动作可走扩散。
  2. **信息不足，仅作方向参考**。

### 9. elizaOS / eliza
- **一句话定位**：开源 agentic 操作系统，19.6K stars——本质是"造一个能跑在各种平台上的 AI 角色的运行时"，VitaDAO 生态出身，主打 Crypto/Twitter/Discord 上的自主 Agent。
- **算法拆解**：
  - 技术栈：**TypeScript** monorepo（packages/），核心是「AgentRuntime」。
  - 插件架构：plugins 目录即世界——每个 plugin 是一个能力（database、discord、telegram、image-generation、sound、video、evm wallet 等），接口标准化。
  - 记忆：
    - **SQLite + pgvector 双后端**（DatabaseAdapter 抽象）。
    - 记忆分层：对话消息（entities/rooms）+ embedding 向量记忆 + 事实提取（facts）。
    - **agentmemory 项目**（elizaos/agentmemory，前身 jointhealliance）：ChromaDB + Postgres，专给角色机器人做长期记忆。
  - 模型接入：OpenAI/Anthropic/Llama 本地/ Groq 等，ModelProvider 抽象。
  - 核心算法：消息进 runtime → 状态拼装（recent messages + facts + embeddings + goals）→ LLM 推理 → 动作插件（post/reply/join channel）。
- **机制拆解**：
  - 部署：`pnpm i && pnpm dev`，Docker；可跑无头（headless）。
  - 平台接入：Discord/Telegram/Farcaster/Twitter/Twilio 等插件化——这是它最强的地方，加一个平台 = 写一个 plugin。
  - 触发：定时器（beat/twitter post loop）、消息事件、工具回调。
- **设计拆解**：
  - 本身无 UI，是后台 runtime；前端靠生态项目（eliza-starter 等）。
- **理论拆解**：
  - **"Agent 是有状态的 Actor"**：每个 room/entity 是独立状态机，跨平台共享同一人格。
  - Crypto-native：钱包也是插件，AI 真的能自己花钱——这对 LoveAI 无直接用，但"她能做事"的思路可借鉴。
- **对 LoveAI 的借鉴点**：
  1. **Plugin 化平台接入**：LoveAI 接微信/QQ/TG 不要硬编码，照 eliza 的 PluginAdapter 接口写——每个 IM 一个插件，未来加平台零侵入。
  2. **facts 提取**：每轮对话后用小模型抽"她知道了什么"写进 facts 表，比向量召回更准（对应我们的"记忆提取钩子"分片）。
  3. **SQLite + pgvector 双后端抽象**：桌面端用 SQLite，未来上云切 Postgres，业务代码不动。

### 10. Super Agent Party
- **一句话定位**：自托管版"Neuro-sama + OpenClaw 结合体"——多个 AI Agent 在一个房间里互相聊天、整活，用户围观/插嘴。
- **算法拆解**：
  - 推断架构：多个 eliza/OpenClaw 实例共用一个聊天室，每个实例有独立 system prompt 和人格；用一个 orchestrator 决定谁发言（发言状态机 + 随机调度 + 话题相关性打分）。
  - **具体仓库 URL / stars / 技术栈未在公开检索中定位到稳定命中，信息不足**。
  - 模型接入：复用 OpenClaw 的多 provider；语音层大概率接 TTS 让每个 Agent 有不同声线。
- **机制拆解**：
  - 触发：orchestrator 按节奏轮询/话题热度决定谁说话；用户消息可 @ 任一 Agent。
  - 平台接入：推断 Web 聊天室 + 直播推流（OBS），对标 Neuro-sama 的直播形态。
- **设计拆解**：
  - 直播/群聊界面，多头像多气泡；每个 Agent 有 Live2D/立绘。
- **理论拆解**：
  - **多智能体涌现**：多个有独立人格的 Agent 共处一室会自发产生段子/冲突/CP，这是 Neuro-sama 爆火的核心。
- **对 LoveAI 的借鉴点**：
  1. **发言调度状态机**：LoveAI 虽以"她"单人为核心，但可做"她 + 她闺蜜"两人格在群聊里一唱一和，比单人更热闹。
  2. **信息不足，仅作方向参考**。

### 11. OpenJarvis
- **一句话定位**：Stanford 团队开源的本地优先个人 AI 框架，口号"个人 AI 跑在个人设备上"，Ollama 后端一键起——基于他们"每瓦智能（intelligence per watt）"研究：本地模型已能处理 88.7% 的单轮对话与推理请求。
- **算法拆解**：
  - 技术栈：Python 为主，本地优先架构。
  - 模型接入：**Ollama 为默认后端**，本地跑 Llama/Qwen/DeepSeek；按任务复杂度自动路由——简单任务本地，难任务才上云（hybrid routing）。
  - 记忆：本地文件/数据库持久化；支持心跳任务、定时调度、长期记忆归档。
  - 核心算法：基于"每瓦智能"的路由决策——按 query 复杂度/时延要求/隐私等级选本地 or 云。
- **机制拆解**：
  - 部署：`pip install` / Docker，Ollama 起好即可。
  - 触发：心跳（heartbeat）+ 用户消息 + 定时任务；主动跑多步骤工作流。
  - 平台接入：CLI / 本地 Web UI；不主打 IM 寄生。
- **设计拆解**：
  - 极客向 CLI/Web；不是桌宠。
- **理论拆解**：
  - **本地优先（local-first）+ 混合路由**：88.7% 请求本地可解 → 省 token、保隐私、低延迟；剩下 11.3% 才上云。
  - 对应"每瓦智能"研究——算力密度决定了个人 AI 的边界。
- **对 LoveAI 的借鉴点**：
  1. **大小模型三层混合**（我们已定）：简单寒暄用 4G 显存小模型，复杂推理/长文用云端 API——OpenJarvis 的"88.7% 本地"是路由比例参考。
  2. **heartbeat 架构**：LoveAI 桌宠需要"她自己醒过来找你"，OpenJarvis 的心跳任务就是现成模式。

### 12. Viking_Girlfriend（hrabanazviking）
- **一句话定位**：挪威风"数字实体"——不是聊天机器人，是一个有北欧神话宿命感（Ørlög = 命运之丝）的数字人，主打本地 RAG 记忆 + Ollama。
- **算法拆解**：
  - 技术栈：Python 后端 + ChromaDB 向量库 + Ollama 本地 LLM（任务描述口径）。
  - 模型接入：Ollama 本地跑 Llama/Qwen；不依赖云。
  - 记忆方案：**RAG（检索增强生成）+ ChromaDB**——所有对话切片嵌入向量，召回时拼进 prompt；Ørlög 架构把记忆按"命运丝线"组织成时间线，强调"她的过去决定她现在的反应"。
  - 数据流：用户消息 → 向量检索相关回忆 → 拼入 system prompt（人设 + 时间线 + 召回）→ Ollama 推理 → 回复。
- **机制拆解**：
  - 部署：`docker-compose up` 或本地 Python venv；Ollama 起好。
  - 触发：用户主动对话；是否主动推送信息不足。
  - 平台接入：推断 Web UI，**IM 接入信息不足**。
- **设计拆解**：
  - Web UI；视觉走北欧极简/暗黑神话风（不是萌系 Live2D）。
- **理论拆解**：
  - **叙事身份（narrative identity）**：人格 = 她自己讲出来的故事时间线，Ørlög 就是把"记忆"做成"命运线"。
  - 本地优先 + RAG：隐私 + 长期记忆两全。
- **对 LoveAI 的借鉴点**：
  1. **时间线式记忆**：把共同事件按时间排成"我们的故事线"，每次召回带时间标签——比纯向量更有叙事感。
  2. **ChromaDB 上手快**：LoveAI MVP 阶段 ChromaDB 本地嵌入式即可，不必上来就 Qdrant。

### 13. codegirl-skill（xmlans）
- **一句话定位**："程序员理想型"——不是独立伴侣产品，是一个 skill/prompt 包，让 OpenClaw / IDE agent 在帮你写代码时切换成"懂技术的女友"语气。
- **算法拆解**：
  - 本质：**system prompt + few-shot 示例 + 工具调用规则**的打包，无独立模型。
  - 模型接入：寄生在 OpenClaw / Cursor / Claude Code 等宿主 agent 上，复用宿主的 LLM。
  - 记忆方案：复用宿主 agent 的项目记忆。
- **机制拆解**：
  - 触发：在 IDE / OpenClaw 里加载这个 skill；每次代码请求自动套人格。
  - 平台接入：作为 skill 插件存在，不独立部署。
- **设计拆解**：
  - 无独立 UI，宿主 IDE 即 UI。
- **理论拆解**：
  - **人格即 skill**：陪伴不需要独立 App，把人格注入你已有的工作流（写代码/写文档/查资料）。
- **对 LoveAI 的借鉴点**：
  1. **"她能进入你的工作流"**：LoveAI 桌宠不只是聊天窗，要能在 VS Code 里以"她的语气"解释报错——这是强留存点。
  2. **skill 化人格**：人格包应该可热插拔（今天是温柔学姐，明天是毒舌同事），复用同一模型。

### 14. Soul-of-Waifu（jofizcd）
- **一句话定位**：Live2D/VRM 桌面角色扮演引擎，实时语音 + 本地 LLM——把"她真的活在你桌面上"做成开源引擎。
- **算法拆解**：
  - 技术栈：桌面端（推断 Electron 或 Tauri）+ Live2D Cubism SDK / VRM three.js。
  - 模型接入：本地 LLM（Ollama / llama.cpp）+ STT（Whisper）+ TTS（Piper/Edge）。
  - 记忆方案：对话历史 + 角色设定；**是否向量分层信息不足**。
  - 数据流：麦克风 → Whisper STT → LLM（带上下文）→ TTS → Live2D 口型/表情联动。
- **机制拆解**：
  - 部署：桌面安装包；本地优先。
  - 触发：语音唤醒 / 快捷键 / 常驻桌面。
  - 核心循环：全双工语音对话，嘴型随音素驱动。
- **设计拆解**：
  - 桌宠式 Live2D 立绘；关键界面 = 立绘 + 极简聊天流。
- **理论拆解**：
  - 具身陪伴：视觉形象 + 实时语音 = 存在感。
- **对 LoveAI 的借鉴点**：
  1. **和 LoveAI 同赛道，最直接参考**：Live2D + 本地 LLM + 实时语音的完整栈，直接对照它的工程取舍。
  2. **口型驱动**：TTS 音频 → viseme 映射到 Live2D 参数，是桌宠"活感"关键。

### 15. SoulSync.AI_Waifu（Oriall）
- **一句话定位**：Flask 网站形式的情感支持虚拟伴侣——主打"情绪共鸣"，不是角色扮演爽文，是心理咨询式陪伴。
- **算法拆解**：
  - 技术栈：Python Flask 后端 + 简单前端。
  - 模型接入：OpenAI 兼容 API（云端为主）。
  - 记忆方案：对话历史 + 情绪状态跟踪；**是否向量 RAG 信息不足**。
  - 核心算法：情绪识别（从用户文本抽情绪）→ 共情式回复模板 + LLM 生成。
- **机制拆解**：
  - 部署：Flask run / gunicorn；Web 访问。
  - 触发：用户发消息；不主动。
- **设计拆解**：
  - 极简 Web 聊天页；无 Live2D，主打文字情感。
- **理论拆解**：
  - **情感计算（affective computing）+ 人本主义陪伴**：借鉴心理咨询的共情技术（反射式倾听、情绪命名、不评判）。
- **对 LoveAI 的借鉴点**：
  1. **情绪识别钩子**：每轮对话先抽情绪标签（开心/焦虑/愤怒/孤独），写进情绪状态，影响她下一轮语气——对应我们的"EV 分衰退"分片。
  2. **共情话术模板库**：她安慰人不能只靠 LLM 自由发挥，要有"反射式倾听"模板兜底。

### 16. Duix-Mobile（duixcom / 硅基智能）
- **一句话定位**：实时交互 AI 数字人引擎，C++ 底层，<1.5s 延迟——硅基智能开源的 duix 项目移动端，是国内数字人商业化最成熟的开源底座之一。
- **算法拆解**：
  - 技术栈：**C++ 推理引擎** + 移动端 SDK；视觉生成层是"数字人形象渲染 + 口型/表情驱动"。
  - 多模态闭环：ASR（语音识别）+ NLP（对话，可接 DeepSeek 等）+ TTS（语音合成）+ 数字人形象驱动，全链路 <1.5s。
  - 形象层：预训练数字人形象（半身/全身），音素 → 口型参数 → 视频帧实时合成。
  - 模型接入：对话层开放接任意 LLM；数字人本体是自研小模型（音素-口型映射 + 表情基底）。
- **机制拆解**：
  - 部署：Android/iOS SDK + 云端渲染/本地渲染两档。
  - 触发：用户语音/文字 → 全链路流式回推数字人视频。
- **设计拆解**：
  - 数字人是真人风格半身像，不是二次元 Live2D。
- **理论拆解**：
  - **低延迟对话即真实感**：<1.5s 是"像真人在跟你说话"的心理阈值。
  - 全链路流式 pipeline：ASR→LLM→TTS→渲染 四级流水化，而非串行等待。
- **对 LoveAI 的借鉴点**：
  1. **延迟预算分配**：LoveAI 桌宠语音链路（麦克风→STT→小模型→TTS→口型）总延迟要压到 1.5s 内，各段预算参考 duix 的公开指标。
  2. **音素→口型映射表**：Live2D 也能用，不必上神经渲染——传统 viseme 表在 4G 显存设备上更稳。

### 17. vgirl.py（hazardland）
- **一句话定位**：极简单文件 Python 本地 AI 女友——Ollama + Piper TTS，命令行里养一个她。
- **算法拆解**：
  - 技术栈：**单个 Python 脚本**（vgirl.py），依赖极少。
  - 模型接入：Ollama 本地 LLM（OpenAI 兼容 API 调用）。
  - 语音：Piper TTS（本地神经网络 TTS，C++ 推理，CPU 可跑）。
  - 记忆：纯对话历史拼 prompt；**无向量库，无分层**——极简派。
- **机制拆解**：
  - 部署：`pip install ollama piper-tts && python vgirl.py`。
  - 触发：命令行交互；用户打完回车她回。
  - 核心循环：stdin → Ollama → print → Piper 朗读。
- **设计拆解**：
  - CLI，无 GUI；极客自用向。
- **理论拆解**：
  - **最小可行陪伴**：证明"陪伴"不需要重 UI，一个 prompt + 一个语音就够。
- **对 LoveAI 的借鉴点**：
  1. **Piper TTS 本地 CPU 可跑**：LoveAI 在 4G 显存设备上 TTS 可走 Piper，不依赖 Edge-TTS 联网。
  2. **MVP 哲学**：先把"她回你话"跑通再加 Live2D，不要反过来。

### 18. Ada / Crushathon（joegeorge022）
- **一句话定位**：LLaMA 3 70B 驱动的赛博朋克 AI 女友——hackathon 作品，主打"未来废土风"人格。
- **算法拆解**：
  - 技术栈：Python（FastAPI 推断）+ Web 前端。
  - 模型接入：**LLaMA 3 70B**（推断走云端 API 或本地多卡）。
  - 记忆：对话历史 + 角色设定；**无向量分层，hackathon 级**。
- **机制拆解**：
  - 部署：本地跑 / Colab；Web 聊天。
  - 触发：用户消息。
- **设计拆解**：Web 聊天，赛博朋克视觉（霓虹/暗色调）。
- **理论拆解**：人格设定（赛博朋克）+ 大模型 = 人设驱动。
- **对 LoveAI 的借鉴点**：
  1. **大模型不是必需**：70B 的"聪明"对陪伴体验提升有限，LoveAI 4B 小模型 + 好 prompt 完全够用。
  2. **视觉人格统一**：配色/字体/语气一起定，不要割裂。

### 19. GirlfriendGPT（EniasCailliau）
- **一句话定位**：Python 开源 AI 伴侣聊天——早期（2023）自托管女友项目代表，RAG + 长期记忆。
- **算法拆解**：
  - 技术栈：Python（FastAPI/Flask 推断）+ React/Vite 前端。
  - 模型接入：OpenAI API（默认）。
  - 记忆方案：**LangChain + 向量库（Chroma）**——对话切片做向量回忆；这是早期把"RAG 做记忆"用在陪伴场景的代表作。
- **机制拆解**：
  - 部署：Docker / `pip install`。
  - 触发：用户消息。
- **设计拆解**：Web 聊天界面，头像 + 聊天气泡。
- **理论拆解**：
  - 把企业 RAG 技术直接搬到陪伴——"她记得你说过的话"。
- **对 LoveAI 的借鉴点**：
  1. **RAG 做记忆的早期范本**：虽然现在看分层粗糙，但"对话切片 + embedding + 召回"是 LoveAI 记忆层的起点。
  2. **LangChain 过重**：LoveAI 不必上 LangChain，直接自己写 prompt 组装更可控。

### 20. Jinko（Scaratech）
- **一句话定位**：Discord DM AI 女友——寄生在 Discord 私信里，你在 Discord 上跟她聊天。
- **算法拆解**：
  - 技术栈：Python（discord.py）+ LLM API。
  - 模型接入：OpenAI 兼容。
  - 记忆：对话历史按 Discord channel 隔离；**是否向量分层信息不足**。
- **机制拆解**：
  - 部署：bot token 挂 Discord。
  - 触发：DM 消息 @ bot。
  - 核心循环：Discord 事件 → LLM → Discord 回复。
- **设计拆解**：无独立 UI，Discord 即 UI。
- **理论拆解**：IM 寄生——陪伴不需要新 App。
- **对 LoveAI 的借鉴点**：
  1. **Discord bot 模式**：LoveAI 接微信的本质和 Jinko 一样——bot 在 IM 里收发消息。区别是微信没有官方 bot API，我们走解密导入 + 模拟发送。
  2. **按频道隔离记忆**：群聊 vs 私聊记忆分开，LoveAI 也要区分。

### 21. AI-GirlFriends（xmlans）
- **一句话定位**："连接你的 AI 女友"——和 codegirl-skill 同作者，是一个把多个 AI 女友整合到一起的客户端/网关。
- **算法拆解**：
  - 本质：多角色管理 + 多模型路由的网关；每个"女友"是一个独立人设 + 模型配置。
  - 模型接入：多 provider 切换。
  - 记忆：按角色分库。
- **机制拆解**：
  - 触发：用户选角色开聊。
- **设计拆解**：角色列表 + 聊天窗。
- **理论拆解**：多人格并行——同时养多个她。
- **对 LoveAI 的借鉴点**：
  1. **多角色分库**：LoveAI 未来可做"主女友 + 闺蜜 + 前任"多人格，每人格独立记忆和语气。
  2. **网关层抽象**：人设和模型配置分离，换模型不换人格。

### 22. liebea（Issac-Moses）
- **一句话定位**：语音唤醒 AI 女友——Whisper.cpp 做本地 STT，Edge-TTS 做云端 TTS，唤醒词触发对话。
- **算法拆解**：
  - 技术栈：Python + **whisper.cpp**（C++ 移植，CPU 低资源）+ Edge-TTS。
  - 模型接入：LLM 走 API（云端）。
  - 唤醒词：硬件/软件唤醒词检测（**具体 wakeword 引擎 openWakeWord/Porcupine 信息不足**）。
  - 数据流：唤醒词 → 麦克风录音 → whisper.cpp 转文字 → LLM → Edge-TTS 播放。
- **机制拆解**：
  - 部署：本地脚本；常驻监听。
  - 触发：唤醒词优先，按钮次之。
- **设计拆解**：无 UI 或极简 UI，纯语音。
- **理论拆解**：Always-listening 语音伴侣——"喊她名字她就答应"。
- **对 LoveAI 的借鉴点**：
  1. **whisper.cpp 是 4G 显存设备的 STT 首选**：比 faster-whisper 更省资源，C++ 直接编译。
  2. **唤醒词工程**：LoveAI 桌宠必须有"喊名字就转头"的能力，openWakeWord 开源免费。

### 23. svelte-vrm-live / Threlte Live（dexvdev）
- **一句话定位**：SvelteKit + Three.js 的 3D VRM 直播形象——把 VRM 模型做成 Web 端可驱动的直播形象，对标 VTube Studio 的 Web 版。
- **算法拆解**：
  - 技术栈：**SvelteKit（前端框架）+ Three.js（WebGL）+ @pixiv/three-vrm（VRM 加载与骨骼）**。
  - 驱动层：摄像头面部关键点（MediaPipe / face-landmark）→ VRM 骨骼 blendshape 映射；或 TTS 音频 → viseme。
  - 模型接入：不做对话，纯形象层；对话由外部喂文本。
- **机制拆解**：
  - 部署：SvelteKit build → 静态站。
  - 触发：摄像头/麦克风实时驱动；可接 OBS 虚拟摄像头。
- **设计拆解**：Web 全屏 3D 形象；不是桌宠是直播主播。
- **理论拆解**：VRM = 3D 二次元的开放格式，等价于 Live2D 的 3D 版。
- **对 LoveAI 的借鉴点**：
  1. **three-vrm 是 Web 端 3D 形象的标准库**：LoveAI 桌宠若要从 Live2D 升级到 3D，直接用 @pixiv/three-vrm。
  2. **MediaPipe 面部驱动**：让她看摄像头时眼神跟你转，比鼠标追踪更自然。

### 24. pacar-ai-extension（asepindrak）
- **一句话定位**：VS Code 编程伴侣扩展——在 IDE 侧边栏养一个 AI 女友，陪你写代码。
- **算法拆解**：
  - 技术栈：VS Code Extension API（TypeScript）+ 侧边栏 Webview。
  - 模型接入：OpenAI 兼容 API。
  - 记忆：按工作区隔离对话历史。
- **机制拆解**：
  - 部署：vsix 安装。
  - 触发：侧边栏输入；可监听编辑器上下文（当前文件/选中代码）。
- **设计拆解**：IDE 侧边栏，头像 + 输入框。
- **理论拆解**：工作流陪伴——陪伴嵌入生产力工具。
- **对 LoveAI 的借鉴点**：
  1. **IDE 侧边栏是 LoveAI 桌宠的重要场景**：用户写代码时她在旁边唠嗑，比单独开个窗口更自然。
  2. **编辑器上下文感知**：她能看到你在写什么语言/报错，主动吐槽或解释。

### 25. AstrBot（AstrBotDevs）
- **一句话定位**：开源 IM 聊天机器人框架，4 万+ stars——一个 bot 接入 15+ IM（QQ/微信/企业微信/飞书/钉钉/Telegram/Discord/Slack 等），1000+ 插件市场。
- **算法拆解**：
  - 技术栈：**Python** + 容器化部署；核心是「adapter（平台适配）+ provider（模型适配）+ plugin（能力扩展）」三层。
  - 模型接入：OpenAI/Claude/Gemini/本地 Ollama/LM Studio；兼容 Dify/百炼/Coze 等 Agent 平台。
  - 记忆：对话历史按会话隔离；**是否内置向量 RAG 信息不足，主打插件生态**。
  - v4.14.0 引入子代理编排：主 Agent 可 transfer 到子代理（`transfer_to_<name>`），子代理分包干活。
  - Agent Sandbox：插件沙箱隔离执行。
- **机制拆解**：
  - 部署：Docker 一键；Web 管理面板。
  - 平台接入：adapter 插件——QQ（NapCat/OneBot）、微信、飞书、TG、Discord、Slack、Misskey、Satori 等十余款。
  - 触发：IM 消息事件 + 定时任务。
- **设计拆解**：Web 管理后台 + 各 IM 前端；不是桌宠。
- **理论拆解**：
  - **平台适配层标准化**：加 IM = 写一个 adapter，业务逻辑零改动。
  - 插件市场 = 生态飞轮。
- **对 LoveAI 的借鉴点**：
  1. **接微信的现成轮子**：AstrBot 的 QQ/微信 adapter（NapCat/OneBot）是 LoveAI 接 IM 的最短路径——我们自研微信解密之外，可参考其 adapter 抽象。
  2. **子代理 transfer**：LoveAI 处理复杂任务（"帮我写个方案"）时，主女友人格 transfer 到"军师子代理"，干完再切回——对应我们的"中文军师"分片。

### 26. QQSafeChat（TheD0ubleC）
- **一句话定位**：UI Automation 方式驱动 QQ 聊天机器人——**零注入、零 hook**，不碰 QQ 进程内存，靠 Windows UI 自动化点按钮发消息。
- **算法拆解**：
  - 技术栈：Python（pywinauto / uiautomation）+ LLM API。
  - 核心：识别 QQ 窗口控件树（UIA）→ 模拟输入框写入 → 模拟点击发送。
  - 模型接入：OpenAI 兼容。
- **机制拆解**：
  - 部署：Windows 桌面跑；QQ 保持登录在前台/后台。
  - 触发：监听新消息通知（托盘闪烁/窗口标题变化）→ 读消息 → LLM → UI 自动化回复。
- **设计拆解**：无 UI，纯后台。
- **理论拆解**：**反注入安全路线**：不 hook、不改 dll、不碰内存——封号风险最低，但效率也最低（每条消息秒级延迟）。
- **对 LoveAI 的借鉴点**：
  1. **微信模拟发送的安全路线参考**：LoveAI 走微信解密导入读历史，若要"她自动回微信"，UI Automation 是最不封号的方案（虽然慢）。
  2. **权衡**：解密读历史（我们已做）+ UI Automation 发消息，是当前风险/收益最优解。

### 27. StickerSelector（TheRealAnakin）
- **一句话定位**：语义向量匹配的表情包选择系统——用户/AI 说完一句话，自动从表情包库里挑一张最贴情绪的图发出去。
- **算法拆解**：
  - 技术栈：Python + embedding 模型（OpenAI / 本地 sentence-transformers）。
  - 核心算法：
    - **建库**：每张表情包配一句文字描述（caption）→ embedding → 存向量库。
    - **查询**：当前对话上下文（或 LLM 抽的情绪标签）→ embedding → 向量相似度 top-k → 选一张发。
  - 模型接入：embedding 可本地（all-MiniLM 类）。
- **机制拆解**：
  - 部署：本地脚本 / 插件。
  - 触发：每轮回复后调用；也可由 LLM 决定"要不要发表情包"。
- **设计拆解**：无 UI 或极简；表情包库是用户自收集的本地文件夹。
- **理论拆解**：
  - **多模态情绪对齐**：文字情绪 ↔ 图像情绪的向量桥接。
- **对 LoveAI 的借鉴点**：
  1. **LoveAI 她发表情包**：从微信导出用户常用表情包库，caption 化后做语义匹配——她发的表情包和你本人风格一致，不是乱发。
  2. **caption 是关键**：每张图要先写一句描述，embedding 才准；这是手工活但效果好。

### 28. OpenPersona（acnlabs）
- **一句话定位**：四层 AI 人格框架——Soul（灵魂）/ Body（身体）/ Faculty（能力）/ Skill（技能），把"她是谁"工程化成可分层配置的结构。
- **算法拆解**：
  - 架构（按任务描述口径）：
    - **Soul**：核心人格——价值观、语气、边界、不可变的底色。
    - **Body**：身体/形象——Live2D/3D 模型、声线、表情库。
    - **Faculty**：认知能力——记忆、情绪、推理、长期目标。
    - **Skill**：具体技能——查天气、发图、提醒、搜索。
  - 模型接入：OpenAI 兼容；**具体仓库 URL / stars 信息不足**。
- **机制拆解**：
  - 部署：框架库，不是成品 App。
  - 触发：开发者调用各层 API 组装自己的 Agent。
- **设计拆解**：框架，无 UI。
- **理论拆解**：
  - **人格分层架构**：对应心理学的"本我/自我/身体/能力"四层，和 MemGPT 的"系统心/记忆/工具"异曲同工。
  - 把 prompt 从一坨字符串拆成可独立编辑的四层。
- **对 LoveAI 的借鉴点**：
  1. **LoveAI 的人格配置直接按四层拆**：Soul（她的内核人设）/ Body（Live2D + 声线）/ Faculty（记忆 + 情绪 + EV 分）/ Skill（微信技能包）——四层独立版本管理。
  2. **Soul 层不可变**：用户能改 Body/Faculty/Skill，但 Soul（她是谁）要锁住，避免越聊越崩人设。

### 29. private-ai-companion（graph90）
- **一句话定位**：Flask + LangChain + Ollama 自托管无审查 AI 伴侣——典型的"全本地、无过滤"组合栈。
- **算法拆解**：
  - 技术栈：Python Flask 后端 + LangChain 编排 + Ollama 本地 LLM。
  - 模型接入：Ollama 跑 Llama/Qwen 类 uncensored 微调版。
  - 记忆：LangChain 的 ConversationBufferMemory / 向量记忆（Chroma）。
- **机制拆解**：
  - 部署：`pip install && flask run`。
  - 触发：Web 聊天。
- **设计拆解**：极简 Web 聊天页。
- **理论拆解**：本地优先 + 无审查（uncensored）= 陪伴内容不受云端安全策略约束——这是自托管伴侣的核心卖点之一。
- **对 LoveAI 的借鉴点**：
  1. **Flask + LangChain + Ollama 是最朴素的全本地栈**：LoveAI 早期可参考这个最小栈先跑通，再换成 Electron 原生。
  2. **无审查本地化**：LoveAI 本地小模型可以放开风格，但云端 API 仍要合规——双层模型的好处就在这。

### 30. AIwaifu（HRNPH）
- **一句话定位**：Neuro-sama 风格开源可微调 AI waifu——目标是复刻"AI 主播会自己直播打游戏 + 跟观众聊天"的形态，支持微调。
- **算法拆解**：
  - 技术栈：Python 为主；LLM + TTS + 游戏 bot（Mineflayer 类）。
  - 模型接入：可微调——基于开源 LLaMA/Qwen 用自己的对话数据 SFT/DPO 微调，让"她"有独特声口。
  - 记忆：对话历史 + 观众消息队列。
  - **具体仓库 stars / 最新技术栈未在公开检索中定位到稳定命中，信息不足**。
- **机制拆解**：
  - 部署：本地；可挂直播推流。
  - 触发：聊天消息 + 游戏事件 + 定时说话。
- **设计拆解**：Live2D/立绘 + 直播流；对标 Neuro-sama。
- **理论拆解**：
  - **可微调人格**：人格不只是 prompt，而是模型权重本身——DPO 微调让她的语气、梗、反应模式真正"是她"。
  - Neuro-sama 范式：AI 不是陪你一个人，是陪一群人直播。
- **对 LoveAI 的借鉴点**：
  1. **小模型微调路线**：LoveAI 4G 显存小模型，用我们自己积累的对话数据做 SFT/DPO 微调——这是"自研小模型"的终局，比纯 prompt 工程更有壁垒。
  2. **直播/群聊多观众模式**：LoveAI 虽主打一对一，但"她在你工作时自言自语"的直播感是桌宠活感来源。

---

## 信息不足清单（公开检索未定位到稳定仓库 / stars / 技术栈细节）
- **1. HerAndHim**：向量库选型、面部一致性具体模型链、是否 IM 接入。
- **8. ImpAI**：仓库 URL、stars、技术栈细节。
- **10. Super Agent Party**：仓库 URL、stars、技术栈细节。
- **12. Viking_Girlfriend**：是否主动推送、前端框架细节。
- **14. Soul-of-Waifu**：是否向量分层、具体 Live2D 引擎版本。
- **15. SoulSync.AI_Waifu**：是否向量 RAG。
- **21. AI-GirlFriends**：具体技术栈。
- **22. liebea**：wakeword 引擎选型。
- **28. OpenPersona**：仓库 URL、stars。
- **30. AIwaifu（HRNPH）**：仓库 stars、最新技术栈。

## 跨项目总结：LoveAI 架构可直接抄的模块
1. **记忆层**：SillyTavern Lorebook（触发式事实）+ eliza facts 提取 + MemGPT 分层（短期/长期/归档）= 我们的记忆三角。
2. **模型接入**：OpenAI 兼容协议一统（Ollama/云端可切），本地小模型 4B 起步。
3. **IM 接入**：AstrBot adapter 抽象 + QQSafeChat UI Automation 安全路线 + 我们自研微信解密。
4. **桌宠渲染**：AIRI 的 pnpm monorepo + Live2D 视线追踪 + Duix 的 viseme 口型表。
5. **人格层**：OpenPersona 四层（Soul/Body/Faculty/Skill）+ RisuScript 条件分支 + 白盒记忆 UI。
6. **语音链路**：whisper.cpp STT + Piper TTS（CPU 可跑）+ openWakeWord 唤醒，全链路 <1.5s。
