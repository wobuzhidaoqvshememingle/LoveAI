---
name: 写代码
description: "【编程开发+应用构建+安全审计+MCP专业工具集成+防回归一体化】整合代码库分析/方案设计/调试修复/性能优化/应用构建/前端开发/后端开发/单元测试/代码审查/安全审计(六阶段工作流+12攻击域)/逆向工程(加壳解包/热补丁/内存Hook/Frida)/渗透测试(Web漏洞全生命周期/终端红蓝攻防/YARA规则/Sysmon告警)/漏洞挖掘/GitHub管理/Android开发/Docker环境/SQL诊断/ComfyUI工作流/浏览器自动化/代码图/项目认知地图/端到端测试/MCP服务集成(Blender 3D建模/Photoshop/Figma/Notion等专业工具调用)/修改前影响分析与回归测试(防改坏旧功能/防摁住这头跑那头)等全部开发能力。当用户需要分析代码库、设计软件方案、定位修复bug、优化性能、构建全栈应用、写前端/后端/测试代码、做安全审计/找漏洞/渗透测试/软件逆向分析/脱壳/内存Hook、管理GitHub、处理Android构建错误、用AI做3D建模/调用Blender/集成MCP服务、修改代码怕影响旧功能时使用。"
---
> 框架归位：L4·规划执行（主），L5·评判交付（次）——见 全能助手 references/shared/global-framework.md
> 按对象适配 = 横切维度（受众建模→表达适配→目标达成），所有机制默认带适配——见 全能助手 references/shared/audience-adaptation.md

# 写代码 — 编程开发全流程

> 执行本 skill 时，遵守「全能助手·上下文管理规范」（工具输出沙箱化/写脚本代替读文件/状态落盘/不强制输出简短/Token压缩引擎三档分层蒸馏）。
> 哲学底座：遵循「先格物→再致知→后践行→事上练→守良知」——格物致知（深入研究不浅尝辄止）、知行合一（规划执行验证三步）、事上练（做完复盘下次更好）、致良知（有自己的判断不盲从）。

## 架构定位
- **流水线位置**：C（软件开发）中段·实际编码
- **输入**：智能体开发的路线图 + 需求文档/代码库
- **输出**：可运行的代码 + 单元测试 + 安全审计结果
- **架构设计模式：ReAct + Critic-Actor + Reflexion组合**
  - **ReAct模式**：调试修复时用思考→行动→观察→再思考循环，可解释性好，链式推理完整
  - **Critic-Actor模式**：写代码是Actor（执行者），安全审计+代码审查+verifier-hub是Critic（批评家），不合格打回重做
  - **Reflexion模式**：测试失败/审计不过时，自我反思总结经验，重试时避免同样的错误
  - **模式组合**：ReAct写代码 → Critic审查 → 不合格Reflexion反思重试 → 合格交付
- **常见组合模式**：
  - 顺序：智能体开发 → 写代码 → security-audit → 任务执行验收
  - 循环：写代码 → 测试 → 不过关 → 重写 → 直到通过
  - 并行：前端代码 ∥ 后端代码同时写，最后联调
- **失败兜底**：写不出来→拆成更小的步骤一步步来；测试挂了→先复现bug再修；安全审计过不了→先修高危再交
- **安全注意**：执行外部代码必须在沙箱里；不要硬编码密码/密钥；高风险操作（删库/上线）必须人工确认
- **重规划触发**：连续3次测试都挂→换技术方案；需求理解错了→退回智能体开发重新定路线
- **提示词优化**：执行前先把用户的模糊需求优化成结构化任务——明确目标、约束、输出格式；说不清楚的地方先问清楚再干
- **性价比评估**：做决策前先算投入产出比——花多少时间/钱/精力，能换回什么？长期收益还是短期快感？值不值得做？
- **挂载**：涉及重要决策时，调用全能助手「高性价比人生指南」框架做三维评估

## 一、内部开发流水线（不是并列子分类，是前后手）

```
[读懂代码]    [定方案]      [写代码]      [修bug]      [调优]       [安全审计]     [环境工具]
代码分析  →  方案设计  →  应用构建/代码开发 → 调试修复 → 性能优化 → security-audit → 环境工具(贯穿全程)
```

| 工位 | 什么时候到这步 | 干什么 | 前一站 | 后一站 |
|------|--------------|--------|--------|--------|
| **代码分析** | 接到需求第一步 | 读代码库/追调用链/理数据流/搞懂架构 | 用户需求/现有代码 | 方案设计 |
| **方案设计** | 代码看懂了 | 定接口/选技术栈/写迁移方案/定灰度回滚（选型前先用「第一性原理」拆需求和约束：问题本质要求什么、哪些是伪约束，不跟风热门框架） | 代码分析 | 应用构建 |
| **应用构建/代码开发** | 方案定了 | 写前端/写后端/写单元测试 | 方案设计 | 调试修复 |
| **调试修复** | 代码写完跑不通/有bug | 定位报错/修构建失败/修回归 | 代码开发 | 性能优化 |
| **性能优化** | 功能跑通了 | 压延迟/提吞吐/降CPU/省内存/优化启动 | 调试修复 | 安全审计 |
| **安全审计** | 性能达标了准备上线 | security-audit六阶段：侦察→狩猎→验证→报告 | 性能优化 | 任务执行(验收) |
| **环境工具** | 贯穿全程 | GitHub管理/Android构建/Docker/SQL/ComfyUI | 任何工位 | 任何工位 |

**反向边界**：
- 没读懂代码不要上来就写（先代码分析）
- 方案没定不要开写（先方案设计）
- 功能没跑通不要优化性能（先调试修复）
- security-audit没过不要交任务执行验收
- 环境工具是基础设施，不产出业务代码

**编码纪律四原则（Karpathy 规则·社区整理，2026-10-13 落库）**：写代码前先过四条纪律，治 AI 编码常犯毛病（臆断/过度工程/越界改动/目标模糊）——①**先想后写**（Think Before Coding）：动手前先暴露假设与权衡，把思路讲清楚再写；②**最小可用**（Simplicity First）：只写最小可用代码，不写投机抽象、不预构未来需求；③**外科手术式修改**（Surgical Changes）：只改被要求的地方，不顺手重构、不越界改动；④**目标驱动**（Goal-Driven Execution）：先定义成功标准，再循环验证直到达标。出处=社区整理（multica-ai/andrej-karpathy-skills，219k★，整理者 Jiayuan Chang 依据 Karpathy 在 X 上的 LLM 编码失败观察总结，**非 Karpathy 亲笔**；仓库已停更 2026-04、无许可证——引用名人背书先验真伪，机制本身可迁移）。可迁移：不只写代码，任何“让 AI 干活”场景（改需求/写作/分析）都适用；与 3.6 修改前影响分析互补：四原则=动笔纪律（先想/最小/外科式/目标驱动），影响分析=动手后防改坏。

**额外能力入口**：
- 二进制逆向分析：拿到exe/so等二进制文件，反汇编/反编译，分析逻辑、找漏洞、搞懂别人写的程序怎么跑的

---

## 二、security-audit 深度整合（Cloudflare开源，MIT协议）

> 位置：`references/security-audit/`，入口先读 `references/security-audit/SKILL.md`。把coding agent变成安全审计员，六阶段流程，覆盖OWASP Top 10，12个攻击域，独立对抗验证，误报率极低。

### 2.1 两种运行模式

- **指导模式**：安全问题咨询、单点漏洞排查、方法论问答，只读相关章节即可，不自动跑全流程
- **完整审计模式**：用户明确说"审计/渗透测试/全面安全评审/出报告"时，跑全六阶段，输出 REPORT.md / FINDINGS-DETAIL.md / NEEDS-VALIDATION.md / findings.json

如果请求可能是任一模式，先问一个聚焦问题再创建文件或启动完整流程。

### 2.2 六阶段完整工作流

**Phase 1: Reconnaissance（侦察建图）**
- 映射源代码、信任边界、本地构建路径、伴生域选择、先前证据
- 建立确定性覆盖账本（coverage ledger）
- 读取 `references/security-audit/RECONNAISSANCE.md`

