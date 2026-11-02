# LoveAI v2 工程审查结果（WorkBuddyAI + Deepseek-V4.1-Flash）

- 审查时间：2026-11-02 20:25 起，耗时 41m1s
- 模型：Deepseek-V4.1-Flash（WorkBuddyAI V5.9.4，工作空间 LoveAI-v2）
- 工程路径：F:\LoveAI_Portable\LoveAI-v2
- Token 消耗：8.53（Deepseek-V4.1-Flash 计费单位）

---

核查已完成。以下结论全部来自实测（读代码、跑测试、跑真实生成、查数据库、探测窗口），不采信既有报告的结论。

先说结论

主链路"代码是通的"，但"状态是假的"：回复生成实测能出中文（本地 llama.cpp，首次 41.5s、后续 0.9–5.8s），可三条候选同质、关系阶段恒为"陌生人"、记忆几乎不写。交付件（exe）比代码旧 3 天。

## P0 致命问题（不修不能用）

### P0-1｜关系状态是全局单例，且永不更新 → 所有回复按"陌生人/好感 0"生成

证据：services/game_system.py 的 GameSystem 无 person_id、无落盘，get_game_system() 全局单例；record_interaction()（唯一会加好感的方法）全仓无生产调用方。实测 affinity=0, stage=stranger，get_dialogue_context() 恒返回「当前关系阶段：陌生人 好感度：0/100」。llm_gateway.chat() 每次都会把它追加到 system_prompt 末尾，chat_assist 的延迟建议也因此恒为「3-15 分钟／刚认识，秒回显得太饥渴」。

影响：对已经处了两年的对象，AI 仍按"刚认识"的分寸写话；切对象串味；重启归零。且与 UI 展示的 18 维好感度（DB current_affection，按人持久化）是两套真相。

修：用 current_affection.total 按 person_id 反推 stage 注入，废弃或桥接 GameSystem；这一步做完，"回复像不像认识她的人"会有质变。

### P0-2｜策略推荐器的降级分支自己会崩（已复现）

证据：注入 get_strategy_recommender 抛错后，generate_replies 直接 UnboundLocalError: cannot access local variable 'current_state'。因为 current_state/emotion_result/glide_result/deception_result/compass_result 全定义在同一个 try 内，except 只补了 recommended_ids，随后 ctx = {...} 仍引用它们。

影响：推荐器一旦不可用，"用默认策略"这条兜底本身崩；上层 _chat_assist_to_overlay 用 logger.debug 吞异常 → UI 只显示「代聊服务暂不可用（LLM 未接入或全部降级失败）」，把人往错误方向引。

修：try 前先给 5 个变量赋 {} 默认值（约 20 行，优先级最高的低成本修复）。

### P0-3｜三条候选实际同质（核心卖点不成立）

实测输入「今天好累啊，加班到九点」，输出：辛苦了，加油哦！ / 辛苦了，希望你今天休息好了。 / 辛苦了，明天早点回家休息吧。 —— 三条同开头、同语义，只换后半句；critic_loop 三条全 passed（它只查空/长度/复读/泄漏，不查差异度）。另外推荐器只出了 2 条（safe/push），第 3 条是按战术库顺序补位。

修：生成后加相似度闸（最长公共前缀或字符级 Jaccard > 0.6 即带批评重做）；三条应按"意图"分化（安慰/推进/试探）而非"语气"分化。

### P0-4｜「填入微信」不校验当前会话对象，可能粘错人或群

证据：wechat_service.fill_text() 与 adapter_41.send_message() 都是 SetForegroundWindow(微信主窗) → pyperclip.copy → keybd_event(Ctrl+V)，没有"当前打开的聊天是不是目标联系人"的校验，粘贴后也不回读输入框确认。

影响：恋爱话术粘进工作群/另一个对象，是社死级事故。

