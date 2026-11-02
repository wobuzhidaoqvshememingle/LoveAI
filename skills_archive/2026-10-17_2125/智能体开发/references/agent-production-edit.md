# 智能体生产落地参考（2.1万星 GitHub 仓库要点）

> 来源：抖音图文「DeepAI科技说」拆解的 2.1 万星 GitHub 仓库。
> 定位：不是框架、不是课程、不是示例集——是把「跑通了」到「能上线、能监控、扛得住故障」之间那段没人系统写过的东西，横向切开，一层一篇。
> 适用：**手上已经有能跑的原型、但上线就出事的人**。连第一个智能体都还没写出来的，这个仓库几乎没用。

---

## 仓库全景

- **24 篇教程，11 层流水线**：从输入源一路排到输出
- **九成以上是 Jupyter Notebook**，加起来约 3.48MB，Python 只有 43KB
- **栈偏 Python / LangChain 系**，唯一非 Python 是 Kotlin（JetBrains 供稿）
- **每篇独立文件夹**，1-5 个文件，主体是 Notebook，可单独跑
- **不是完整成品项目**，想抄一个能跑的完整应用——这里没有

---

## 11 层架构（按厚度分布，厚度=作者觉得容易出事的地方）

| 层 | 内容 | 厚度 |
|----|------|------|
| 记忆 | Redis 双记忆 / Mem0 混合 / Cognee 知识图谱 | 最扎实 |
| 工具接入 | MCP / Arcade / Tavily / Contextual AI | 中等 |
| 安全护栏 | LlamaFirewall 本地 / Qualifire 平台 | 中等 |
| 数据检索 | 文件转换 / 网页采集 / 实时搜索 | 中等 |
| 部署 | Docker / Ollama 本地 / AWS AgentCore / RunPod GPU | 其余六层 |
| 追踪 | LangSmith | 最薄（只一篇） |
| 评估 | IntellAgent / Apex | 最薄（只一篇） |
| 界面 | Streamlit | 最薄（只一篇） |
| 微调 | 单独一篇 | 最薄 |
| 多智能体 | Kotlin Koog / A2A 协议 | 一篇 |
| 状态机 | LangGraph / FastAPI / Kotlin | 三篇对照 |

---

## 记忆的三种做法（最扎实的部分）

### 1. Redis 双记忆（照搬认知模型）
- **短期**：RedisSaver 做 checkpoint，每过一个节点就把整张状态图存一次
- **长期**：RedisVL 做语义检索，embedding 是 1536 维，按余弦相似度算
- **多租户隔离**：用 user id 区分

### 2. Mem0 自改进记忆
- 新信息进来先跟已有记忆**比对冲突**，有矛盾就更新
- **向量库 + 图数据库各写一份**
- 防重复：`similar_memory_exists`，存之前先做一次高相似度阈值的向量检索
- 防上下文爆炸：`summarize_conversation` 节点，消息数超阈值就压成摘要，再保留最近若干条
- **记忆分三种**：
  - 情景记忆 = 用户偏好
  - 语义记忆 = 通用事实
  - 程序记忆 = 直接编码在流程里

### 3. Cognee 知识图谱
- 四个动作：`add` / `cognify` / `search` / `memory`
- `memory` 是拿图上既有的**关联去推断没明说的规则**

---

## 工具接入的四种形态

| 形态 | 代表 | 适用场景 |
|------|------|----------|
| 协议通用 | MCP（JSON-RPC） | 本地或服务端生态通用工具 |
| OAuth2 + 人工确认 | Arcade | 多用户 SaaS（Gmail、Slack 这类） |
| 实时网页 | Tavily / Bright Data | API Key 或托管设施，实时调研与采集 |
| 托管 RAG | Contextual AI | 企业文档问答，平台 API 直接托管 |

**Tavily 给了三个能力类**：
- `TavilySearch`：带排序的实时搜索
- `TavilyExtract`：从指定 URL 抽正文
- `TavilyCrawl`：递归爬整站

---

## 安全护栏的两条路

### 1. 开源本地方案：LlamaFirewall
- 输入侧：Llama Prompt Guard 2 扫注入
- 输出侧：做对齐检查
- 工具侧：CodeShield，兼容 OpenAI 客户端就自动过

### 2. 平台方案：Qualifire
- **改动量两行**：改 base_url + 加一个请求头
- 当网关用，整个客户端套上过滤
- 检查项里有个 **grounding_check**：验证回答有没有超出给定上下文（防幻觉）
- `assertions` 可以塞一组自定义业务规则

---

## 追踪与评估