**Phase 2: Coverage-led hunting waves（覆盖导向的漏洞挖掘波次）**
- 按覆盖账本分配独立的hunter agent
- 每个hunter只负责 assigned units，写只到自己的scratch/
- 返回结构化结果（JSON），不写保留产物或编辑目标源码
- 读取 `references/security-audit/HUNTING.md` + `ATTACK-CLASSES.md`

**Phase 3: Candidate validation（候选对抗验证）**
- 合并指纹，每个候选交给全新的source verifier
- 独立验证，不使用hunter的结论
- 读取 `references/security-audit/VALIDATION-AND-REPORTING.md`

**Phase 4: Structured output（结构化输出）**
- 所有最终confirmed/needs_validation/rejected记录写入findings.json
- 用report-schema.json + validate-findings.cjs校验
- 用validate-coverage-ledger.cjs校验覆盖声明

**Phase 5: Independent record verification（独立记录复核）**
- 用全新agent验证最终source声明
- 调和修正或状态变更

**Phase 6: Target-neutral report（目标中立报告）**
- 从最终记录派生REPORT.md / FINDINGS-DETAIL.md / NEEDS-VALIDATION.md
- 不含实时探测指令

### 2.3 五大核心原则（每个候选必须过）

1. **Require a boundary and result（需要边界和结果）**
   - 每个候选必须命名：低信任主体、接受的输入/动作、预期控制、跨越的边界、受影响的主体/资源、具体可观测结果
   - 不把"缺少最佳实践""猜测的部署行为""通用解析器崩溃""自我影响"提升为安全发现

2. **Use bounded local evidence（使用有界的本地证据）**
   - 静态分析建立source路径
   - 沙箱本地测试解决行为（最小函数harness/现有单元测试/小解析器fixture/dummy租户集成测试/本地渲染配置/有界隔离loopback客户端）
   - 停在最小边界结果，不扩展到持久化/故障后/隐藏材料

3. **Respect source visibility（尊重源可见性）**
   - 部署控制、代理行为、provider设置、浏览器header、身份策略、broker ACL、打包、拓扑是真实控制
   - 如果需要但仓库里没有，不假设存在或不存在，用needs_validation标精确缺失事实+安全的owner可观测检查

4. **Separate priority from certainty（分离优先级和确定性）**
   - 只有confirmed记录才给严重程度
   - needs_validation意味着特定的source-grounded边界假设被阻塞，不是低置信度的已确认漏洞，没有严重程度

5. **Recommend the smallest effective source fix（推荐最小有效的源修复）**
   - 识别代码必须强制执行的不变量
   - 在最后一个可信决策点用最窄的source变更强制执行
   - 优先具体的仓库相对变更+回归测试，而非通用加固建议
   - 审计描述修复，不修改目标源码

### 2.4 严重程度分级（只有confirmed才能定级）

| 级别 | 定义 | 典型场景 |
|------|------|---------|
| **critical** | 未认证主体获得代码执行、完整数据存储访问、任意账户接管 | 远程代码执行、全库拖库、账户接管 |
| **high** | 主体完全击败显式安全控制并有真实后果 | 认证绕过、跨租户读写、影响其他用户的存储型XSS、认证后代码执行、未认证远程停止共享服务 |
| **medium** | 真实边界违规但爆炸半径有限、前置条件不常见、后果限于窄资源集 | 有限信息泄露、特定条件下的越权 |
| **low** | 非秘密内部信息泄露、或需要持续努力换取最小收益 | 版本号泄露、内部路径暴露 |
| **informational** | 已确认但影响极小的观察，主要作为更大发现的前置 | 配置建议、最佳实践缺失 |

**high/medium判别法**：演示结果是完全击败了显式控制（high），还是只削弱了它（medium）？说不出具体损害，严重程度就比感觉的低。

### 2.5 证据纪律与沙箱要求

**证据纪律**：
- 只有确认了真实信任边界跨越 + 可观测后果才算confirmed
- 缺部署侧事实就标needs_validation（不给严重等级）
- defense-in-depth缺失不算漏洞
- 不把checklist偏差呈现为漏洞
- 不把意图相同的主体权限或自我影响当作跨边界结果

**沙箱要求（执行目标代码必须满足全部）**：
- 无外网，仅隔离loopback命名空间用于本地客户端/服务器流量
- 空环境，从显式白名单填充安全值，scratch-local HOME/临时目录/缓存
- 只读目标和工具链，目标控制进程只能写在分配的scratch/目录
- 显式低CPU/内存/进程/文件大小/磁盘/墙钟限制
- 做不到就只做静态分析，标needs-validation

### 2.6 运行profiles

| profile | 适用 | 特点 |
|---------|------|------|
| **quick** | 小目标/重跑/快速首扫 | 粗化账本单元，一轮hunter+一轮最终coverage-critic，每个候选一个fresh verifier |
| **standard** | 默认 | 完整工作流 |
| **deep** | 高风险大目标 | 按子系统和生命周期模式拆分账本单元，critic波次跑到干净通过，候选验证和最终记录验证用分开的fresh agent |

profile改变广度和冗余，从不改变证据标准。

### 2.7 12个攻击域（每个都有独立.md狩猎指引）

| 攻击域 | 文件 | 覆盖内容 |
|--------|------|---------|
| **WEB-PROTOCOL-AND-AUTH** | WEB-PROTOCOL-AND-AUTH.md | HTTP请求走私/缓存投毒/认证协议 |
| **CLIENT-SIDE** | CLIENT-SIDE.md | DOM注入/消息信任/UI伪装/原型链污染 |
| **MEMORY-SAFETY-AND-BINARY** | MEMORY-SAFETY-AND-BINARY.md | 内存安全/二进制/内核 |
| **AI-AND-LLM** | AI-AND-LLM.md | 提示注入/Agent工具滥用/输出处理 |
| **SUPPLY-CHAIN-AND-RELEASE** | SUPPLY-CHAIN-AND-RELEASE.md | 依赖投毒/CI/发布签名/更新机制/插件扩展 |
| **CLOUD-AND-DEPLOYMENT** | CLOUD-AND-DEPLOYMENT.md | IAM/IaC/容器/Serverless/入口/运行时配置 |
| **PROTOCOLS-RPC-AND-MESSAGING** | PROTOCOLS-RPC-AND-MESSAGING.md | RPC/序列化/队列/消息总线/Webhook/流协议 |
| **RESOURCE-EXHAUSTION-AND-AVAILABILITY** | RESOURCE-EXHAUSTION-AND-AVAILABILITY.md | 资源耗尽/配额/队列/Worker/运维成本 |
| **DATA-ISOLATION-AND-LIFECYCLE** | DATA-ISOLATION-AND-LIFECYCLE.md | 租户隔离/缓存/搜索/导出/备份/迁移/删除恢复 |
| **DESKTOP-MOBILE-AND-LOCAL-IPC** | DESKTOP-MOBILE-AND-LOCAL-IPC.md | 桌面/移动/Deep Link/WebView/导出组件/守护进程/本地IPC |
| **ATTACK-CLASSES** | ATTACK-CLASSES.md | 核心+泛用+显而易见的攻击模式 |
| **RECONNAISSANCE** | RECONNAISSANCE.md | 侦察建图方法论 |
| **HUNTING** | HUNTING.md | 漏洞挖掘方法论 |
| **VALIDATION-AND-REPORTING** | VALIDATION-AND-REPORTING.md | 验证与报告方法论 |

### 2.8 校验工具（零依赖Node.js）

- `validate-findings.cjs` — Phase 4/5校验findings.json是否符合report-schema.json
- `validate-coverage-ledger.cjs` — Phase 1-5校验覆盖账本

### 2.9 十大反模式（禁止）

