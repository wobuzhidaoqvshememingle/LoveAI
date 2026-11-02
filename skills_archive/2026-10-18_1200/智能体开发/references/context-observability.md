> 来源：本机 `%USERPROFILE%\.dsh\profiles\web\node_modules\dsh-context\` v0.72.0（只读取证，未修改插件目录任何文件）。
> 核实：本技能「上下文可观测性机制」节据此简报落库；落库时已对本机插件逐条回读校验关键锚点（package.json 的 dsh.* 四字段、cordis.patch.yml 全文、lib/index.js 的 name/inject 常量与 internal/get 与 agent/pre-step、lib/client.js 的 contextPressure/contextBreakdown/tokenUsage 与 9 个挂载点、lib/index.d.ts 行号锚点），偏移以本机实测为准。
> 性质：机制简报，非插件使用手册；【事实】/【推断】/【未取到】标注沿用原文。

## 独立复核勘误（2026-10-16；依据：独立复核报告 `<E盘>\Temp\dsh-context-brief-audit.md`，12 条逐字反证均经本机 0.72.0 直接复测）

> **附录正文保留原始表述；凡与本勘误块冲突处，以本勘误块为准。** 裁决汇总：共 104 条 → 成立 89 / **不成立 12** / 无法判定 3；简报 §5.3 的三处「更正」经复核全部成立（保留）。本块行号为本机 0.72.0 实测（按 LF 计行），与复核报告个别行号有出入时以本块实测为准。

| # | 原断言（简报） | 复核裁决 | 正确值 / 反证 | 依据 |
|---|---|---|---|---|
| A3 | 锚点＝「文件＋符号名＋字符偏移」，未声明字符口径 | 不成立（口径未声明） | 偏移是 **UTF-16 码元**（JS 字符串 index），非码点、非字节：`client.js` 码点 446,559／码元 446,584／字节 454,596（25 个代理对）；`index.js` 无代理对故码点＝码元＝68,460；`function Le(` 码元 58,677／码点 58,653 | 本机实测 |
| B6 | 断言「所有注册动作都裹在 `ctx.effect(fn, label)` 里」 | 不成立（过度概括） | 多数走 `ctx.effect`（`'tools.register attribution'`@48,108），但 `e.sessionProjections.register(`（6 处 68,064/68,101/68,137/68,218/68,266/68,317）、`n.section(`（2 处，首处 63,743）、`agent/pre-step` 钩子（64,282）**均不经 effect** | 本机实测 |
| C2 | 断言「日键由 `Rt(instant)` 生成（offset 37040 区间）」 | 不成立 | `function Rt(` 在 36,067；37,040 是 `function Wt(` | 本机实测 |
| C9 | 断言「`Kt(event)`（offset 37250 区间）」 | 不成立 | `function Kt(` 在 37,598；37,250 是 `function Gt(` | 本机实测 |
| C23 | 断言「补上 `interruptedTurnClosers(events)`（offset 36783 / 37040）」 | 不成立 | 该字面量全文仅 1 次、在 offset 514 的 import 别名；实际调用在 `Rn()` 尾 `events:[...a,...r(a)]`；36,783＝`function Ut(`、37,040＝`function Wt(` | 本机实测 |
| C24 | 断言「zod schema 为 `xt`」 | 不成立 | `xt` 由 **schemastery** 构建（非 zod）：`import i from"@deepseek-ai/schemastery"`@600、`function A(e){return i.number().min(1).step(1).default(e)}`@27,782、`const xt=i.object({…})`@27,840；该文件 zod 别名是 `t`（`import{z as t}from"zod"`）；d.ts 同证 `Config: z$1<Schemastery.ObjectS<…>>`@L560 | 本机实测 |
| E9 | 断言「README 引用的 `docs/compatibility.md`、`docs/*.png` 全部指向 `raw.githubusercontent.com/...`」 | 不成立 | `docs/compatibility.md` 是**相对路径**链接 `[docs/compatibility.md](docs/compatibility.md)`（README L200）；仅图片走 `raw.githubusercontent.com`（全文 19 处） | 本机实测 |
| E10 | 断言「564 个唯一键，其中 `gate./…/skill./…` 等前缀已逐条核对存在」 | 不成立（仅前缀项） | **`skill.` 前缀出现 0 次**（`client.js` 全文 `skill.` 子串计数＝0）；技能相关键实为 `ov.skills.*`（实测子串 63 处）／`ev.skill`（3）／`cat.skill`（2）等；564 唯一键本身成立 | 本机实测 + 复核报告 |
| F7 | 断言「工具结果身份 `qt(message)`（client.js offset ≈58240 区间；宿主同构）」 | 不成立 | `client.js` 全文唯一的 `function qt(` 在 76,036（码点 76,012）＝HTTP 明细抓取器；真正的 `toolCallId → source.callId` 解析在**宿主** `lib/index.js` 的 `function qt(`@37,823；客户端是**内联同款回退**（offset 74,149 区） | 本机实测 |
| F8 | 断言「d.ts 中这些字段逐条注明 "Absent on rows folded before the field existed"（L49-51、L66-67、L75-78、L85-86、L155-156、L292-294、L310-311）」 | 不成立（措辞不统一） | 至少五种措辞：①"…before **this** field existed"@L49-51；②"…before **the** field existed"@L66-67、L292-293；③"Never trimmed…／never trimmed, like `cost`"@L72-78、L85-86；④"key absence = an older host…"@L145、L148、L150；⑤"…before the **collection** existed"@L310-311 | 本机实测 |
| H18 | 断言「失败抛 `history rpc failed`（该字符串全文出现 1 次）」 | 不成立 | 出现 **3 次**：UTF-16 74,987 / 75,057 / 75,128（均在 `function Ut(e)` 内） | 本机实测 |
| J4 | 断言「`contextHeaders` 按需内容通道……包内未出现该接口名」 | 不成立 | `HeaderEpochContent` 在 d.ts **出现 1 次**（offset 24,611＝L516，作 `{@link HeaderEpochContent}` 引用），**未定义、未导出** | 本机实测 |

正文中与上表对应的 **14 处**错误数值/符号已就地改掉（对应 12 项；其中 C9 的错值在 2 行各出现 1 次，C24 的同类 zod 别名错值另在 L357 出现 1 次）。

 dsh-context 可复用机制简报

> 对象：本机已安装的 `dsh-context@0.72.0`（DeepSeek Harness / cordis 插件，profile `web`）
> 位置：`%USERPROFILE%\.dsh\profiles\web\node_modules\dsh-context\`（**只读，未做任何修改；未触碰 `%USERPROFILE%\.dsh` 下其他任何文件**）
> 性质：**机制简报**——回答"什么时候该给 Agent 装上下文观测 / 观测哪些量 / token 曲线怎么读 / 压缩事件意味着什么 / 如何非侵入式接入"，不是插件功能说明，不是使用手册。
> 标注约定：**【事实】**＝已在原文件逐条回读校验；**【推断】**＝由证据支撑的推论；**【未取到】**＝本次无法取得，不补默认值。

---

## 0. 先给结论：五条可复用判断

**（0.1）什么时候该给 Agent 装上下文观测**
判据是**问题必须落到"按请求 / 按步"的粒度**。当你能拿到的只有一个"窗口占用百分比"，而要回答的却是"这次请求为什么这么贵 / 模型为什么突然失忆 / 为什么越来越慢 / 压缩到底省了多少"时，才值得装。只想知道"窗口还剩多少"，直接读宿主自带的 token meter 就够——本插件在自身投影缺席时就是这么回退的（§1.4）。第二个判据是**工具输出体积占比大、或会话跨多轮多工具**：这类会话的曲线是锯齿状的，只有按请求拆解才看得出"是谁在长"。

**（0.2）观测哪些量（最小集）**
1. 每次模型请求的**逐类 token 组成**（系统提示词 / 工具 schema / 用户 / 注入 / 技能 / 助手 / 工具结果）；
2. 供应商**上报的实际用量**（uncached 输入、cacheRead、cacheWrite、output）——估算与实际的差额本身是信号；
3. **每请求＝一步**的序号与轮次，否则曲线无法对齐"哪一步"；
4. **压缩 / 剪枝事件及其净回收 token**（§3）；
5. **每步的主动耗时分解**（TTFT / 生成 / 工具执行 / 其他），且必须扣掉"等人决策"的时间，否则工具等待会把归因带偏。
可选增量：跨会话的**每日账本**（用量、请求数、费用、技能加载）、**请求头纪元**（系统提示词与工具 schema 的体积漂移）、**文件操作计数**（读/写/搜索与行数增减）。

**（0.3）token 曲线怎么读**
- **Total 模式**读"构成漂移"——谁在长、长在哪个类别。柱子只升不降 = 压缩没触发，或压缩后立刻被同类内容填回来。
- **Delta 模式**读"这一次比上一次多了/少了什么"。本插件把 `net`（有符号净变化）与 `total`（绝对值之和）分开记（`RequestRecord.stepCount`/`.net`，`lib/index.d.ts` L482-485；计算在客户端 `En()`，`lib/client.js` offset 85649），所以"进得多、出得也多"不会被误读成"涨了"。
- **锯齿是正常的**：工具结果进来（升）、被压缩掉（降）。README 原话："In Delta mode, growth piles up above the baseline and a compaction dives below it"。
- **在压缩点下潜的幅度 = 事件里记的净回收 token**（§3.2），不是被遮蔽节点的毛体积。
- 估算与实际要同时看：估算走固定密度启发式 `ceil(len/4)+4`（§2.3），实际是供应商上报值。

**（0.4）压缩事件意味着什么**
它是"窗口被摘要替换 / 工具输出被剪枝"的时刻，同时是一条**净减少 X tokens** 的记账（`ContextEventRecord.tokens`，`lib/index.d.ts` L487-505）。`count` 是摘要替换掉的消息条数。判读规则：压缩后 2–3 步内又回到压缩前的量级 → 压缩只是延迟问题，要改的是工具输出长度或更早裁剪；`net` 长期为正而占用逼近触发线 → 该调触发线或注入策略。**"压缩"不等于"销毁"**：被替换掉的节点以副本留档（§2.5），事后仍能回答"它当时是什么"。

**（0.5）如何非侵入式接入（五条通用做法）**
1. **只声明最小静态依赖**，其余能力运行时按需取、拿不到就整块静默缺席（§1.1）。
2. **把历史变成"可声明的折叠"**而不是自建数据库：声明"事件流 → 状态"的折叠函数，由宿主决定何时调、存在哪（§1.2）。
3. **重集合拆到按需通道**，主通道只出瘦头（§2.6）。
4. **冷数据回填要带准入、预算与暂停**，并且接受"放弃"（§2.7）。
5. **UI 只挂槽位、偏好只走宿主配置服务**，不自建路由、不改宿主组件（§6）。
兼容性同理：**写在形状容错与能力探测上，而不是版本号分支上**（§5）。

---

## 1. 非侵入式接入机制

### 1.1 宿主半边的插件契约（静态部分）

【事实】`lib/index.js`（68464 字节 / 68460 字符 / 全文仅 15 个换行 / SHA-256 `E817485B289B71DCF93ED6E897F73D62E90630493276B4779EAB020AAFC7516A`）末尾：

```
export{xt as Config,qr as apply,Kr as inject,Gr as name}   // offset 68369
Kr=[`sessionProjections`]                                   // offset 67948
Gr=`dsh-context`                                            // 紧随其后
function qr(e,t){...}   // apply                             // offset 67974
```

对应 `lib/index.d.ts` L598-601：
`export declare const name = "dsh-context"` / `export declare const inject: string[]` / `export declare function apply(ctx: Context, config: Config): void`。

【事实】静态依赖**只有 1 个服务**：`sessionProjections`。其余服务全部在运行时用 `ctx.inject([...], cb)` 动态获取，全文出现 8 处：`['connection']`×5、`['sessionQuery','sessionProjectionCache','sessionPersistence','sessions']`×1（回填）、`['connection','sessions']`×1（detail 路由）、`['systemPrompt']`×1。

【事实】**多数**注册动作裹在 `ctx.effect(fn, label)` 里（如 `'tools.register attribution'`），由宿主在插件卸载时统一回收；〔勘误 2026-10-16〕**但注册投影（`e.sessionProjections.register(` 6 处：68,064/68,101/68,137/68,218/68,266/68,317）、`n.section(`（2 处，首处 63,743）、`agent/pre-step` 钩子（64,282）都不经 `ctx.effect`**——「可统一回收」不是所有注册的全局不变量；`'dsh-context: config forms'`、`'dsh-context: placement'`、`'dsh-context: /context command'` 等标签是客户端侧的同类写法。

### 1.2 拿到上下文快照的真正方式：**声明投影**，不是劫持

【事实】`dsh-context` 不自己去读会话日志，也不包装宿主的快照函数。它做的是**向宿主注册三个"投影"**（`ctx.sessionProjections.register(...)`，注册体由 `Lt()`/`nr()`/`Yt()` 三个工厂产出），由宿主在会话事件流上调用 `apply(state, event)` 完成折叠：

| 投影 key | 工厂 | `init()` | `apply()` | `stateVersion` | index.js offset |
|---|---|---|---|---|---|
| `contextTimeline` | `Lt(e,t)` | `We()` | `bt(e,t,n)` | 28 | `Lt` 35893 / `bt` 19475 |
| `contextHeaders` | `nr(toolOwnerOf)` | `{headers:[]}` | 就地累加，仅认 `request/header` | 1 | `nr` 58095 |
| `contextActivity` | `Yt()` | `{days:{}}` | `Jt(e,t)` | 4 | `Yt` 39677 / `Jt` 38065 |

【事实】`contextTimeline` 的折叠是全部数据的唯一入口。`bt()` 的 `switch(event.type)` 覆盖 18 类宿主事件：`request/header`、`system/message`、`request/context`、`tool/call`、`tool/ptc-dispatch`、`assistant/attempt`、`step/start`、`step/end`、`approval/asked`、`approval/decided`、`user/message`、`developer/message`、`tool/result`、`assistant/message`、`session/end-seed`、`plan/mode`、`compaction/summary`、`compaction/prune`；**`default` 分支原样返回 state**（未知事件安全忽略）。

【事实】真正的 `ctx.on()` 事件钩子只有两个（全文检索 `.on(` 仅命中这两个字符串常量）：
- `internal/get`（`En()`，offset 47398）：在宿主解析 `tools` 服务时拦截一次，给 `tools.register` 套一层包装，记录"每个工具由哪个插件注册"，并在卸载时还原。**这是本插件唯一近似"劫持"的动作，且限定在服务解析层、可逆、带标签。** README 对此的描述是 "the exact plugin watched live from `tools.register()`"。
- `agent/pre-step`（`Er()`，offset 64261，`{prepend:true}`）：给缺 `id` 的消息补 `dshctx-<uuid>`，并返回改写后的消息数组。这是唯一一处**改写宿主流水线入参**的地方。

【推断】之所以不订阅 `session/*` 事件、而用"投影"这种声明式折叠，是为了拿到宿主的三项保证：状态由宿主持久化/缓存（插件进程重启不丢）、按会话隔离、状态变更可被宿主推给前端。依据是 `Lt()` 的返回结构（`stateSchema` + `wire.viewSchema/view` + `stateVersion`）与 `lib/index.d.ts` L144-146 的注释 "key absence = the host half is not composed"（投影键的缺席本身携带语义）。

### 1.3 HTTP 路由：也是"注册"而非自建服务器

【事实】6 条路由全部经同一个助手 `L()`（offset 41787）注册：

```
an(t) = typeof t?.fetch?.register==='function' ? t.fetch.register.bind(t.fetch) : undefined
L(ctx, conn, path, handler, label):
   ctx.effect(() => conn.fetch.register({ path, methods:['POST'], requestBody:'buffered', fetch: handler }), label)
```

调用形态：`ctx.inject(['connection'], c => L(ctx, c.get('connection'), path, handler, label))`。

| 路由 | 注册函数 | index.js offset | 用途 |
|---|---|---|---|
| `/api/dsh-context/attachment` | `mn()` | 43838 | 按 `attachmentId` 从会话日志翻出附件，复制到预览缓存 |
| `/api/dsh-context/balance` | `Nn()` | 50135 | DeepSeek 开放平台余额 |
| `/api/dsh-context/skills` | `jr()` | 65949 | 当前可用技能清单（`SkillInfo`，d.ts L206-215） |
| `/api/dsh-context/fleet` | `yr()` | 62553 | 智能体家族/通讯摘要 |
| `/api/dsh-context/detail` | `Wn()` | 54957 | **重集合按需通道**（§2.6） |
| `/api/dsh-context/backfill` | `Hn()` | 52023 | 触发冷会话投影回填（§2.7） |

若宿主不提供 `connection.fetch.register`，`L()` 直接返回 `false`，对应功能整体静默缺席。
【事实】所有路由返回 `Response.json(value, {headers:{'cache-control':'no-store'}})`（`lr()` 一族）；错误统一为 `{ok:false,error:{code,message}}`。

### 1.4 与官方 token meter 的关系：**只读复用 + 缺失回退**

【事实】客户端读投影的唯一通道是 `Le()`（`lib/client.js` offset 58677）：

```js
function Le(e,t,n){ return typeof e.useProjection==='function' ? n(e.useProjection(t)) : null }
```

| 投影名 | 归属 | client.js offset | 取值映射 |
|---|---|---|---|
| `contextPressure` | **宿主官方** | 151047 / 161596 / 228515 | `Q()` → `{pressureTokens, projectedTokens, contextWindow}` |
| `contextBreakdown` | **宿主官方** | 151075 / 161621 / 228551 | `Je()` → `{systemTokens, toolsTokens, messageTokens}` |
| `tokenUsage` | **宿主官方** | 161647 / 228585 | `Ye()` → `{uncachedInputTokens, outputTokens, cacheReadTokens, cacheWriteTokens}` |
| `contextTimeline` | 插件自有 | 79545 起多处 | `We()` 校验 |
| `contextHeaders` | 插件自有 | 151105 / 292235 | `et()` 校验 |

【事实】README 原文："The headline occupancy and composition read the **same official token-meter projections as the chat composer's context ring** (`contextPressure` / `contextBreakdown`), so the figures always match what the ring tells you."

【事实】**回退链**写在 `sa()`（`lib/client.js` offset ≈161500）：先取 `We(e?.contextTimeline)`；为空则用官方压力值构造头部——`projectedTokens ?? pressureTokens` 作为 token 数，配 `contextWindow` 与 `Ot(e,t)` 百分比，`parts:[]`（组成明细为空）。

【事实】口径声明在 locale key `footer`（`lib/client.js` 内联词典，中文原文）：
> 「Token 数量统计：「估算」与 DeepSeek Harness 内置 tokenMeter 相同的固定密度启发式（约 4 字符 ≈ 1 token）；「实际」为供应商上报用量。」

【可复用判断】要回答"占用多少"，**不要自己算，读官方的压力/分解投影**；只有当你要回答"这份占用由哪些条目组成、每个条目多大"时，才需要自建逐条折叠。

### 1.5 幂等与降级

【事实】客户端注册前先查一次：`Pe(e,slot,id)`（`lib/client.js` offset 58135）用 `e.slots.entries?.(slot)` 遍历，命中 `options.id === id` 即返回 true；`au()` 第一行就是 `if(Pe(e, ru, 'context-jump')) return;`（`ru = 'conversation.chat.assistant-actions'`），**已注册则整个客户端半边早退**。宿主侧所有服务取得都先做 `typeof x.y === 'function'` 鸭子检查，失败即 `return`（`Wn()`、`Hn()`、`$c()`、`P()`、`Cr()`、`Nn()` 等）。

---

## 2. 数据观测机制

### 2.1 记录的量

【事实】`contextTimeline` 的 state 形状见 `lib/index.d.ts` L42-139（`TimelineState`），实现见 `We()`（offset 11279）与各 case：

| 字段 | 内容 | 观测价值 |
|---|---|---|
| `surface: SurfaceNode[]` | 模型可见面上每个节点的 `{seq,time,cat,tokens,imgs,gone,form,name,text,tool,err,skill,calls}`（d.ts L439-457） | 逐条 token 账，`cat ∈ user/inject/skill/assistant/tool` |
| `sums{user,inject,skill,assistant,tool}` / `systemTokens` / `toolsTokens` / `systems[]` | 当前构成；`systemTokens` 取**最后一个 `tokens>0` 的节点**（d.ts L47-51 的 "last nonempty surviving system" 规则） | 与官方 `contextBreakdown` 交叉校验 |
| `requests: RequestRecord[]` | 每次模型请求一行：`{turn,step,time,seq,system,tools,user,inject,assistant,tool,total,prompt,skill,cacheRead,output,activeMs}`（d.ts L459-486） | **按请求/按步的上下文组成 + 供应商实际用量 + 该步主动耗时** |
| `events: ContextEventRecord[]` | `kind ∈ compaction/prune/inject/model/mode`，含 `tokens`、`count`、`sub`、`name`、`detail`、`from/to`、宿主回填的 `fromTurn/fromStep/turn/step` | 窗口"为什么变"的流水 |
| `archived: SurfaceNode[]` | 被压缩/剪枝移除的节点**副本 + `gone`**（d.ts L69-71） | 旧消息留档（§2.5） |
| `cost: SessionCostUsage` | `provider → model → {peak,off} → {uncached,cacheRead,cacheWrite,output}`（d.ts L433-437），**永不裁剪** | 费用估算原始料 |
| `timing: TimingTotals` | `wallMs/ttftMs/genMs/reasoningMs/textMs/toolArgMs/speedTokens/speedMs/calls/toolsMs/toolCalls/tools{}`（d.ts L407-424） | 耗时归因 |
| `spans: TimingSpan[]` | 时序条切片 `{kind,start,end}`，`kind ∈ ttft/reasoning/text/toolarg/tools/other`（d.ts L373-378），上限 2000 | 时间轴可视化 |
| `fileOps: FileOpRecord[]` | 每文件每操作 `{path,kind:read/write/search,tool,err,added,removed,hits,read,parent,program,pattern}`（d.ts L337-367） | 文件活动与行数增减（**从调用参数估计**，d.ts L334-336 明说 "line deltas are estimates read off the call ARGUMENTS"） |
| `humanInputs` / `answers` / `lastUser` / `turnRuns` / `detailRev` | 全会话计数、最后一句话预览（80 字符）、轮次数、明细版本号 | 全会话口径（与裁剪无关） |
| `callNames{}` / `stepStart` / `stepWaits[]` / `stepApprovals{}` / `stepSpans[]` / `stepRequestSeq` / `pendingCodeOps{}` | 折叠过程中的临时槽位；`callNames` 在配对的 `tool/result` 折入时**删除**，所以它只随"在飞调用"增长 | 这是"临时槽位用完即删"的通用写法 |

【事实】独立投影 `contextActivity`：按**宿主本地日键** `YYYY-MM-DD` 记账 `{tokens, requests, cost?, skills?}`（`ActivityDay`，d.ts L186-200；`ContextActivity` L203-205）。日键由 `Rt(instant)` 生成（offset 36,067〔勘误 2026-10-16：原写 37,040 有误，37,040 实为 `function Wt(`〕），`Wt()`（37,040）写入、`Gt()`（37,250）累加。

【事实】**provider id 别名表**（`Ge`，offset 11480）：`deepseek-official→deepseek`、`deepseek-account→deepseek`、`kimi-coding→moonshotai`、`minimax-cn→minimax`、`zai-coding-cn→zhipuai`；`Ke(p)` 解析别名，`qe(p)` 判是否 DeepSeek。⇒ 跨供应商记账必须先归一化 id，否则价格表查不到。

### 2.2 数据源：宿主事件 + 供应商上报，**价格来自外部**

【事实】三类来源：
1. **宿主事件流**（上表绝大多数字段）——自己聚合；
2. **供应商上报用量**：`assistant/message` 的 `data.usage` → `C()`（offset 11689）归一化为非负整数（number 或非空 string 都接受），任一项为 null 就不写 `cost`；
3. **价格**：**不在宿主**。客户端自带 models.dev 客户端（`class Ai extends Error {name='ModelsDevError'}`、`function ji({baseUrl ?? 'https://models.dev', ...})`，`lib/client.js` offset ≈157420 起），运行期取价格表；DeepSeek 的**高峰/非高峰分桶在宿主折叠时就完成**（`Je()` offset 11905 用 UTC 判定：工作日 UTC 1–4 点与 6–10 点之外的时刻记为 `off`；`Ye()` offset 12030 记入对应桶）。d.ts L425-426 给出规则原文："providers without period pricing book everything under `peak`; DeepSeek bills `peak` at list price and `off` at half."

【推断】把"分桶"放宿主、把"定价"放客户端，是为了让 token 账本与价格表解耦：models.dev 价格变动时不需要重折历史 token 账，只重算价格。客户端文案也承认价格可能暂不可得（`stats.costUnavailable`："Model prices are unavailable (retrying automatically)…"）。

### 2.3 折叠起点：分类、定价、以及"防误记"

【事实】不是所有事件都进 surface。分类由 `st(e,t)`（offset 16083）决定：`assistant/message→assistant`、`tool/result→tool`、`developer/message→inject`，其余看 `source.kind`：`skill-invocation`/`skill-catalog` → `skill`，带 `kind/form` 的 → `inject`，否则 → `user`。

【事实】定价是纯启发式，共 4 个入口：
- `re(e)`（offset 1088 区间）＝ `typeof e!=='string'||e.length===0 ? 0 : Math.ceil(e.length/4)+4`，逐段文本；
- `me(e, t=false)`（offset 3365）＝ 内容块数组求和 `pe(e?.content)+4`，`t=true`（忽略空内容）时空内容记 0；
- `he(e)` ＝ `Math.ceil(JSON.stringify(e).length/4)+4`，用于工具 JSON schema 这类结构化体积；
- `ge(e)` ＝ 统计内容块里的 `type==='image'` 数量，写进节点 `imgs`。

【事实】**技能注入被单列，并专门防误记**：`tool/result` 的结果文本里若匹配 `<skill_content name="X">`（提取函数 `_t()`），该节点从 `tool` 类别迁到 `skill` 类别，并额外补一条 `inject/instructions` 事件。d.ts L14-17 写明动机："the wrapper match alone is not trusted, or a `read` of source text quoting `<skill_content name="…">` would book a load" —— 即"读到一段引用了该标签的源码"不能算一次技能加载。另：`Kt(event)`（offset 37,598（`lib/index.js`）〔勘误 2026-10-16：原写 37,250 有误，37,250 实为 `function Gt(`〕）只在消息的 `source.kind === 'skill-invocation'` 时返回技能名，用于 `/name` 调用记账。

【可复用判断】任何"从内容里识别某类注入"的规则，都要有一条**独立的身份判据**（这里是事件字段 + 配对 callId），否则模型读到的源码文本会污染统计。

### 2.4 保留策略（bounded by design）

【事实】`He(e,t)`（offset 10368）是唯一的裁剪点，阈值取自 `DEFAULT_BOUNDS`（d.ts L547-556，可用 config 覆盖，schema 由 **schemastery** 构建、非 zod〔勘误 2026-10-16：`import i from"@deepseek-ai/schemastery"`@600、`function A(e){return i.number().min(1).step(1).default(e)}`@27,782、`const xt=i.object({…})`@27,840；该文件 zod 别名是 `t`，非 `z`〕）：

```
maxRequestSteps: 1500   → requests.length > 上限 → slice(-上限)
maxKeptTurns:    300    → turnRuns > 上限 → Ve(requests, 上限) 整轮跨切，绝不切在轮中间（d.ts L549）
maxEvents:       400    → events → slice(-上限)
maxNodes:        2000   → 单次推送的节点窗口
maxArchiveNodes: 400    → archived 上限
maxFileOps:      400    → fileOps 上限 + fileOpsFloor
spans:           2000   → 常量 Ue=2e3（offset 11266），spans.length > Ue → slice(-Ue)
```

【事实】`turnRuns` 采用**增量维护 + 裁剪时重算**（`S(requests)`），使保留检查保持 O(1)（d.ts L64-67 明说）。
【事实】四个计数器 `cost / humanInputs / answers / timing` **永不裁剪**（d.ts L72-86 逐条注明 "running total over the COMPLETE session log"），所以"总量永远对、明细可能被截"是设计意图，而非缺陷。
【事实】裁剪发生时写"覆盖下限"标记：`archiveFloor`、`fileOpsFloor`、`surfaceFloor`（d.ts L303-309），UI 据此声明"该步构成仅为近似"（locale `browser.approx`；README："the card says so when a step's makeup is only approximate"）。

### 2.5 归档：被压缩掉的旧消息如何留档

【事实】两条路径都以"副本 + `gone`"入 `archived`：
- `pt(e, nodes, goneSeq)`（offset 16870）：`e.archived.push({...node, gone: goneSeq})`；
- `mt(e, seqSet, goneSeq)`（offset 16935）：按 seq 集合从 `surface` 摘除、扣减 `sums[cat]`，再调 `pt()` 归档，返回被摘节点。

【事实】档案两级裁剪（在 `He()` 内，原文已核）：先丢掉"早于最老保留请求"的条目（`archived[n].gone <= requests[0].seq` 的全部丢弃，因为那些步已不在明细里），再把剩余压到 `maxArchiveNodes`，并把丢弃边界写进 `archiveFloor`。

【事实】查询语义（d.ts L300-302）：节点属于请求 R ⟺ `seq < R.seq && (gone === undefined || gone > R.seq)`。即：同一份 `nodes` + `archive` 合并后，可按任意历史请求重建"那一刻的面"。README 对应："Steps older than a compaction are reconstructed from the removed-message archive"。

### 2.6 体量控制：split generation（瘦头 + 按需明细）

【事实】`Lt()` 的线上视图二选一：

```js
wire: { viewSchema: Ft, view: e => t() ? it(e) : ot(e,n) }   // t = () => detailRouteLive
it(e)   offset 15455  → 瘦头：counts/last/detailRev，requests/events/nodes/archive 一律空（d.ts L285）
ot(e,n) offset 16038  → 内联全量：{...nt(e), ...rt(e,t)}
at(e,t) offset 15972  → 明细载荷：{rev: e.detailRev ?? 0, head: it(e), ...rt(e,t)}（d.ts L315-333）
```

【事实】`rt()`（offset 14481）负责"服务窗口"截取：只发尾部 `maxNodes`，但**把早于尾部窗口的 inject/skill 节点钉住一起发**（它们先进上下文、体积小、解释价值高），溢出数量报在 `droppedNodes`，最新未服务节点的 seq 写 `surfaceFloor`（d.ts L295-299）。

【事实】客户端对明细通道做 latest-wins 缓存：按 `rev` 请求、以 `detailRev` 为游标（`rn()`，`lib/client.js` offset 79518）；路由侧还有 4 条 LRU（`i.size<=4`）。

### 2.7 冷数据回填：准入 + 预算 + 可放弃

【事实】`Hn()`（offset 52023）扫描 `sessionQuery.listSessions()`，跳过已有投影的行（`Ln()` 用 `cachedSnapshot(id, ['contextActivity','contextTimeline'])` 判定），其余按需重折日志：
- 读日志 `Rn()` → `sessionPersistence.open(id,'read')`，只读 `events`，并**补上 `interruptedTurnClosers(events)`**（〔勘误 2026-10-16〕该字面量全文仅 1 次、在 `index.js` offset 514 的 import 别名；实际调用在 `Rn()` 尾 `events:[...a,...r(a)]`；原写 36,783/37,040 有误，二者实为 `function Ut(` / `function Wt(`）以保证轮次闭合；
- 折叠 `Bn()`：每 **2000 条事件**一段（offset 50395 的 `W=2e3`）调 `restore(state, chunk, 0, header, inherited)`，最后 `prepare → hydrate → write`；写失败只 `logger.warn`（缓存保持陈旧，不回滚）；
- **准入闸门 `I()`（offset 41444）**：用 `node:v8` 的 `getHeapStatistics()`，仅当 `used_heap_size < heap_size_limit × 2/3` 才放行；重型任务全部串行（`Promise.resolve()` 链），保证同一时刻最多一个；
- **节奏 `Pn`**：`workBudgetMs: 8000` 后暂停 `roundPauseMs: 2000`，会话之间至少歇 `minRestMs: 25`；
- 失败分类：`Vn()` 判定 `SessionFormatUnsupported*` → `logger.debug` 并计入"不可迁移的旧格式会话"，源文件不动。

【可复用判断】"给历史补投影"必须能**被打断、能跳过、能放弃**，并且要有可观测的退出说明（这里是三条 `logger.info`：回填完成 / 堆压力提前停止 / 旧格式跳过）。

---

## 3. 压缩 / 裁剪事件捕获机制

### 3.1 捕获点

【事实】`bt()` 的 `case 'compaction/summary' | 'compaction/prune'`（`lib/index.js` offset 27062 附近；该字符串在 27062 / 27316 / 27441 三处出现）做三件事：

1. 复制 state（COW 白名单含 `events`）并 `E()` 递增 `detailRev`；
2. 若事件带 `shadowedSeqs`（数组）→ 存进两个**待消费槽位**：`pendingShadowedSeqs = shadowedSeqs.filter(Number)` 与 `pendingShadowEventSeq = event.seq`；
3. push 事件记录：`{seq, time, kind:'compaction'|'prune', tokens: data.shadowedTokenCount ?? 0, count: shadowedSeqs.length（仅 summary）}`。

【事实】两个槽位是**同步配对**语义。d.ts L124-131 原文：

> "Seq list of the surface nodes the next replacement will shadow, **armed** by the metering event (`compaction/summary` | `compaction/prune`) and **consumed** by the replacement that must follow it synchronously. The producer's shadow price covers exactly these seqs, which can differ from the replacement's declared range (**pruned replacement nodes keep their own seqs, beyond the range end**)."
> "…**rewrites that event's `tokens` from the gross shadow price to the NET freed amount, so the row matches the drop the trend chart shows.**"

### 3.2 净 token 变化的换算（关键）

【事实】换算发生在紧随其后的替换事件进入 `D()`（offset 17485）时。`D()` 开头取出并 `delete` 两个槽位，随后按两条路走：

- **路径 A：有 `pendingShadowedSeqs`**
  1. `n = mt(e, new Set(seqs), t.seq)` —— 按 seq 集摘除并归档，返回被摘节点；
  2. push 新节点；
  3. 若 `pendingShadowEventSeq` 有效：`gross = Σ n.tokens`，把那条 compaction/prune 事件**改写**为 `tokens = Math.max(0, gross - 新节点 tokens)`（源码 `r.events[i] = {...e.events[i], tokens: Math.max(0, t - a.tokens)}`）。
  ⇒ **事件上记的是"净回收"**，不是毛体积。
- **路径 B：无槽位，只有 `surfaceOp:{op:'replace',startSeq,endSeq}`**（`Ee()` offset 6545 解析）→ 在 `surface` 里定位区间，`splice` 换成新节点，旧节点全量 `pt()` 归档，逐个扣 `sums[cat]`，再 push 新节点。

【事实】系统提示词同走替换语义：`system/message` 分支若带 `surfaceOp`，先过滤 `systems` 中落在替换区间的节点，再 `mt()` 摘除对应 surface 节点，最后追加新系统节点；`systemTokens` 取最后一个 `tokens>0` 的节点（空节点只占位、不清零）。

【可复用判断】"毛体积 − 新体积 = 净回收"必须在**同一次事件处理里同步完成**，并且事件记录本身要被改写；如果分两次异步处理，就会在两次之间暴露出一个"事件已到、替换未到"的不一致窗口。

### 3.3 呈现（趋势图上解释掉坑）

【事实】（`lib/client.js`）
- `Sn(e,t)`（offset 85144）：对每个 `kind ∈ {compaction, prune}` 的事件，找**第一个 `seq >= 事件 seq` 的请求柱**，把事件钉上去——这就是图上的 ✂ 标记。README："**✂ marks the events** — compactions and prunes are pinned to the bar where they happened, so the drops explain themselves."
- `En(e,t)`（offset 85649）：Delta 模式逐类求差，`total = Σ|Δ|`（柱高），`net = ΣΔ`（有符号）；`Dn()`（≈85750）组合 Total/Delta 与"聚焦类别"；`Tn()` 处理 Total 模式的单类聚焦。
- `bn(e)`（offset 84726）：轮次聚合（相邻同 `turn` 合并，填 `stepCount`、累加 `activeMs`），`xn()` 提供 turn→步数反查。
- 事件列表文案：`ev.compaction`＝"压缩上下文（摘要替换 {n} 条消息）"、`ev.prune`＝"剪枝工具输出"；列表里显示的 `tokens` 就是净回收。

【可复用判断】图与表**必须用同一个数**：事件上的 `tokens` 就是柱子下潜的幅度。若实现成"事件记毛体积、图上画净差值"，用户会看到"图掉一大截、事件只写一点点"的自相矛盾——这是这类面板最常见的可信度漏洞。

---

## 4. 集成与清单声明机制

### 4.1 `package.json` 的 `dsh.*` 四个字段

【事实】`package.json` L55-76：

```json
"dsh": {
  "bundle":  { "patch": "./cordis.patch.yml" },                     // L56-58
  "client":  {                                                      // L59-69
    "inject": [ "@deepseek-ai/dsh-api-remotes",                     // L61
                "@deepseek-ai/dsh-client-connection",               // L62
                "@deepseek-ai/dsh-client-locale",                   // L63
                "@deepseek-ai/dsh-client-ui-conversation",          // L64
                "@deepseek-ai/dsh-client-ui-settings",              // L65
                "@deepseek-ai/dsh-client-ui-sidebar-right" ],       // L66
    "platform": "web"                                               // L68
  },
  "compatibility": { "dshReleases": {                               // L70-75
      "0.1.7-rc.2": "compatible", "0.2.0-rc.2": "compatible" } }
}
```

| 字段 | 作用 | 证据强度 |
|---|---|---|
| `bundle.patch = './cordis.patch.yml'` | 声明"装载层补丁文件"，宿主按它把本包作为一行插件插进 bundle | 【事实】文件存在且自述（§4.2）；【推断】宿主读取/合并该 yml 的代码属 `.dsh` 其他路径（按题意不可读）→ **读取端【未取到】** |
| `client.inject`（6 项） | 声明浏览器半边所需的客户端能力包 | 见下方核对结论，映射部分为【推断】 |
| `client.platform = "web"` | 声明客户端半边面向 web 端 | 【推断】语义；【事实】取值 `web`，且与 README 的安装命令 `dsh plugin --profile web add dsh-context`、章节标题 "Install on DeepSeek Harness **web or desktop**" 一致 |
| `compatibility.dshReleases` | 声明兼容两条 release 线 | 【事实】取值；【事实】**两份 lib 代码里 `dshReleases`/`compatibility` 出现 0 次，`0.2.0` 出现 0 次** → 该字段是**纯清单级**，运行期不参与判定（§5） |

**关于 `client.inject` 六项的核对结论（含一处与直觉不符的发现）**
- 【事实】客户端 bundle 的运行时 `require` 集合**只有 4 个模块**：`react`、`react/jsx-runtime`、`react-dom`、`@deepseek-ai/dsh-client-ui-primitives`（全文正则 `=\s*e\(['"\`]…['"\`]\)` 仅命中这 4 个；`lib/client.js` 头部 `window.__ModuleLoader__.load({id:\`dsh-context\`,factory:e=>{…}})` 的 `e` 即该 require）。
- 【推断】因此 `client.inject` 六项**不是 bundle 的模块加载清单**，而是"本插件浏览器半边需要宿主预先装配哪些客户端能力"的清单级声明。以下对应关系支持该读法（右侧为客户端代码实际使用的服务/插槽命名空间）：

| 声明项 | 客户端实际使用 | 证据（client.js offset） |
|---|---|---|
| `dsh-api-remotes` | `ctx.inject(['remote','remote.session'])`；`useProjection` 读投影 | 74698 / 74733；`Le()` 58677 |
| `dsh-client-connection` | `fetch('/api/dsh-context/*')` 六个端点 | 68628 / 76587 / 176449 / 177160 / 179339 / 230451 |
| `dsh-client-locale` | `locale.register('dsh-context',{zh,en})`、`locale.bind('dsh-context')` | 445038 |
| `dsh-client-ui-conversation` | 槽位 `conversation.view`、`conversation.input.overlay`、`conversation.chat.assistant-actions` | 445224 / 445670 / 444931 |
| `dsh-client-ui-settings` | `ctx.inject(['configForms'])`、槽位 `plugins.bundle.config` | 446046 / 446295 |
| `dsh-client-ui-sidebar-right` | `ctx.inject(['sidebarRightTabs'])`、槽位 `sidebar.right.pane.tab`(+`.title`) | 289580 / 289949 |

- 【未取到】宿主对 `dsh.client.*` 的解析实现（在不可读范围内）。

### 4.2 `cordis.patch.yml` 逐行含义

【事实】文件全文（256 字节）：

```
1  # Bundle patch layer: the row loads the package's main entry as the host half
2  # (a plain Cordis plugin); the `dsh.client` declaration makes the web app load
3  # its ./client bundle as the browser half.
4  - insert:
5      - id: dsh-context
6        name: dsh-context
```

- L1-3 注释：补丁层语义——**这一行让本包的 `main` 条目作为宿主半边被加载（就是一个普通 cordis 插件）；`dsh.client` 声明让 web 端去加载 `./client` 作为浏览器半边**。这句话本身就是"一个包同时提供宿主半边与浏览器半边"的官方表述。
- L4 `- insert:` —— 动作是"往 bundle 里插一行"，不是改已有行。⇒ 非侵入。
- L5 `- id: dsh-context` —— 插入行的实例 id。
- L6 `  name: dsh-context` —— 要加载的包名（与 `package.json.name` 相同，宿主据此解析到 `main`/`exports`）。
- 【事实】`package.json` 的 `exports` 提供 `"./client": "./lib/client.js"`，即浏览器半边的落地路径。
- 【推断】L4-L6 的合并规则（插入到哪一层、`id` 是否用于覆盖既有行）无本地可读文档 → **规则【未取到】**，此处只陈述文件字面内容。

### 4.3 其他清单要点（写这类插件时会踩的）

【事实】
- `main: lib/index.js` + `types: lib/index.d.ts` + `type: "module"`（ESM）。
- `engines.node: "^22.19.0 || >=24.0.0"`（本机 node v22.23.2，符合）。
- `peerDependencies`（L90-97）：`@deepseek-ai/cordis ^4.0.4`、`@deepseek-ai/schemastery ^3.18.2`、`@deepseek-ai/dsh-session >=0.1.7-rc.2`、`@deepseek-ai/dsh-client-ui-primitives >=0.1.7-rc.2`、`react ^18.3.1`、`react-dom ^18.3.1`；其中 `dsh-client-ui-primitives`、`react`、`react-dom` 三项在 `peerDependenciesMeta` 里标 `optional: true`（L98-108）。⇒ **最低兼容线在清单层被写了三处**（peer 下限、`dshReleases`、代码常量 `Gn`）。
- 【事实】`devDependencies` 把宿主包**钉在构建基线 `0.1.7-rc.2`**（`@deepseek-ai/dsh-session`、`dsh-session-projection`、`dsh-client-store`、`dsh-client-ui-primitives` 均为 `0.1.7-rc.2`，L111-114），而 `dshReleases` 声明同时兼容 0.2.0 线；`scripts` 里的 `scripts/*.sh` 不在 `files` 白名单内（L40-54 vs L30-39）。⇒ 开发只对着一条线构建，另一条线靠运行时形状容错兜住（§5.2）。
- 唯一运行期依赖 `zod ^4.4.3`（`lib/index.js` 用 `t.object({...}).strict()`（zod 在此文件的别名是 `t`，非 `z`）〔勘误 2026-10-16〕做投影/wire 的 schema 校验）。
- `icon: "icon.svg"`（2180 字节，1024×1024 viewBox）。
- `files` 白名单只有 `icon.svg / locale/*.json / lib/client.js / lib/index.js / lib/index.d.ts / cordis.patch.yml / README.md / LICENSE`。**`docs/` 不在包内**：README 里引用的 `docs/compatibility.md`、`docs/*.png`（首页图、仪表盘图等）中，`docs/compatibility.md` 是**相对路径**链接 `[docs/compatibility.md](docs/compatibility.md)`（实测 README L200），仅图片走 `raw.githubusercontent.com`（全文 19 处）；两者随包均不可得〔勘误 2026-10-16：原写「全部指向 raw.githubusercontent」有误〕。
- **本地化是两套**：`locale/zh.json`、`locale/en.json` 各自只有 `meta.title` / `meta.description`（插件在列表里的名称与描述，zh 为「上下文 (dsh-context)」）；**运行期 UI 词典是内联在 `lib/client.js` 里的两个大对象**（`m`＝中文、`h`＝英文；命名空间式文案键在中国大陆两套词典及同包其他字符串合计 **564** 个唯一键；〔勘误 2026-10-16〕其中 **`skill.` 前缀出现 0 次**（实测 `client.js` 全文 `skill.` 子串计数＝0），技能相关键实为 `ov.skills.*`（实测子串 63 处）／`ev.skill`（3）／`cat.skill`（2）等；原写「skill./… 前缀已逐条核对存在」有误），由 `locale.register('dsh-context', {zh:m, en:h})` 注册（offset 445038）。⇒ 「改 `locale/*.json` 就能改界面文案」是错的。

---

## 5. 兼容机制（一套代码覆盖 0.1.7-rc.2 与 0.2.0-rc.2）

### 5.1 硬门限只有一个版本号

【事实】
- 常量 `Gn = '0.1.7-rc.2'`（offset 56480）——两个 lib 文件里**唯一的版本字面量**。
- `qn(ver)` 解析 `v?major.minor.patch(-alpha|beta|rc(.n))?`，预发布序 `alpha=1, beta=2, rc=3, 正式=4`；`Jn(a,b)` 逐段比较；`Yn(ver, min=Gn)`（offset 56998）返回是否达标。
- `Wr(ctx)`（offset 67586）探测**实机**版本，两条策略：
  1. 首选：对 `Nr = ['@deepseek-ai/dsh-session','@deepseek-ai/dsh-session-projection']` 逐个 `import.meta.resolve` 解析真实路径，若结果落在插件自己目录内（`Vr()` 判定）就跳过——**排除被内嵌的副本**，再逐级向上找该包的 `package.json` 读 `version`；
  2. 兜底：`ctx.get('dshHomePath')('profiles','dsh-context-version-probe.cjs')` + `require.resolve`，对 `['@deepseek-ai/dsh', ...]` 依次探测。
- 探测不到 / 不达标 → `apply()` 走**降级分支**：只注册三个空壳投影（`ir()`/`ar()`/`or()`，由 `J(key, viewSchema, value)` 工厂造，结构为 `{key,stateSchema:rr,init:()=>({}),apply:e=>e,wire:{viewSchema,view},schema,view,stateVersion:1}`，offset 58738）。`contextTimeline` 返回 `{ok:true, unsupported:{current, minimum:Gn}, …全零}`（d.ts L246-251 说明它"Present ONLY when the running harness is below the supported baseline"）。客户端据此弹升级闸门——locale `gate.title`「请更新 DeepSeek Harness 版本」/ `gate.body`「dsh-context 插件支持 DeepSeek Harness v{minimum} 或更新版本。」/ `gate.current` / `gate.minimum` / `gate.orNewer` / `gate.ok`。

### 5.2 "shape-driven"的判定点（共 6 处）

【事实·已核】两个 lib 文件里 `0.2.0` 出现 **0** 次、`dshReleases|compatibility` 出现 **0** 次 ⇒ **没有任何按 release 分支的代码**。兼容性由下列形状/能力判定承担：

1. **按事件类型分派，未知事件安全忽略**：`bt()` 的 `switch` + `default: return e`。
2. **同一语义的两种载体，运行时取先有的那个**：
   - 工具结果身份：**宿主** `lib/index.js` 的 `function qt(`（offset 37,823）解析 `toolCallId → source.callId`；客户端是**内联同款回退**（`typeof e?.toolCallId=='string' ? e.toolCallId : typeof r?.callId=='string' ? r.callId : null`，client.js offset 74,149 区）；〔勘误 2026-10-16〕原写 client.js ≈58240 有误——client.js 全文唯一的 `function qt(` 在 76,036，是 HTTP 明细抓取器。语义：先 `message.toolCallId`，回退 `message.source.callId`；
   - `developer/message` 信封：先 `data.message`，回退 `data`（在 `Kt()` 内，offset 37,598（`lib/index.js`）〔勘误 2026-10-16：原写 37,250 有误，37,250 实为 `function Gt(`〕）；
   - 注入来源名（d.ts L449 称 `injectionSourceName`）：`kind==='agent-instructions'` 时取 `changes[].path` 拼接，否则 `plugin`，再否则 `kind` 原文；
   - 分类 `st()`：事件类型优先，`source.kind` 兜底。
3. **可选字段"缺席即未知"**：`Ee(ev.surfaceOp)` 无则 `null`；`systems / cost / timing / turnRuns / skill / cacheRead / maxOutputTokens / humanInputs / answers / fileOps / spans / archiveFloor / fileOpsFloor / lastUser / stepCount / net` 全部"缺席不写 `undefined`"。d.ts L53-55 给了硬理由：
   > "The projection cache requires plain JSON: a property whose value is `undefined` makes the whole checkpoint unserializable, failing EVERY cache write for the session — including the `title` row that powers the session list after a restart."
   d.ts 中这些字段对「缺席」的措辞并不统一〔勘误 2026-10-16〕，其一为 "Absent on rows folded before the field existed"（更正：①"…before this field existed"（L49-51）；②"…before the field existed"（L66-67、L292-293）；③"Never trimmed…／never trimmed, like `cost`"（L72-78、L85-86）；④"key absence = an older host…"（L145、L148、L150）；⑤"…before the collection existed"（L310-311）；原列表的 L75-78／L85-86／L155-156 属另类措辞，L145／L148／L150 才是「key absence」）。
4. **能力探测代替版本探测**：`Wn()`（offset 54957）只有在 `ctx.inject(['connection','sessions'])` 成功、且 `sessions.get` 是函数时才把 `live = true`；`live` 决定投影走 split（瘦头 + `/detail` 通道）还是 inline 全量（`Lt(t, ()=>a.live)`）。`Hn()` 同样要求 `sessions.prepare`、`sessionProjections.restore|hydrate`、`sessionProjectionCache.write` 齐备才启用回填。⇒ **新宿主多给一个能力就自动升级形态、少给就自动退级，不需要版本号。**
5. **持久化形态版本 `stateVersion`**：`contextTimeline=28`、`contextHeaders=1`、`contextActivity=4`、空壳投影=1。【推断】它是宿主投影缓存的失效键（旧行不匹配即重折）；【事实】该字段确实逐投影存在且取值不同。
6. **线上负载的防御式解析**：客户端对每个 wire 值逐字段校验（`lib/client.js` offset 60592 附近的校验链 `Be(requests) && Be(events) && Be(nodes) && Be(archive) && Ke(systems) && Qe(timing) && Ue(cost)`，再补 `Ve(unsupported)`/`qe(counts)`/`Z(last)`，不合规则重建为空壳并保留 `ok:true`），不合规时的用户可见后果是明确的提示文案：`browser.noHeader`、`browser.headerMetaOnly`（"此环境不支持按需读取头部内容"）、`browser.approx`、`browser.noEpoch`、`browser.missingLive`。

【可复用判断】**兼容要写在"形状"和"能力"上，版本号只保留一个用途——最低可用门限。** 一旦开始写 `if (version >= '0.2.0')`，就要维护 N 个分支 × M 个宿主；而按形状读 + 按能力探测，新宿主的差异会自动落进"可选字段"或"缺失能力"两个桶里。

### 5.3 与二手锚点的差异（以文件为准）

| 二手说法 | 文件事实 | 结论 |
|---|---|---|
| 版本 0.72.0 | `package.json` version `0.72.0`；两个 lib 文件头部注释 `v0.72.0 @built 2026-10-15T07:49:22+00:00 @commit ca89acfd9384` | 一致 |
| 非侵入式包装 | 一致：静态只声明 1 个服务；其余为 `ctx.inject` / `ctx.on` / `sessionProjections.register` / `connection.fetch.register` / `systemPrompt.section`，且都裹在 `ctx.effect` 内可回收 | 一致（补充：`internal/get` 拦截 `tools.register` 是唯一近似劫持，可逆） |
| **"劫持上下文快照"** | 未发现任何对宿主快照函数的包装或改写。真实做法：**注册投影**（宿主调 `apply`）+ **只读官方投影** + **缺失时回退官方压力值**（`sa()`）+ **冷会话回填** | **与事实不符，按文件更正** |
| 记录各角色 token 消耗历史 | 一致：`surface/archived` 逐条 + `requests` 逐请求 + 5 类 `sums` + `systemTokens/toolsTokens`，且 `skill` 单列 | 一致 |
| 捕获 compaction 压缩事件 | 一致：`compaction/summary` / `compaction/prune` 分支 + `pendingShadowedSeqs` 净额换算 + 事件 `tokens` 被改写为净回收 | 一致 |
| UI 五个入口＝侧边栏一级面板 / Context tab / Fleet tab / `/context` 命令 / Preferences 卡 | README 的 **"Use it"表格确实写着 "Five surfaces"**；但 README 正文另有一节把**右侧栏 Context 面板**单列为一个独立表面（"the same dashboard as a right-sidebar tab"）。代码层面实际有 **9 个挂载点**（6 个用户可见入口 + 3 个辅助挂载） | **五入口只是 README 表格的口径，代码层面不完整**（§6） |
| `dsh.bundle.patch=./cordis.patch.yml` | 一致（L57） | 一致 |
| `dsh.client.platform=web` | 一致（L68） | 一致 |
| inject 六项（api-remotes / client-connection / client-locale / client-ui-conversation / client-ui-settings / client-ui-sidebar-right） | 一致，**顺序也相同**（L61-66） | 一致（补充：bundle 运行时只 require 4 个模块） |
| `dshReleases` 兼容 0.1.7-rc.2 与 0.2.0-rc.2 | 一致（L71-74）；但运行期不读该字段 | 一致 + 补充 |

---

## 6. UI 承接机制（每个入口挂在哪个扩展点、注册符号是什么）

【事实】客户端半边契约（`lib/client.js` offset 446470）：
`t.exports = { name: 'dsh-context', inject: ['slots','locale'], apply: au }`。
`apply = au()`（offset 444986）内部顺序：注册词典 → 建 i18n helper `Ll()` → `Ht()`（远端）→ 配置 store `Ms()` → 头部缓存 `Ls()` → 各面板组件 → 逐项挂槽位。

| # | 入口 | 宿主扩展点 | 注册调用 / 关键符号 | 门控条件 | client.js offset |
|---|---|---|---|---|---|
| 1 | **Context Insights 一级面板** | 槽位 `main` + 槽位 `sidebar.panellist` | `As(e,t,n,r,i)`：`slots.inject('main', ()=>slots.register({name:'main', key:'dsh-context', locale:i}, n))`；`slots.inject('sidebar.panellist', ()=>slots.register({name:'sidebar.panellist', id:'dsh-context', order:20, label:()=>r('ov.title'), locale:i}, e=>createElement(T,{size:e.size})))`；两处挂载都由 `Os(store, ()=>insightsEntry()==='show', mount)` 订阅式挂载/卸载 | 偏好 `insightsEntry === 'show'` | `As` 224258；`Os` 224025 |
| 2 | **Context tab** | 槽位 `conversation.view` | 在 `Fl()` 的 `tab` 分支：`slots.inject('conversation.view', ()=>slots.register({name:'conversation.view', id:'context', order:20, locale:'dsh-context', label:()=>t('tab.context')}, render))` | `Pl(e) = defaultPlacement() !== 'sidebar'` | `Fl` 329771；`Pl` 329716；register 445224 |
| 3 | **Fleet tab** | 槽位 `conversation.view` | `Il(e,t,n,r,i)`：`Os(t.store, ()=>Pl(t) && t.fleetTab()==='show', ()=>[slots.inject('conversation.view', ()=>slots.register({name:'conversation.view', id:'fleet', order:30, locale:i, label:()=>r('tab.fleet')}, n))])` | 偏好 `fleetTab === 'show'` **且** `Pl()` | `Il` 330156 |
| 4 | **右侧栏 Context 面板** | 服务 `sidebarRightTabs` + 槽位 `sidebar.right.pane.tab` + 槽位 `sidebar.right.pane.tab.title` | `$c(e,t,n,r)`：`ctx.inject(['sidebarRightTabs'], s => { s.sidebarRightTabs.register({id:'dsh-context', kind:'dsh-context', title:()=>n('tab.context'), guide:[{order:20, title:()=>n('tab.context'), description:()=>n('sidebar.guideDescription'), icon:w}]}); s.slots.inject('sidebar.right.pane.tab', ()=>s.slots.register({name:'sidebar.right.pane.tab', key:'dsh-context', locale:r}, e=>t({...e, host:'sidebar'}))); s.slots.inject('sidebar.right.pane.tab.title', ()=>s.slots.register({name:'sidebar.right.pane.tab.title', key:'dsh-context'}, E(n))) })`；所有注册函数先收集进数组，异常时统一回滚 | 服务存在 + `register` 是函数 | `$c` 289580；`sidebar.right.pane.tab` 289949 |
| 5 | **`/context` 斜杠命令** | 服务 `inputTriggers` | `P(e,t)`：`ctx.inject(['inputTriggers'], i => i.get('inputTriggers').registerSource({trigger:'/', name:'context', order:1, candidates, onPick, matchEnter}))`；常量 `M='context'`、`N='/context'`（offset 46056）；`candidates` 仅在 `position==='leading'` 且 query 为 `context` 前缀时返回 `{name, label:t('cmd.label'), icon:w, section:t('cmd.section'), description:t('cmd.desc')}`；`onPick` 置会话级弹窗 store（`O(sessionId).set(true)`）并记跳转锚点 `A(sessionId,{kind:'span',span})`；`matchEnter` 处理裸 token `'/context'` | `registerSource` 是函数 | `P` 46085；`inputTriggers` 46112 |
| 6 | **Preferences 卡** | 服务 `configForms` + 槽位 `plugins.bundle.config` | `ctx.inject(['configForms'], e => { const i=e.configForms; if(!i \|\| typeof i.get!=='function' \|\| typeof i.whileServed!=='function') return; ctx.effect(()=>r.attach(i.get('dsh-context')), 'dsh-context: config forms'); ctx.effect(()=>i.whileServed(['dsh-context'], ()=> e.slots.inject('plugins.bundle.config', ()=> e.slots.register({name:'plugins.bundle.config', key:'dsh-context', locale:'dsh-context', inject:d}, e=>createElement(Ds(n),e)))), 'dsh-context: plugins-page card') })`，其中 `d = ()=>({hooks:{contextSettings: r.store}, set:(k,v)=>r.set(k,v)})` | `configForms` 齐备（`get` + `whileServed`），否则整卡缺席 | `configForms` 446046；`plugins.bundle.config` 446295；store `Ms()` 225739 |
| 7 | **助手消息跳转按钮** | 槽位 `conversation.chat.assistant-actions` | `slots.inject('conversation.chat.assistant-actions', ()=>slots.register({name:'conversation.chat.assistant-actions', id:'context-jump', order:20, locale:'dsh-context'}, render))`；组件 `hl(e,n)`：点击 → `nl(sessionId, anchor)` 写待跳转（`el` Map + `tl` 订阅者 + `rl` 订阅 + `il` 取用），再 `al(e)`（`e.get('sidebarRight').openTab.call(t,'dsh-context')`）成功即开侧栏，否则 `ol(n('tab.context'))` 兜底 | 幂等：`Pe(e, slot, 'context-jump')` 已存在则整个 `au()` 早退 | 444931；`hl` 302776；`al` 290484 |
| 8 | **`/context` 弹窗（overlay）** | 槽位 `conversation.input.overlay` | `slots.inject('conversation.input.overlay', ()=>slots.register({name:'conversation.input.overlay', id:'context-modal', order:10, locale:'dsh-context', inject:(sessionId='')=>({hooks:{contextModal: O(sessionId)}})}, render))`；`O(sessionId)` 是按会话隔离的极简 store（`{subscribe,getSnapshot,set}`，缓存 Map 在 offset 45736，`function O(` 在 45750）；组件内 `E()` 消费斜杠 token：`ctx.get('sessions').scope(id).bail(id,'slash/input-consume-token',{guard})`（offset 151260 区间） | 槽位挂载即生效 | 445670 |
| 9 | 样式 | `document.head` | 18 个 `<style data-plugin="dsh-context" data-plugin-css="dsh-context/<name>.css">` 内联注入，注入前用 `document.querySelector('style[data-plugin-css=…]')` 去重；18 个 id：`base, browser, stats, trendChart, stackedBar, events, overview, requestDetail, fileCard, fleet, agentGraph, jump, modal, settings, attachments, detailSections, dateRange, tailwind` | — | 18 处 `data-plugin-css=` |
| 10 | 只读远端历史 | 服务 `remote` + `remote.session` | `Ht(e)`：`ctx.inject(['remote','remote.session'], …)`；取老内容用 `Wt(sessionId)` 组 RPC `{address:{kind:'session',sessionId}, throughSeq, beforeSeq}`，失败抛 `history rpc failed`〔勘误 2026-10-16〕实测出现 **3 次**：UTF-16 offset 74,987 / 75,057 / 75,128，均在 `function Ut(e)` 内；原写「1 次」有误 | 服务存在 | `Ht` 74698；`remote.session` 74733 |

【事实·可复用的接法细节】
- **一切 UI 都走"槽位 + 服务"，没有一条自建路由接管界面**；连"打开侧栏"也是先请求宿主服务（`sidebarRight.openTab`），失败才退化为切标签。
- **唯一的 DOM 操作在兜底路径上**：`ol(label)`（offset 290625）遍历 `document.querySelectorAll('button[role="tab"]')`，按 `textContent.trim() === label` 找标签并 `click()`。⇒ 这是"宿主没给 API 时，用可见文案当锚点"的应急写法；**代价是它绑定了界面语言**（中文界面下必须匹配"上下文"）。可复用的正确姿势是：优先服务 API，DOM 兜底只作为最后一级、且要接受它可能失败。
- **面板组件通过槽位 props 拿到宿主的 hooks**：`Le(e,name,map)` 依赖 props 上存在 `useProjection`；`Ie(e)` 依赖 `props.useChat(s=>s.legacy)?.nodes`；modal 通过注册项的 `inject` 暴露 `hooks.contextModal`；设置卡通过 `inject` 暴露 `hooks.contextSettings` + `set`。⇒ **插件不 import 宿主的 React store，而是由槽位把 hooks 注入进来**——这是"UI 承接"能跨版本存活的关键。
- **偏好不自建存储**：11 项设置（`lib/index.d.ts` L229-243：`defaultPlacement / defaultGranularity / defaultTrendMode / defaultDeltaBase / defaultToolSort / defaultFileSort / insightsEntry / defaultDurationCurve / fleetTab / promptPrefix / promptSuffix`）全部走 `configForms.get('dsh-context')`，读写由宿主配置服务负责；只读环境收到 `writable:false` 时显示 `settings.readOnly`。d.ts L216-217 明确这就是"Host Config schema 与 Client 设置表单的唯一共享声明"（`Config = Partial<FoldBounds> & Partial<PluginSettings>`，d.ts L559）。
- **跨会话视图用宿主的会话/工作区 hooks**：`Sa(e)=xa(e.useSessions)`（offset 168135）、`Ca(e)=xa(e.useWorkspaces)`（168175），其中 `xa(e)`（168046）是安全调用包装 `typeof e!=='function' ? null : try{ e(e=>e) }catch{ null }`，配 `wa()`（168217）把 `useWorkspaces().items[].{title,sessionIds}` 映射成"sessionId → workspace 名"。⇒ 列表、分组这类"宿主已有的信息"不重复实现。
- **系统提示词扩展点**：`Cr()`（offset 63597）通过 `ctx.inject(['systemPrompt'])` 注册两个 section——`dsh-context:prompt-prefix`（`order = getSectionOrder('HARNESS_IDENTITY') - 1000`）与 `dsh-context:prompt-suffix`（`order = getSectionOrder('DEPLOYMENT_PERSONA_SUFFIX') + 1000`），`interpolate:false`，内容为设置里的自由文本。⇒ README 说"Edits apply from the next turn"，因为它是**拼进宿主的提示词装配**，不是插件自己前后缀。

---

## 附录 A. 取证方法与可复核性

- 源目录**只读**：全程未对 `%USERPROFILE%\.dsh\` 下任何文件做写操作，也未读取该插件目录以外的内容。
- 为便于检索，把 `lib/index.js`、`lib/client.js`、`lib/index.d.ts` **复制**到 `<E盘>\Temp\dsh-context-work\` 分析（复制后 SHA-256 与原件逐字节一致）：
  - `index.js` 68464 字节，SHA-256 `E817485B289B71DCF93ED6E897F73D62E90630493276B4779EAB020AAFC7516A`
  - `client.js` 454596 字节，SHA-256 `6B36132F38F9C922CDBE8DCDAD80CF49FC9CF29E819FC255458D25298C5B7CDE`
- 【事实】**行号在本包中不可用作定位**：`lib/index.js` 全文只有 15 个换行符（68460 字符），`lib/client.js` 只有 20 个换行符（446584 字符）——都是打包产物，绝大部分代码挤在同一行。因此本简报的锚点统一为「**文件 + 符号名 + 字符偏移**（UTF-16 码元＝JS 字符串 index）〔勘误 2026-10-16 口径声明：`index.js`／`client.js` 的偏移是 UTF-16 码元，不是码点、不是字节；`client.js` 码点 446,559／码元 446,584／字节 454,596（25 个代理对），按码点复核会整体漂移 -24/-25，例 `function Le(` 码元 58,677／码点 58,653；`index.js` 无代理对故两口径相同〕」；偏移已逐条用原文子串回读校验。`lib/index.d.ts` 是唯一保留正常行号的文件，故其引用用 L 行号。
- 【未取到】`lib/index.js.map`、`lib/client.js.map`：两个 .js 文件末尾都引用 sourcemap，但目录内与 `files` 白名单都没有该文件 ⇒ 无法还原原始源码与真实函数名；本文函数名均为打包后的标识符（**这些标识符在升级到其他版本后必然变化，引用时请连同符号语义一起带上**）。

## 附录 B. 未取到清单（明确声明，不补默认值）

1. 宿主对 `dsh.bundle.patch`、`dsh.client.inject`、`dsh.client.platform`、`dsh.compatibility.dshReleases` 的**读取与执行代码**——位于 `%USERPROFILE%\.dsh` 其他路径，按题意不可读。本文对这些字段"作用"的描述均据文件字面 + 本插件代码用法反推，已标【推断】。
2. `cordis.patch.yml` 的 `insert` **合并规则**（插到哪一层、与既有行冲突时谁赢）——无本地可读文档。
3. **逐 release 兼容矩阵与验证方法**——README 指向仓库内 `docs/compatibility.md`，该文件不随 npm 包发布。
4. `package.json` 中是否存在本次未列出的其他 `dsh.*` 扩展字段语义——包内只有上述四个字段，扩展语义无从判定。
5. 18 条内联 CSS 的**逐条内容**——均在 `lib/client.js` 内联字符串中；本次只统计了 id 与数量，未逐条抄录。
6. `contextHeaders` 投影的**按需内容通道**由宿主哪条接口提供——客户端只在 `browser.headerMetaOnly`（"此环境不支持按需读取头部内容"）里承认该通道可缺失，〔勘误 2026-10-16〕该接口名 `HeaderEpochContent` **在 d.ts 出现过 1 次**（offset 24,611＝L516，作 `{@link HeaderEpochContent}` 引用），但**未定义、未导出**；原写「包内未出现该接口名」有误。
7. `lib/client.js` 对宿主 UI 组件树的其他假设（除已列的 10 个扩展点之外）——未做穷举检索。

## 附录 C. 一句话复用清单

1. 静态只声明 1 个服务（投影注册服务）；其余 `ctx.inject` 动态取，拿不到就整块静默缺席，所有注册动作裹 `ctx.effect` 以便回收。
2. 历史 = 声明式投影（`init` + `apply(state,event)` + `stateVersion`），交给宿主持久化；未知事件 `default` 原样返回。
3. 占用百分比读官方投影，组成明细才自建；官方值在自建投影缺席时做回退基座。
4. 净变化要在**事件**上记（毛体积 − 新体积）并在同一次处理里改写事件；图上把事件钉到"第一个 seq ≥ 事件 seq"的柱子，图与表同源。
5. 被移除的节点以**副本 + `gone`** 留档，并给 `archiveFloor`/`fileOpsFloor`/`surfaceFloor` 这类"覆盖下限"标记；永不裁剪的总量计数器与会被裁剪的明细分开存。
6. 重集合走 `/detail` 按需通道（latest-wins 游标），主通道只发瘦头；尾部窗口外把 inject/skill 节点钉住一起发。
7. 冷数据回填带堆准入 + 工作预算 + 暂停 + 可放弃 + 三档日志结论。
8. UI 只挂槽位（`main` / `sidebar.panellist` / `conversation.view` / `conversation.input.overlay` / `conversation.chat.assistant-actions` / `sidebar.right.pane.tab`(+`.title`) / `plugins.bundle.config`），hooks 由槽位 props 注入；打开别的面板先请求宿主服务，DOM 兜底是最后手段。
9. 偏好走宿主 config 服务（含 `writable` 只读分支），不自建存储。
10. 兼容写在形状容错（多载体取先有的那个、可选字段缺席即未知）+ 能力探测（`typeof fn==='function'`、`ctx.inject` 是否成功）+ 一个最低版本门限上；**不写版本分支**。