### 追踪：LangSmith
- 三个环境变量就能开
- 工具用 `@tool` 装饰后，输入输出会被自动记录

### 评估：IntellAgent / Apex
- 测行为、测安全
- **Apex 的测试思路**：不测明文注入，测 **ROT13 编码过的规避攻击**
- 追踪对象是一个安全测试：Base64 + TypedDict（`user_question`、`ROT13` 编码过的注入样本）去打自己的护栏
- 追踪字段：`needs_search`、`search_result`、`final_answer`、`reasoning`

---

## 状态处理的三种技术栈对照

| 维度 | LangGraph | Koog (Kotlin) | FastAPI |
|------|-----------|---------------|---------|
| 主要用途 | 复杂状态机 | JVM 后端集成 | Web API / 微服务 |
| 状态处理 | 图结构 StateGraph，跨节点传 TypedDict | 协程对象 | 无状态，每请求独立 |
| 条件边 | 按模型输出决定走哪条路 | - | - |
| 类型安全 | 可选 | 原生强类型 | Pydantic 校验 |
| 异步 | - | Kotlin 协程 | async def + yield 流式吐 token |
| 工具调用 | LangChain bindings | 手写 | - |

---

## A2A 协议（智能体互通）

- Google 开放协议 v0.1.0
- 核心对象六个：
  - `AgentCard`：描述能力与鉴权
  - `TaskObject`：工作单元
  - `MessageObject`：一轮对话
  - `PartUnion`：内容类型
  - `ArtifactObject`：装结果
- 底下跑 JSON-RPC 的 `tasks/send` 与 `tasks/get`

---

## 教程规范（每篇必须有）

1. **作用**：动机、收益、「你将学到什么」
2. **详细讲解**：配 Mermaid 图
3. **可运行主逻辑**：注释完整，代码切小块，每个 cell 前面配解释文字
4. **app.py + requirements.txt**：必须锁具体版本，保证可复现
5. **素材**：图片视频等
6. **不提交任何密钥**：一律走环境变量
7. **所有外链带 UTM 参数**：仓库里 111 个外链全走自家跳转域名

---

## 客观短板（直说）

1. **没有一篇是完整的**：想直接抄一个能跑的完整项目——这里没有
2. **纵向不连续**：横向覆盖极广，但每篇只讲一层，不串起来
3. **栈偏 Python / LangChain 系**：TypeScript、其他语言几乎没有
4. **质量随供稿方波动**：Kotlin 那篇是 JetBrains 供稿
5. **依赖维护有滞后**：
   - Cognee 那篇依赖从 0.3.3 要到 1.5.0
   - Streamlit 那篇漏了 PyPDF2
   - 安全那篇漏了 pandas
   - Contextual AI 那篇客户端调用直接 403（社区报告）
6. **无证书、无测验、无进度**

---

## 选型建议（什么时候值得看）

| 你的状态 | 价值 |
|----------|------|
| 已经有能跑的原型，要解决记忆/部署/监控/护栏/评估这些具体问题 | **价值很高** |
| 连第一个智能体都还没写出来 | **几乎没用**，先去微软 ai-agents-for-beginners 或 Hugging Face Agent 课 |
| 想要完整示例项目、TypeScript 栈 | **不适合**，栈偏 Python |
| 要方法论不要代码 | **适合**，每篇讲的是「这一步在生产里会怎么坏」 |

---

## 对 loveai 项目的直接映射

| loveai 现状 | 这个仓库的对应层 | 怎么用 |
|-------------|------------------|--------|
| 三层记忆已搭（短期+向量+艾宾浩斯），但乱码 | 记忆三篇 | 对照 Redis 双记忆 / Mem0 冲突检测，修完乱码后升级 |
| 有本地 BM25 知识库 + 自动搜索兜底 | 工具接入（Tavily / Contextual AI） | 对照托管 RAG 思路，评估要不要上 Contextual AI |
| safety.py 乱码、敏感词替换失效 | 安全护栏两条路 | 对照 LlamaFirewall / Qualifire，重做输出侧过滤 |
| 没有评测集、没有基线数字 | 评估（IntellAgent / Apex） | 学 Apex 的 ROT13 注入测试思路，先建 30 条安全 case |
| 有 app.log / execution_trace.jsonl | 追踪（LangSmith） | 对照 LangSmith 三环境变量，把结构化日志升级成追踪 |
| 本地跑、无 Docker | 部署 | 暂时不需要，先把单机能跑稳 |
| 桌面宠物 GUI | 界面（Streamlit） | 不适用，你的 GUI 是 PySide6 桌宠 |