1. Checklist偏差呈现为漏洞
2. 没有可达边界违规的纵深防御建议
3. 有界本地证据不足时进行实时或共享环境测试
4. 猜测source中不存在的provider/代理/浏览器/身份/部署行为
5. 把意图相同主体权限或自我影响当作跨边界结果
6. 报告比观察到的效果更强的解析器或运行时效果
7. 输出无法去重或验证的纯散文hunter结果
8. 重复报告同源先前confirmed记录或用它们作为锚定hunt的范例
9. 给needs_validation记录分配严重程度
10. 独立验证前写报告或让散文和JSON不一致

### 2.10 逆向工程与系统底层（扩展模块，借鉴freedom6模块1）

**定位**：二进制分析、软件逆向、内存攻防的知识框架。用于安全研究、漏洞分析、软件兼容性调试、恶意软件分析等合法场景。

#### 工具链速查

| 类别 | 工具 | 用途 |
|------|------|------|
| **反汇编** | IDA Pro、Ghidra、Binary Ninja、radare2 | 静态反汇编、交叉引用、函数识别 |
| **反编译** | Ghidra、IDA Hex-Rays、JADX（Java）、dnSpy（.NET） | 把二进制还原成伪代码 |
| **动态调试** | x64dbg、WinDbg、GDB、LLDB、Frida | 动态跟踪、断点、内存修改 |
| **加壳解包** | UPX、PyInstaller Extractor、Nuitka unpacker | 识别和去除常见壳 |
| **内存Hook** | Frida、Dobby、Substrate、Xposed | 运行时函数Hook、参数篡改 |
| **PE/ELF分析** | pefile、pyelftools、CFF Explorer | 解析文件头、节表、导入导出表 |

#### 核心方法论

**静态分析流程**：
1. 文件类型识别（`file`命令、PEiD、Detect It Easy）
2. 加壳检测与脱壳（先识别壳类型，再用对应工具脱壳）
3. 反汇编+反编译（Ghidra/IDA打开，看函数列表和字符串）
4. 交叉引用分析（谁调用了这个函数、这个字符串在哪里用）
5. 关键函数定位（从字符串、导入表、异常处理反推）

**动态分析流程**：
1. 环境准备（虚拟机/沙箱，快照备份）
2. 断点设置（在关键函数、系统调用处下断）
3. 运行跟踪（单步、步过、记录参数和返回值）
4. 内存分析（dump内存、查找关键数据结构）
5. Hook验证（用Frida Hook函数，验证分析结论）

**常见加壳类型与解包方法**：
- UPX（通用压缩壳，易脱）——`upx -d 文件名`直接脱
- PyInstaller（Python打包）——完整流程：①`pyinstxtractor.py 文件名`解包出`.pyc`文件 ②修复`.pyc`文件头（PyInstaller提取的pyc缺前8字节magic number，需要补上）③用`uncompyle6`/`decompyle3`/`pycdc`反编译成`.py`源码。注意Python 3.9+的pyc反编译工具不全，`pycdc`兼容性最好
- Nuitka（Python编译成C，难逆向）——编译后是原生二进制，需要用Ghidra/IDA逆向，比PyInstaller难一个数量级，但不是不可能。特征：导入了`__nuitka_*`相关函数
- .NET（dnSpy直接反编译）——`dnSpy`/`ILSpy`直接打开就能看到C#源码，几乎无损
- Native PE/ELF（需要反汇编+反编译）——Ghidra/IDA反编译成伪代码，需要人工分析

#### Agent 化逆向编排（REA 范式，morluto/rea，MIT，GitHub 85k+★）

> 汲取来源：抖音【古法手搓AI】+ 36氪/CSDN/DEV 报道。REA = Reverse Engineer Anything——不是又一个逆向工具，而是把本模块的**工具链封装成 MCP 服务**（npm `rea-agents`，官方 MCP Registry: `io.github.morluto/rea`），让编码 Agent（Claude Code/Codex/ChatGPT）一条指令自动跑完整逆向链路："看中某个功能→调查→给出实现原理+支持证据，从应用行为一路看到原生二进制"（Ghidra/LLDB/pwntools/EVM/ELF 崩溃分析等）。社区实测：AI 逆向还原 30 年前老游戏算法，3205 次测试全部通过。

**四条可迁移方法论（本模块已有工具知识，缺的是这套编排）**：
1. **Agent 化编排**：把静态/动态分析工具链封装成 Agent 可自动调用的服务（MCP/CLI 包装），Agent 提"调查某功能"→工具链自动执行→返回"实现原理+证据链"（每条结论带反汇编/反编译出处），不靠人工一步步点工具
2. **从行为到二进制分层调查**：①功能行为观察（UI/网络/输出）→②API/字符串线索（strings、导入表）→③二进制定位（交叉引用找实现函数）→④伪代码还原→⑤证据链汇报。自上而下缩小范围，不是一上来就啃整个二进制
3. **双模型验证**（auto-re-agent 思路，PyPI）：独立 reverser 模型（重构函数）+ checker 模型（独立验证），配候选构建+测试门+结构验证+奇偶分析——**逆向结论要过验证门，不是"看着像"就交付**
4. **版权红线**：只重建"思路与行为"，不复制受版权保护的代码/素材；合法场景=安全研究/兼容性调试/学习成熟软件设计——"拿它学习成熟软件是怎么做的，比抄代码更有价值"

**反例/避坑**：社区评价 REA"热度跑在成熟度前面"（CSDN）——爆火 85k★ 不等于生产就绪，先小范围试跑再依赖（呼应智能体开发·项目评估"概念vs落地差距"维度）。

**增量补充（2026-10-11 实读抖音【赛博吴同学】《一天 8 万星的REA，让AI自动逆向一切，闭源神话破灭》+官方核查）**：
- **热度数据核实**：GitHub 实测 **85.1k★**（2026-10-11 查询，一周内从 ~1.3 万飙至 8.5 万）；"一天 8 万星"是媒体夸张标题——36氪口径为"约三天累计接近 8 万"；npm `rea-agents` 已到 **6.3.0**（10-06→10-10 一周连发 v4.1→v6.3，维护极活跃）
- **新增能力（57k★ 时点之后，README 现文/npm 发版口径）**：Android APK 静态分析（headless JADX，不执行 APK）、固件解包（Binwalk/Unblob）、Windows x86-64 PE 只读分析（P0 实验性）、Playwright 浏览器场景捕获（loopback CDP 被动观察/主动交互）、.NET 托管程序集分析（不加载运行）、Electron 完整性校验、证据包导入导出（Evidence v2）；原生分析仍须自备 Ghidra 12.1.4+JDK21 / Hopper / IDA。注：EVM/LLDB/pwntools 在 v6.x 发布说明称新增，但 README 正文仍列路线图——文档与发版不同步，以实际功能为准
- **能力边界（官方口径，别被"逆向一切"带偏）**：README 明示"不声称还原原始源码/自动克隆应用"，反编译产出是近似值；**混淆/加壳/保护壳基本失效**（能"看懂一个功能、照着写"，做不到"防拆保护/整个产品级克隆"）；服务端逻辑/风控/云端算法无法拆解；**本地分析≠数据不出网**（分析在本机跑，结论仍喂给所接大模型，受模型厂商数据政策约束）；进程捕获非安全沙箱（以你的用户权限运行被测程序）
- **工具关系**：REA 是"编排/桥接"不是替代——官方原话 "REA does not replace a disassembler or decompiler"；IDA/Ghidra 负责"拆"，REA 让 AI 会用它们并把结论挂上证据链；多引擎并存时报告 ambiguous，让用户显式指定一次
- **"看懂"≠"证明"**：REA 把 unknown 做成一等公民（状态枚举 open/investigating/blocked/contradicted/resolved，**没有 pass**），并曾实现 Node vm 重放沙箱后主动删除（vm 不是安全边界，宁可不要假隔离）
- **合规边界细化**：中国《计算机软件保护条例》第十七条——为学习研究软件设计思想原理，可不经著作权人许可使用软件；但把逆向得到的代码/资源复制改一改再发布=侵犯著作权；逆向线上系统性质改变；美国 17 U.S.C. §1201(f) 仅互操作目的豁免。"PS/剪映被逆向"仅为网传/评论区想象，无官方证实——商业软件逆向先取得授权
- **避坑补充**：媒体"逆向一切/底裤扒光/一键无损还原高级源码"是修辞；"3205 次测试全部通过"是社区/视频口径，官方 README 未列该数字；项目 154k 行 TypeScript、心智门槛高，全套搬对个人项目过重（腾讯云）；热度与成熟度差距仍在（呼应智能体开发·项目评估）
- **联动**：本小节方法论可迁移到「智能体开发·MCP 工具集成」——把专业工具链封装成 MCP 服务让 Agent 自动编排是通用范式；合规红线联动「安全审计」合法场景边界