修：粘贴前读窗口标题或 OCR 当前会话名与 person.nickname 比对，不一致就只进剪贴板并提示；粘贴后回读校验。

### P0-5｜打包件落后代码 3 天

证据：dist/LoveAI_final/LoveAI/LoveAI.exe = 10-30 03:41；而 app/application.py = 11-02 19:52、app/service_facade.py = 11-02 15:41。

影响：现在发出去的 exe 不含 11-01～11-02 的全部修复（含"二轮半修项"）。所谓"E2E 全绿"是对源码，不是对交付件。

## P1 重要问题（影响体验）

### P1-1｜记忆系统"能写，但几乎不写"

实测 long_term_memory 全表 6 行，对应 324 个对象、13,389 条消息，其中 5 行是今天 19:38–20:37 测试期写入的。根因之一是 dogmaster_orchestrator._write_memory() 靠 self._memory，而 chat_assist 调的是无参 get_dogmaster_orchestrator() → memory_recaller=None → 该函数每次都提前 return；代码注释声称"facade 构造时已注入"，实际 facade 里根本没有 dogmaster 相关代码。

### P1-2｜记忆召回是字面重合，且每轮都渲染 5 个空桶

MemoryRecaller 用"单字+二元组"做关键词打分，MIN_SCORE=1 → 只共享一个内容字就算命中，噪声记忆也会被注入；render_prompt_block 对空桶一律输出「-（无相关记忆）」，即每次 prompt 固定多出 5 行空段。

### P1-3｜「预期=后续事件概率+后果严重程度」没有真正实现

outcome_prob 与 risk_level 直接取 STRATEGY_LIBRARY 里的常量字符串（实测三次完全一样：「经验：对方70%会正常回复 / 关系不变 / 不会出错」），只加了个 outcome_prob_empirical=True 标记。代码里已如实标注"非按对话内容实时计算"——即这个设计目前是文案，不是算法。

### P1-4｜策略学习回路是死的

strategy_history.record_choice() / update_outcome() 只在 scripts/ 和根目录测试脚本里被调用，生产代码从不写入 outcome。于是推荐器第 3.4 段"用户选过且效果好 +2 / 效果差 −2"永远不触发；UI 也没有"她回了/没回"的标记入口。

### P1-5｜实时监听没有真正启动

WechatVisionMonitor.start_monitoring() 受 wechat.vision_monitor_enabled 控制，而 config.json 里没有这个键（默认 False）；WeChatRealtimeMonitor 只 new 从不 .start()；WechatDetector 无任何实例化。所以"对方发消息→自动生成"没实现，实际是手动粘贴（这个降级是诚实的，但对外表述要对齐）。

### P1-6｜分析链路白烧 3 次 LLM，产出被丢弃

_run_analysis 内部已调 _chat_assist_to_overlay() 生成 3 条风格回复（实测 25.5s），但 UI 的 _extract_reply_candidates() 优先取 reply_candidates（纯文本），并把「预期」小字清空 → 那 3 条被丢掉，用户还得再点「生成回复」再烧 3 次。一次完整操作 = 6 次模型调用。

### P1-7｜工作区里有明文 GitHub Token

_gh_tok.txt 是真实 ghp_ 开头 40 字符 token，未被 .gitignore 覆盖（好消息：git log -S"ghp_" 显示从未进过历史）。一旦 git add -A 或整目录打包分发就泄漏。

### P1-8｜venv 不可移植（"解释器路径失效"确认成立）

.venv/pyvenv.cfg 的 home 指向 E:\DoubaoCache\sandbox_runtime\...，且 .venv/Scripts/ 下没有 python DLL → 现在能跑，是因为那套沙箱 Python 还在 E 盘。沙箱一清理，整个 venv 报废，start.bat 直接起不来。

### P1-9｜测试套件跑不完（与"34 条失败"的口径澄清）