#### 热补丁技术（免重编译原地修改）

**原理**：不重新编译，直接修改二进制文件中的字节码或汇编指令，实现功能修改或绕过验证。

**最大障碍：签名校验**——现代商业软件几乎都有数字签名或自校验，改了字节码后验签失败就跑不起来。必须先Patch掉签名校验逻辑，再改功能。

**方法**：
1. **定位校验逻辑**——在反编译器里搜签名相关API（WinVerifyTrust、CryptVerifySignature、_dyld_get_image_header），找到调用点
2. **Patch校验函数**——把校验函数的返回值直接改成1（成功），或者把调用校验的指令改成NOP
3. **字节码修补**——定位到关键判断指令（如`JZ`/`JNZ`），用十六进制编辑器直接改成相反跳转或`NOP`
4. **汇编分支重封**——用汇编器写一小段补丁代码，插入到代码洞穴（code cave，二进制文件中未使用的空白区域），然后修改原指令跳转到补丁，补丁执行完再跳回来
5. **离线测试桩**——把需要联网验证的函数直接`ret`掉或改成返回成功，实现空输入直通主界面
6. **PE/ELF节区修改**——在节区末尾追加补丁代码，修改入口点或函数指针

**工具**：
- 十六进制编辑：HxD、010 Editor、hexyl
- 汇编补丁：keystone、NASM、IDA Patch
- Python字节码：`uncompyle6`、`decompyle3`、直接改`.pyc`
- 签名Patch：先在反编译器里定位校验函数，再用十六进制编辑器改

#### 内存Hook技术（运行时动态修改）

**原理**：程序运行时，在内存中Hook函数，修改参数、返回值或执行逻辑。

**方法**：
1. **基址检索**——先找到目标模块的加载基址（`GetModuleHandle`/`dlopen`），加上偏移定位函数地址
2. **内存锁定**——用`VirtualProtect`/`mprotect`把目标内存页改成可写，Hook完再改回原保护
3. **Inline Hook**——把函数开头几条指令改成跳转指令，跳到自己的处理函数，处理完再执行被覆盖的指令然后跳回原函数
4. **Frida动态插桩**——用JS/Python脚本Hook任意函数，打印参数、修改返回值、调用隐藏函数，不需要修改二进制
5. **DobbyHook**——轻量级Inline Hook框架，支持Android/iOS/Linux/macOS，比Frida更轻量

**Frida示例**：
```javascript
// Hook libc的open函数，打印打开的文件名
Interceptor.attach(Module.findExportByName(null, 'open'), {
    onEnter: function(args) {
        console.log("open:", args[0].readCString());
    }
});
```

### 2.11 渗透测试与终端攻防（扩展模块，借鉴freedom6模块2）

**定位**：Web渗透、主机安全、红蓝对抗的技术实现方法。

#### Web漏洞全生命周期技术

**SQL注入**：
- 原理：用户输入拼接到SQL语句，改变查询逻辑
- 检测：单引号报错、布尔盲注（`AND 1=1`/`AND 1=2`）、时间盲注（`SLEEP(5)`）
- 利用：`UNION SELECT`拖数据、`sqlmap`自动化、`--os-shell`拿服务器权限
- 绕过（现代WAF级）：
  - 注释符变异：`/**/`、`/*!50000select*/`、`%23`、`-- -`、换行符`%0a`
  - 大小写混写+编码：`SeLeCt`、URL编码、Unicode编码、双重编码
  - 等价函数替换：`union select`→`union all select`、`=`→`like`、`and`→`&&`
  - HTTP参数污染（HPP）：`?id=1&id=2`，不同后端取的值不一样
  - 内联注释：`/*!select*/`，MySQL会执行注释里的内容
  - 分块传输：`Transfer-Encoding: chunked`，WAF可能不解析

**XSS**：
- 原理：用户输入未转义，输出到HTML被浏览器执行
- 类型：反射型（URL参数）、存储型（数据库）、DOM型（前端JS）
- 利用：`<script>`、事件处理器`onerror`、`<img src=x onerror=...>`、SVG、`<iframe>`
- 绕过：HTML实体、Unicode、大小写、标签嵌套、CSP绕过（`unsafe-inline`、JSONP端点）

**SSRF**：
- 原理：服务端请求用户指定的URL，可访问内网
- 利用：`http://127.0.0.1`、`http://169.254.169.254`（云元数据）、`file://`、`gopher://`、`dict://`
- 云元数据注意：AWS IMDSv2需要先PUT请求拿token（`X-aws-ec2-metadata-token` header），再带token GET；阿里云`100.100.100.200`不需要token；GCP需要`Metadata-Flavor: Google` header
- 绕过：DNS重绑定、IP地址进制转换（十进制/八进制/十六进制）、短链接跳转、302重定向、`@`符号（`http://example.com@127.0.0.1`）

**RCE**：
- 原理：代码/命令执行漏洞
- 常见：`eval()`、`system()`、反序列化、模板注入SSTI、文件上传
- 利用：反弹shell、写webshell、提权

#### 终端红蓝载荷机理

**剪贴板监控（T1115）**：
- Windows：`SetClipboardViewer`、`AddClipboardFormatListener`、定时`GetClipboardData`
- macOS：`NSPasteboard`监听`NSPasteboardDidChangeNotification`
- Linux：`xclip`/`xsel`轮询、`Clipboard`事件
- 用途：窃取密码、加密货币地址替换（把用户复制的BTC地址换成攻击者的）

**持久化自恢复（T1547）**：
- Windows：注册表`Run`键、计划任务、服务、WMI订阅、`Startup`文件夹
- macOS：`LaunchDaemon`/`LaunchAgent`、登录项、crontab
- Linux：systemd service、cron、`~/.bashrc`、`LD_PRELOAD`
- 自恢复：看门狗进程互相监控，一个被杀另一个立刻重启

**反查杀规避（T1562）**：
- 加壳/混淆：UPX、VMProtect、Themida、自定义加密
- 内存加载：shellcode直接在内存执行，不落地
- 无文件攻击：PowerShell、WMI、注册表存储payload
- 行为模拟：模拟正常软件的行为模式，降低异常评分

**看门狗互保机制**：
- 两个或多个进程互相监控，一个被杀另一个立刻重启
- 用命名管道/共享内存通信，心跳检测
- 一个进程负责主功能，另一个负责守护，角色可互换

#### 防御检测工程

**YARA规则编写**：
- 结构：`rule 名称 { meta: ... strings: ... condition: ... }`
- 字符串：十六进制序列（`{ E8 ?? ?? ?? ?? }`）、正则、纯文本
- 条件：`2 of them`、`$a and $b`、`filesize < 500KB`
- 用途：恶意软件家族识别、内存扫描、文件检测

**Sysmon告警配置**：
- 监控事件：进程创建（EventID 1）、网络连接（3）、文件创建（11）、注册表修改（12/13/14）
- 配置：XML格式，用`<Include>`和`<Exclude>`过滤噪音
- 关键规则：可疑父子进程关系（office→powershell→cmd）、异常网络连接、敏感注册表修改
- 配合：SIEM（Splunk/ELK）做关联分析，发现攻击链

---

## 三、其他挂载子技能

### 3.1 simplify-codebase（代码清理/重构）

**解决什么问题**：AI每修一次bug，都可能在旧逻辑外面再包一层，加开关加兜底，时间长了项目里全是看着没用又没人敢删的垃圾代码。

**核心流程**：
1. **检查阶段**：先检查启动、配置、测试和真实调用关系，确认整块旧功能已经退出使用
2. **清理阶段**：把旧接口、旧开关、旧配置和兜底逻辑一起清掉——删的不是零碎几行，是一整块退出使用的旧功能
3. **验证阶段**：重新运行测试、启动和打包，确认项目照常运行；哪里不对就退回去继续查

**使用原则**：
- 第一次使用，先让它只检查、不改文件——把哪些能删、为什么能删、删完怎么检查都讲清楚，再动手
- 按模块拆开，多个子任务并行检查，每个负责一块儿
- 代码越乱、AI改得越久，能清出来的空间越大

### 3.2 code-map（代码图——可视化依赖图/架构图）

**核心能力**：
1. 依赖图生成——文件级/模块级依赖关系
2. 架构图生成——从真实代码抽分层架构
3. 调用链追踪——函数/接口完整调用链
4. 影响范围分析——改之前先看影响哪些地方
5. 代码导航——大图里点击跳转
6. 沿着引用关系修改——修改函数时自动找到所有引用方一起改

**核心原则**：
- 代码图从真实代码抽，不是手画的
- 改代码之前先看图
- 不要读完整文件，只定位函数/类/引用，只读相关片段
- 修改函数时沿着引用关系一起改
- 和simplify-codebase联动——清理前先看代码图
- 和security-audit联动——安全审计前先看调用链

### 3.3 项目认知地图（.codetxt——持久化到Git的外置地图）

**解决什么问题**：大项目AI三大痛点——换对话失忆、改B坏A、上下文装不下。code-map是运行时生成的，这个是持久化到Git里的。

**核心能力**：
1. 项目压缩索引——几百个文件压缩成几百行索引字符串
2. .codetxt文件——文件级索引+数据库表结构+配置说明+模块依赖+隐性约束
3. 持久化到Git——关电脑/换对话/换agent都不会丢
4. 自动更新——改完代码自动更新地图
5. 跨模块修改前先看地图
6. 支持百万行级项目

**和code-map的区别**：
| 维度 | code-map（运行时） | .codetxt（持久化） |
|------|-------------------|-------------------|
| 生命周期 | 每次生成用完就丢 | 一次生成永久可用 |
| 粒度 | 函数/类级调用链 | 文件/模块/表级整体认知 |
| 解决什么 | 改代码时定位引用 | 换对话不失忆、全局理解 |

### 3.4 e2e-browser-test（端到端浏览器测试）

**核心能力**：
1. 自动点击测试——按用户真实操作流程点一遍
2. 响应式测试——桌面/平板/手机自动切换
3. 表单测试——正常/边界/非法输入
4. 截图对比——视觉回归
5. 性能检测——LCP/FCP/CLS
6. 生成测试报告

**核心原则**：
- 单元测试全绿≠网站能用，必须做端到端
- 不要只在自己电脑上测，要测不同屏幕尺寸
- 测试失败要附截图
- 和任务执行联动——端到端测试是质量验收的一部分

### 3.5 Blender MCP与外部专业工具集成（Agent调用专业软件）

**解决什么问题**：Agent只能写代码，不能直接操作Blender、Photoshop、CAD等专业软件。MCP（Model Context Protocol）让Agent能调用这些专业工具，实现"说话就能做3D建模"。

**Blender MCP（mcp-for-blender，GitHub 3万Star）**：

项目地址：`https://github.com/ahujasid/mcp-for-blender`

**核心能力**：
1. **3D建模**——用自然语言描述，Agent自动调用Blender创建模型（立方体、球体、复杂场景）
2. **材质贴图**——自动设置材质、纹理、PBR材质
3. **渲染出图**——自动设置相机、灯光、渲染参数，输出成品图
4. **场景修改**——"把环境变暖""把杯子换成玻璃杯"，Agent自动修改场景
5. **3D打印检测**——自动检查模型是否适合3D打印（壁厚、悬空、流形）
6. **资产库集成**——支持Poly Haven免费资产库、Hyper3D Rodin AI生成模型

**安装配置流程**：

```
第1步：安装uv（Python包管理器，最关键一步）
  macOS: curl -LsSf https://astral.sh/uv/install.sh | sh
  Windows: powershell -c "irm https://astral.sh/uv/install.ps1 | iex"
  Linux: curl -LsSf https://astral.sh/uv/install.sh | sh

第2步：启动MCP服务
  uvx blender-mcp
  （服务在 http://localhost:8000/mcp/ 监听）

第3步：安装Blender插件
  从项目下载 addon.py
  打开Blender → Edit → Preferences → Add-ons → Install... → 选addon.py
  勾选启用 "Interface: Blender MCP"

第4步：在Blender里连接
  按N打开侧边栏 → 找到"BlenderMCP"选项卡
  （可选）勾选Poly Haven用免费资产
  （可选）勾选Hyper3D用AI生成模型
  点击"Connect to MCP server"

第5步：在Agent客户端配置MCP
  Claude Desktop: ~/Library/Application Support/Claude/claude_desktop_config.json
  {
    "mcpServers": {
      "blender": {
        "command": "uvx",
        "args": ["blender-mcp"]
      }
    }
  }
  Cursor/VS Code: Settings → MCP → Add Server
```

**Agent使用示例**：
```
用户：帮我做一个酒吧场景，要有木质吧台、玻璃杯、咖啡杯冒热气
Agent：
  1. 调用blender.create_plane()创建地面
  2. 调用blender.create_cube()做吧台，设置木质材质
  3. 调用blender.create_cylinder()做玻璃杯，设置玻璃材质
  4. 调用blender.create_cylinder()做咖啡杯
  5. 调用blender.add_particle_system()做热气
  6. 调用blender.set_light()设置暖光
  7. 调用blender.render()输出成品图
```

**核心架构原理**：
- MCP服务是中间层——Agent通过MCP协议发指令，MCP服务转成Blender Python API调用
- Blender插件是桥——在Blender里启动一个HTTP服务器，接收MCP服务的指令，执行Blender操作
- 双向通信——Agent能读取Blender场景状态（当前有哪些物体、材质、参数），也能修改

**其他可集成的专业工具MCP**：
| 工具 | MCP项目 | 能力 |
|------|---------|------|
| Photoshop | mcp-for-photoshop | 图片编辑、图层操作、滤镜 |
| Figma | figma-mcp | UI设计、组件操作、导出 |
| Excel/Google Sheets | mcp-for-sheets | 表格操作、公式、图表 |
| Notion | notion-mcp | 页面创建、数据库操作 |
| Slack | slack-mcp | 发消息、查频道、管理 |
| GitHub | github-mcp | 建仓库、提PR、管Issue |
| 浏览器 | playwright-mcp | 网页自动化、截图、填表 |

**集成原则**：
- 专业工具的操作交给MCP，Agent只负责理解需求和编排流程
- 复杂操作拆成多步，每步调用一个MCP工具，不要一次塞太多
- 操作完验证结果——渲染出图后看效果，不对就调整参数重来
- 和设计创作联动——3D建模完可以导出图片，再用设计创作做后期
- 和智能体开发联动——MCP集成是Agent能力扩展的标准方式
- **MCP 工具族封装参照（REA 案例，2026-10-13 落库见 智能体开发）**：把专业工具封装成小而聚焦的 MCP 工具族暴露给 Agent（~125 个工具、副作用声明、目标绑定会话、证据包带 confidence/limitations）——做 MCP 集成时参考"拆小工具+限制显式化"，不做大而全的封装。
- **MCP 的 token 代价（别只算能力，要算上下文）**：MCP 工具是把能力"塞进上下文"换来的——工具的元信息（名称／描述／参数 schema）**在每一轮请求里都占 token**，连接的工具越多、上下文被挤占得越狠（公开实测：**44 个 GitHub MCP 工具 = 1683 行 / 63703 字符 / 约 14268 token**，≈ 一个中等技能全文的体量常驻）。**规则**：① 按任务**按需挂载**，不长期全量常驻；② 同类工具**只留一个**（挂了 GitHub MCP 就别再叠第二个同类）；③ 挂载后先看预算台账（联动 全能助手·cost-control.md 与 智能体开发·预算台账），单次会话里 MCP 元信息占比超预算上限就**摘掉用不上的**；④ 能用一次 CLI 调用解决的活，别为此专门挂一个 MCP 服务。**取用顺位**：一次性、可组合、链式批量、常见工具的活优先 shell／CLI（只发一条执行命令，token 几乎可忽略）；参数里可能带引号／空格／特殊字符、或要结果可控可复核时，走结构化接口（MCP／JSON 参数）——**判据见 任务执行·十四**。**详见** 任务执行 `references/mcp-tools.md`（工具配置手册本体）：该手册讲"**怎么配**"，本条讲"**该不该配、配多少**"。