2535 条用例，两次全量运行都在 ~47% 处被真实外网请求阻塞（pytest-timeout dump 停在 urlopen → ssl.read）。分组实跑结果：核心链路相关 205 条全绿；原"34 条预存失败"指向的 free_router/price_gate/runtime_paths 五组 127 条全绿——这条已知问题已经过时了。

## P2 优化建议

- **模型冷启动**：首次生成 41.5s（加载 GGUF），之后 0.9–5.8s；llm.auto_unload_timeout=300 意味着闲置 5 分钟就再付一次 40s。建议启动时预热或延长 unload。
- **仓库卫生**：services/ 下 48 个 .bak、根目录 122 个 _*.py/_*.txt 临时脚本。chat_assist.py 有 10 个备份、service_facade.py 有 15 个，改错版本的风险高于收益。
- **疑似孤立模块**：memory_distiller / realtime_feedback / task_state_machine / voice_emotion / model_race 在 app/ 与 services/ 均无调用方。
- **数据落盘**：data/loveai.db 是明文 SQLite（sqlite3 直开可读全部聊天内容）。这类产品建议至少提供"本地库加密"开关。
- **记忆抽取质量**：把「嗯嗯，我家宝贝最棒了」标成 家庭相关，纯关键词误判；建议加否定词与上下文窗口。

## 五个审查重点的直接回答

- **主流程通没通**：接口层通（UI→facade→服务全在，核心测试绿）。真正的断点是"对方发消息"这一步——没有实时监听，靠手动粘贴；以及 P0-4 的粘错人风险。
- **记忆系统**：写入侧断（P1-1，dogmaster 未注入 memory）、读出侧通但噪声大（P1-2）。重启后还在——SQLite 持久化 + 后台 consolidate_memories/apply_decay 已接调度，不会丢；问题是本来就没存进去多少。
- **回复质量**：三条差异度不达标（P0-3 已实测）；「预期=概率+后果」是写死的常量（P1-3）；策略推荐器 v3 确实接入了主链路（_gather_inputs 里三重闸门 + 能量类去重都在跑），但它的降级分支会崩（P0-2），且历史学习段永不生效（P1-4）。
- **微信接入**：剪贴板 + Ctrl+V（pywechat127 未安装，实际走 pyperclip + keybd_event 降级），不自动回车；实时监听未启动（P1-5）；封号风险控制主要在导入侧（本地 DB 解密 = 零风险，UI 自动化导入有限速），发送侧因为不是 API 调用，风险低但"粘错窗口"的风险高。
- **已知问题复核**：venv 失效——确认（P1-8）；transformers 确实没装，但 L2 走 llama.cpp 实测可用；ollama 实测 11434 端口可连通且有 loveai-qwen05b（"连接失败"疑为陈旧结论）；34 条失败——三组已全绿（P1-9）。

## 总体评价

距离"用户拿过来就能用"：单机自用已经可用——建对象→导入（4.x zstd 解密那条已解决）→粘贴消息→生成→填入，全链路能走完，本地模型能出像样的中文。但要交付给陌生用户，还差三件事：**交付件是旧的、关系状态是假的、候选是重复的**。

最该先修的 3 件事：

1. **把关系状态接上真实好感度（P0-1）**——这是"回复像不像认识她的人"的总开关，改一处、全线受益。
2. **给「填入微信」加对象校验（P0-4）**——成本低，但这是唯一会造成不可逆社交损失的点。
3. **给三条候选加差异闸（P0-3）**——核心卖点，不修等于没有"3 选 1"。

配套：P0-2 顺手改（20 行），然后用当前代码重打包（P0-5），否则前面修的都发不出去。

---

本次核查产生的临时文件（如需清理请告知）：_audit_gather_fallback.py、_audit_llm_probe.py、_audit_llm_latency.py、_audit_reply_quality.py、_audit_pytest_full.txt、_audit_pytest2.txt。审查过程中写入的临时记忆已删除，long_term_memory 仍为 6 行。