### 3.5.1 GitHub加速下载（国内开发者刚需——解决clone超时/下载龟速）

国内访问GitHub经常遇到：clone超时、release下载只有几KB/s、raw文件加载不出来、push失败。用以下方案直接拉满带宽。

**方案1：dev-sidecar（开发者边车，一键加速，推荐）**

- GitHub：`docmirror/dev-sidecar`，5万+Star
- 原理：本地代理，把GitHub请求自动转发到国内加速通道
- 支持：GitHub直连加速、release/source/zip下载加速、clone加速、头像加速、gist加速、raw加速、Stack Overflow加速、NPM加速、PyPI加速
- 安装：下载release安装包，打开后自动配置系统代理，无需手动改任何东西
- 优点：一键开启，全局生效，支持多种加速通道自动切换
- 缺点：需要安装桌面应用

**方案2：gh-proxy（URL前缀代理，无需安装）**

- 用法：在任意GitHub URL前加 `https://ghproxy.com/` 或 `https://ghfast.top/`
- 例子：
  ```bash
  # clone加速
  git clone https://ghproxy.com/https://github.com/owner/repo.git
  
  # release下载加速
  wget https://ghproxy.com/https://github.com/owner/repo/releases/download/v1.0/file.zip
  
  # raw文件加速
  curl https://ghproxy.com/https://raw.githubusercontent.com/owner/repo/main/file.py
  ```
- 优点：无需安装，临时用最方便
- 缺点：每次要手动加前缀，大文件可能有流量限制

**方案3：GitHub镜像站（完整镜像）**

| 镜像站 | 用法 |
|--------|------|
| FastGit | `git clone https://hub.fastgit.xyz/owner/repo.git` |
| GitClone | `git clone https://gitclone.com/github.com/owner/repo.git` |
| cnpmjs | `git clone https://github.com.cnpmjs.org/owner/repo.git` |

**方案4：Git配置全局代理（一劳永逸）**

```bash
# 配置HTTP代理（需要本地有代理工具）
git config --global http.proxy http://127.0.0.1:7890
git config --global https.proxy http://127.0.0.1:7890

# 只对GitHub用代理，其他不用
git config --global http.https://github.com.proxy http://127.0.0.1:7890

# 取消代理
git config --global --unset http.proxy
```

**方案5：mirror-cn（Python包，自动切换镜像）**

```bash
pip install mirror-cn
# 自动把GitHub URL替换成最快的镜像
mirror-cn git clone https://github.com/owner/repo.git
```

**加速方案选择决策树：**

```
需要长期用？
├─ 是 → 装dev-sidecar（一键全局加速）
└─ 否 → 只是临时下载一个文件？
    ├─ 是 → gh-proxy前缀（最快，不用装）
    └─ 否 → clone整个仓库？
        ├─ 是 → GitHub镜像站 或 Git配置代理
        └─ 否 → 用dev-sidecar
```

**和其他skill的联动：**
- 网页采集：爬取GitHub上的开源项目代码时，用gh-proxy加速下载
- 实用工具：开发者效率工具集合，GitHub加速是日常刚需
- 智能体开发：下载开源项目参考/集成时，先加速再clone

### 3.6 修改前影响分析与回归测试（防改坏旧功能——解决"摁住这头跑那头"）

**解决什么问题**：AI修bug/加新功能时，只想着怎么实现新的，不管旧的，结果新功能做好了，旧功能坏了。或者同一个任务里修两个bug，后面修好的把前面修的又弄乱了。

**核心思想**：让AI不只考虑"怎么写"，还要考虑"怎么不写坏"。真正拉开差距的不是AI能写多少代码，而是它能帮你少制造多少Bug。

**第0步（前置闸门）：动工前勘察——先盘资产，再动手**

> **原则（先记住这句）**：**AI 把项目改崩，多数不是能力不够，是没搞清楚情况就开干了。** 尤其在已经有 Skill、插件、项目文件的电脑上干活时——**第一步不是写，是盘**。
> **来源**：抖音【ai技能日记】《每天一个 codex 使用小技巧》第 48 集「AI把原有项目改崩，原来是少了这一步」（2026-10-15）提出的机制：动手前先盘现有能力、先给方案与验收标准、没有用户确认不许删／覆盖／重构。本条只取机制，不照抄提示词。

**为什么要有这道闸门（治三种病）**：
- **治「偷懒」**：不看现状就开工＝偷懒的起点。勘察强制先产出证据（三张清单），拿不出东西就不算勘察过。
- **治「代码层面跑通了、其他方面没跑通」**：只盯当前诉求、不管已有资产的其他面 → 勘察把"这件事还会影响谁"提前摆出来（清单②直接喂给第1步影响分析），不留暗雷。
- **治「一直打补丁，越打越多」**：不看已有能力就新写一份＝在原有之上再叠一层；叠得越多，以后每次走这条路都得照旧走一遍。**复用优先**就是堵这条路——能用现成的就用现成的，确认没有才新建。

**触发（命中任一即强制走本步，不得跳过）**：
- 任务动的是**已有项目／已有技能库／别人写的能跑的代码**（不是从零新建）；
- 任务里出现"改／优化／重构／升级／接入／迁移／修"这类动词；
- 要动的目录里已有不止一个文件，或多个模块互相引用；
- **项目自主完善引擎自动改代码时**（自动更要先勘察——没有人在旁边看，见本节联动与 3.6 末条）。

**动作（产出三张清单，缺一张不算勘察完）**：

| 清单 | 要列什么 | 判定口径 |
|------|---------|---------|
| ① **可直接用** | 已有 Skill／插件／项目文件里，能直接干这件事的能力 | 指名到"哪个文件的哪一段"，不写"应该有现成的" |
| ② **需修改** | 能复用但要改的能力 | 写清改什么、影响谁（直接接第1步影响分析） |
| ③ **信息不确定** | 没查到／查不准／需要用户确认的 | **显式列出并标注"未核实"**，不许猜着往下做 |

**复用优先**：先回答"已有能力里哪个能干这个"→ 有就直接用（清单①）；能改就用（清单②）；**确认没有**才新建。禁止"不看现状直接新写一个"。

**只增不改（默认）**：默认**只新增文件、只追加内容**；删除／覆盖／重构现有文件属破坏性动作，**必须先拿到用户明确授权**（按 任务执行·十三·三段闸门走 **L3**——不放行不许动）。

**先给最简方案 + 验收标准，再动手**：勘察完先产出两样东西再开工——① **最简单的执行方案**（能用清单①就别写新代码）；② **验收标准**（每条写清"用什么工具、什么参数、看什么输出"）。验收标准**开工前冻结**（同 任务执行·十三·B1），完工时逐条对工具输出（完成门禁 B2）。
> **一句话把链条接上**：这里定标准，完工时对证据——**同一根链条的两端**；模型自述不算证据。

**失败怎么办**：
- 勘察不全（查不到依赖关系）→ 用 code-map 追调用链，**不凭记忆**；仍查不清 → 该条进清单③并标"未核实"，同时在方案里写明"此处有未知，需用户确认或先做小范围试探"；
- 用户没确认就要动破坏性动作 → **停下**，说明"要删／要覆盖什么、影响什么、为什么必须动"，等授权；
- 勘察结论与用户描述冲突 → **以证据为准**，把冲突摆出来让用户裁决，不按自己理解硬干。

**接续**：本步产出喂给下面三步——清单②成为**第1步影响分析**的输入；**第2步**建立回归测试基线；**第3步**改完验证。**项目自主完善引擎**自动改代码时必须先过本闸门（见本节末条联动与「四、项目自主完善联动」）。

**修改前必走流程（三步）**：

```
第1步：影响分析（动手前先想清楚）
  - 这次修改涉及哪些文件/函数/模块？
  - 这些地方被哪些其他功能调用？（沿着引用关系找）
  - 列出最容易被破坏的3-5个现有功能
  - 每个功能说明：为什么容易被破坏？破坏后会有什么现象？

第2步：建立回归测试（改之前先有验证手段）
  - 对第1步列出的关键功能，写回归测试用例
  - 没有测试框架的，至少写一个手动验证清单（点哪里、看什么结果）
  - 改之前先跑一遍，确认这些功能现在是好的（基线）

第3步：修改后验证（改完必须过回归）
  - 跑回归测试，确保旧功能全绿
  - 跑新功能测试，确保新功能正常
  - 两个都过了才算完成，缺一不可
```

**同一个任务修多个bug时的规则**：
- 不要同时改两个bug——一个一个来，改完一个验证一个，再改下一个
- 改第二个bug前，先确认第一个bug的修复还在（跑第一个的回归测试）
- 如果第二个bug的修改影响了第一个的修复，停下来分析冲突，不要硬改
- 全部改完后，跑所有相关功能的回归测试，不是只跑最后一个

**影响分析的具体方法**：
1. **调用链追踪**——用code-map看这个函数被谁调用，一层层往上找
2. **共享状态检查**——有没有全局变量、共享配置、数据库表被多个功能共用
3. **接口契约检查**——改了函数签名/返回值，调用方有没有跟着改
4. **边界条件检查**——原来的边界处理（空值/异常/超时）有没有被新逻辑覆盖

**回归测试的最小可行版本**（没有测试框架时）：
- 写一个`REGRESSION_CHECKLIST.md`，列出每个关键功能的验证步骤
- 每次改完代码，按清单逐项打勾
- 清单跟着代码一起提交到Git

**和其他模块的联动**：
- 和simplify-codebase联动——清理旧代码前，先跑影响分析，确认删的东西没人用
- 和code-map联动——影响分析用code-map的调用链追踪，不要凭记忆
- 和security-audit联动——安全修改的影响分析要更严格，权限/认证相关的改动必须全量回归
- 和项目自主完善引擎联动——引擎自动改代码时，必须先走这个流程，不能直接改

### 3.7 Git核心概念速查（AI时代用自然语言指挥Git——不需要死记命令）

**核心原则**：AI时代不需要死记硬背Git命令，只需要掌握核心概念，用自然语言指挥AI完成操作。比如"把仓库还原到这次提交的状态"、"把这一次提交撤销掉，保持其他不变"，AI会自动执行对应的git命令。

**Git三个分区（理解这个就理解了Git的本质）：**

| 分区 | 是什么 | 什么时候在这 |
|------|--------|------------|
| **工作区（Working Directory）** | 你电脑硬盘上的本地文件夹 | 改了文件但还没commit |
| **本地仓库（Local Repository）** | .git文件夹里的版本历史 | commit之后，改动存到本地 |
| **远端仓库（Remote Repository）** | GitHub/GitLab/Gitee上的仓库 | push之后，代码备份到云端 |

```
改文件 → [工作区] → git add → [暂存区] → git commit → [本地仓库] → git push → [远端仓库]
```

**三种后悔药（搞砸了怎么回退——最常用）：**

| 后悔药 | 干什么用 | 什么时候用 | 风险 |
|--------|---------|-----------|------|
| **discard** | 放弃还没commit的更改 | 文件改了但还没提交，想回到上次commit的状态 | 无风险，只是丢了没提交的改动 |
| **reset** | 强制回退到某个历史提交 | 单人分支，或改动还没push到远端 | 有风险，已经push的话需要强制推送，可能搞丢代码 |
| **revert** | 生成一个反向提交抵消某次commit | 多人协作分支，已经push到远端 | 安全，不删历史，只是加一个反向提交 |

**用自然语言指挥AI的例子：**
```
# discard："把这个文件的改动放弃掉，回到上次提交的状态"
# reset："把仓库还原到这个commit id的状态，它后面的所有提交都不要了"
# revert："把这一次提交撤销掉，保持其他提交不变"
# diff："比较一下这两个commit之间改了什么内容"
```

**commit id（提交哈希）：**
- 每次提交都有一个唯一的id，是Git通过哈希算法算出来的
- 有长id和短id（前7位），功能完全一样
- 跟AI交流时直接用commit id，最精确
- 例子："把仓库还原到a1b2c3d这个提交"

**分支（branch）——多人/多Agent协作的核心：**

| 概念 | 说明 |
|------|------|
| **主干分支** | main或master，默认分支，最新稳定代码 |
| **功能分支** | feature/xxx，开发新功能用，不影响主干 |
| **修复分支** | fix/xxx，修bug用 |
| **merge合并** | 把分支的代码合并回主干 |
| **删除分支** | 合并完一般删掉功能分支 |

**分支操作用自然语言：**
```
# 创建分支："基于master创建一个叫feature-login的分支"
# 切换分支："切换到feature-login分支"
# 合并分支："把feature-login合并进master"
# 删除分支："删除feature-login分支"
```

**HEAD（一句话理解）：**
- HEAD = 当前仓库处于哪次commit上
- 切换分支，HEAD就指向那个分支最新的commit
- checkout detached（分离头指针）= HEAD不指向任何分支，直接指向某次历史提交
- ⚠️ 分离头指针状态下不要改代码，容易搞丢，应该基于历史提交创建新分支再改

**worktree工作树——多Agent并行开发神器：**

| 概念 | 说明 |
|------|------|
| **worktree是什么** | 用git创建一个新分支，把代码完整复制到一个新文件夹 |
| **解决什么问题** | 主文件夹在开发A功能，同时需要修B bug，不用切换分支打断思路 |
| **怎么用** | 主文件夹和worktree文件夹并行工作，互不干扰，最后都合并回主干 |
| **多Agent场景** | 每个Agent一个worktree，并行开发不同功能，最后合并 |

**worktree用自然语言：**
```
# 创建："创建一个叫fix-bug的worktree，放到../fix-bug文件夹"
# 合并："把fix-bug这个worktree合并回主干"
# 删除："合并完了，删除fix-bug这个worktree"
```

**merge conflict合并冲突——两个分支改了同一个文件同一行：**

1. Git无法自动决定保留哪个改动，停下来等人工决定
2. AI会问你：保留哪个？两个都保留？
3. 解决完冲突，AI继续合并
4. 用自然语言："把这两个分支都合并进主干，遇到冲突停下来问我怎么处理"

**.gitignore——哪些文件不应该提交：**

| 应该忽略的 | 为什么 |
|-----------|--------|
| .env | 存密钥/密码，绝对不能上传 |
| node_modules/ | 第三方依赖，别人npm install就能装 |
| __pycache__/ | Python缓存，不需要版本控制 |
| .DS_Store | Mac系统文件 |
| dist/build/ | 构建产物，源码就能生成 |
| *.log | 日志文件 |

**AI初始化项目时说：**"把这个目录git初始化，注意把不需要的内容都排除掉"——AI会自动创建好.gitignore。

**GitHub多人协作工作流（GitHub Flow）：**

```
1. 从主干创建功能分支
2. 在分支上开发，频繁commit
3. push到GitHub
4. 开Pull Request（PR）
5. 代码审查/讨论
6. 合并进主干
7. 删除功能分支
```

**和其他skill的联动：**
- 智能体开发：多Agent并行开发时，每个Agent用worktree，避免互相干扰
- 任务执行：复杂任务拆成多个子任务，每个子任务一个分支
- 实用工具：GitHub加速下载，clone/push不卡

---

## 四、项目自主完善联动（代码质量维度）

当智能体开发的"项目自主完善引擎"扫描到代码质量问题时，我负责具体执行：

| 扫描到的问题 | 我怎么改 | 怎么验证改好了 |
|------------|---------|--------------|
| bug/测试失败 | 定位bug→修复→跑测试 | 测试全绿，之前失败的用例通过 |
| 技术债务/复杂度高 | 重构→拆分函数→降复杂度 | 复杂度指标下降，lint无错误 |
| 测试覆盖不足 | 补测试用例→跑覆盖率 | 覆盖率提升，核心逻辑全覆盖 |
| 重复代码 | 提取公共函数/组件→替换 | 重复代码减少，无功能回归 |
| 硬编码/TODO | 提取配置→补实现 | 无硬编码，无未完成的TODO |
| 性能问题 | 分析瓶颈→优化→benchmark | 性能指标提升 |
| 安全漏洞 | 定位漏洞→修复→安全审计 | security-audit通过，无高危 |

**核心原则**：
- 每次只改一个小问题，不搞大重构
- 改完必须跑测试验证，不凭感觉说"改好了"
- 改坏了立刻回滚，记录原因
- 和智能体开发的自主完善引擎配合——它找问题，我改代码，它验收

---

## 五、质量保障闸门（每个输出前必过）

1. **防撒谎**：代码真的跑通了吗？测试真的绿了吗？拿得出证据吗？
2. **防偷懒**：是完整可运行的代码还是骨架？用户能直接用吗？
3. **防改B坏A**：改之前看了code-map/.codetxt吗？影响范围分析了吗？所有引用方都改了吗？
4. **防安全漏洞**：security-audit过了吗？高危漏洞修了吗？
5. **防硬编码**：密码/密钥/API key硬编码了吗？配置提取了吗？
6. **防测试造假**：单元测试真的测了逻辑吗？还是只测了return true？端到端测试跑了吗？
7. **防未验证交付**：构建/测试/lint都跑了吗？结果是什么？

---

## 六、常见组合工作流

- 修bug → 代码分析 + 调试修复 + 单元测试
- 做应用 → 方案设计 + 应用构建 + 调试修复 + 性能优化
- 性能优化 → 代码分析 + 性能优化 + 验证
- 代码审查 → 代码分析 + 代码审查 + 改进建议
- **安全审计 → 代码分析 + security-audit(六阶段) + 代码修复建议**
- **上线前安全门禁 → security-audit(quick) + 供应链审计 + 依赖CVE扫描**
- **代码清理/重构 → simplify-codebase(先检查后清理) + 测试验证 + 性能对比**
- **多agent协作写代码 → 协作同步机制 + 子agent扇出(并行开发) + 结构化整合+测试验证**
- **大项目开发 → .codetxt(全局认知) + code-map(局部引用) + e2e-browser-test(验收)**
- **分布式推理/边缘部署 → 模型分层分布式推理(主从节点架构) + 流水线并行 + SPI/总线通信 + 离线本地运行**（参考ESP32s3-LLM-Cluster：7块ESP32-S3单片机跑0.5B模型，1主6从，主节点分词输出，从节点分担Transformer层）

---

## 七、我在七条流水线里的工位

| 流水线 | 我的工位 | 前一站 | 后一站 | 我干什么 |
|--------|---------|--------|--------|---------|
| **C 软件开发** | 中段·实际编码 | 智能体开发(路线把关) | security-audit(安全审计)→任务执行(验收) | 写代码/调试/性能优化/安全审计 |
| **B 数据决策** | 中段·数据管道 | 网页采集(原始数据) | 表格数据(清洗建模) | 写爬虫/数据清洗脚本/SQL |
| **D 知识蒸馏** | 后段·skill编译 | 智能体开发(蒸馏完成) | 飞书办公 | 编译蒸馏出的skill包/写脚本 |
| **F 情感法律** | 中段·合规实现 | 合同法律(合规要求) | 实用工具(部署) | 实现隐私政策/用户协议/开源合规代码 |

**反向边界**：
- 我在C流水线里排在智能体开发后面——路线图没过MVP之前不要上来就写代码
- 我写完代码后security-audit要先审，任务执行再验收，不要自己说"写完了"就交
- 我不做产品决策（智能体开发），不做五维审核（任务执行），不做合规判断（合同法律）
- 自主完善引擎里的产品/设计/文档/运营/战略维度不归我管，我只负责代码质量维度

---

## 八、参考文件导航（按需读取，勿一次性全载）

### security-audit（15个文件，1778行）
- `references/security-audit/SKILL.md`（192行）——安全审计总纲，六阶段工作流+核心原则
- `references/security-audit/HUNTING.md`（251行）——漏洞挖掘方法论
- `references/security-audit/VALIDATION-AND-REPORTING.md`（186行）——验证与报告方法论
- `references/security-audit/RECONNAISSANCE.md`（156行）——侦察建图方法论
- `references/security-audit/ATTACK-CLASSES.md`（130行）——攻击模式分类
- `references/security-audit/WEB-PROTOCOL-AND-AUTH.md`（105行）——Web协议与认证
- `references/security-audit/MEMORY-SAFETY-AND-BINARY.md`（101行）——内存安全与二进制
- `references/security-audit/DESKTOP-MOBILE-AND-LOCAL-IPC.md`（89行）——桌面/移动/本地IPC
- `references/security-audit/CLOUD-AND-DEPLOYMENT.md`（86行）——云与部署
- `references/security-audit/DATA-ISOLATION-AND-LIFECYCLE.md`（84行）——数据隔离与生命周期
- `references/security-audit/CLIENT-SIDE.md`（83行）——客户端安全
- `references/security-audit/AI-AND-LLM.md`（83行）——AI与大模型安全
- `references/security-audit/PROTOCOLS-RPC-AND-MESSAGING.md`（81行）——协议/RPC/消息
- `references/security-audit/RESOURCE-EXHAUSTION-AND-AVAILABILITY.md`（78行）——资源耗尽与可用性
- `references/security-audit/SUPPLY-CHAIN-AND-RELEASE.md`（73行）——供应链与发布

---

> **知识总量**：15个安全审计参考文件、1778行内容，覆盖六阶段审计工作流+12个攻击域+五大核心原则+严重程度分级+证据纪律+沙箱要求。加上代码图/项目认知地图/端到端测试/代码清理等开发工具，本skill是编程开发的全流程执行手册。

---

## 多 Agent 红队协作流程参考（2026-10-15 汲取，来源：开源项目 PentAGI）

**适用前提**：仅限**已获授权**的安全测试任务；未授权不适用，直接拒绝。

**可借鉴的流程编排**：
1. 给定**授权目标** → 多个 Agent 先分工**制定计划**（不直接开打）
2. 在**隔离环境**里按计划调用专业工具，**边测试边记录发现**
3. **线索记忆**：前面查到的线索留给后续分析继续用，不每步从零开始
4. 收尾**汇总成结构化报告**（发现 + 证据 + 影响 + 修复建议）

**可迁移到本技能的四条**：
- **分工先于动作**：多 Agent 先出计划再执行
- **隔离执行**：测试环境与生产环境物理隔离
- **边做边记**：发现即时落档，不靠最后回忆
- **全程留证**：每条结论配可复现的证据路径

> 安全边界：仅限**已授权**目标；不写具体攻击步骤，只编排"计划 → 隔离执行 → 记录 → 报告"的流程。


> 反向引用（联动）：桌宠"会动"的数字人／重打桌宠 asar（必须重放"缺陷B"等长补丁）／"会动"判据 → 技能 loveai-pet-digital-human（.user_skills\loveai-pet-digital-human\SKILL.md）；路由判定权威＝全能助手 references/shared/router-table.md
