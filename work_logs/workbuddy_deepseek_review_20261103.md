# WorkBuddy + DeepSeek 审查 LoveAI-v2 结果存档（2026-11-03）

- 审查时间：2026-11-03 20:23 ~ 20:36（GUI 实测）
- 执行方式：WorkBuddyAI（V5.9.4）→ Deepseek-V4.1-Flash 模型 → 打开 LoveAI-v2 空间 → 粘贴审查 prompt（docs\WorkBuddy_DeepSeek审查prompt_20261030.md，1444 字符）→ 深度思考 4m20s → 按 P0/P1/P2 输出
- 模型消耗：◇3.63（Deepseek-V4.1-Flash）
- 审查方法（DeepSeek 自述）：全量复查、并行核查五个重点区域的实际代码状态（不复用三轮结论，逐项取证）、按 P0/P1/P2 输出、每条附证据（文件:行号）与置信度

---

## P0 致命问题（不修不能用）

### P0-1 「填入微信」的对象校验被适配器分支旁路（P0-4 名存实亡）
- 证据：wechat_service.py:1081-1090 适配器分支直接 `adapter.send_message(text)` 并 return True，早于 :1127 的 `_verify_target_chat(target_nickname)`；adapter_41.py:257-286 的 `send_message` 无 target_nickname 参数、无昵称比对，只 SetForegroundWindow→pyperclip→Ctrl+V。UI 虽已传昵称（main_window.py:2913、service_facade.py:3894），但适配器路径直接忽略。
- 影响：`_mode=="adapter"`（:177，适配器可用时即为该模式）时，校验逻辑成为死代码——亲密话术会粘进"当前打开的任意会话"输入框，用户一回车即发错人/群，属社死级事故。
- 建议：把 `_verify_target_chat` 前移到适配器分支之前；或给 `adapter_41.send_message` 增加 target_nickname 并在粘贴前比对窗口标题，不匹配只留剪贴板。
- 置信度：高。

### P0-2 聊天保留策略默认启用且 dry_run=False，启动即静默删库
- 证据：application.py:222 `enabled=cfg.get("chat_retention.enabled", True)`（config.json 无此键，grep 确认空）；:245-250 定时器 dry_run=False 真实删除；阈值 keep_per_person=500 / max_age_days=180。二轮半报告自估该阈值将删 96.1% 行。
- 影响：App 启动 30s 后在后台线程真实 DELETE + VACUUM，生产库聊天历史不可逆丢失，与报告"生产未真删"表述矛盾。
- 建议：默认改 enabled=False（opt-in，首次只跑 dry_run=True；阈值放宽到 2000/365 或先只跑 B；加用户确认闸）。
- 置信度：高。

### P0-3 关系阶段/好感度仍注入全局单例「陌生人/0」
- 证据：llm_gateway.py:278-285 每次 chat() 把 `get_game_system().get_dialogue_context()` 拼进 system_prompt；game_system.py:113-114 单例恒初始化 stranger/0，:228 全局单例，`record_interaction`（:195）全仓无生产调用方；chat() 无 person_id 参数。真实好感度已落库（DB 实测 current_affection 38 人、50.0-62.1），但未喂给生成。
- 影响：对已处很久的对象，AI 仍按"刚认识"分寸写话，核心卖点打折；且与 UI 展示的 18 维好感度是两套真相。
- 建议：chat() 增 person_id，用 current_affection.total 反推 stage 注入；或在 `_update_affection_from_analysis` 里同步单例。
- 置信度：高。

### P0-4 交付件落后源码约 4 天
- 证据：dist/LoveAI_final/LoveAI/LoveAI.exe mtime = 2026-10-30 03:41；app/application.py = 11-03 12:05、service_facade.py = 11-03 15:07、chat_assist.py = 11-03 09:43。find dist -iname LoveAI.exe 仅此一个。
- 影响：发出去的 exe 不含 11-01～11-03 的全部修复，"E2E 全绿"只对源码成立。
- 建议：用当前代码重打包并核对 exe 时间戳晚于源码；若另有打包输出目录请指出。
- 置信度：高（若另有新 dist 路径则以此为准）。

---

## P1 重要问题（影响体验）

### P1-1 实时监听默认关闭，"对方发消息→自动生成"未实现
- 证据：application.py:754 wechat.monitor_enabled 默认 False；:831 vision_monitor_enabled 默认 False，仅手动 start_wechat_monitor（:4266）可启。
- 影响：实际靠手动粘贴，产品叙事需对齐。
- 建议：把"实时监听"做成显式开关+新手引导，别默认静默关闭。

### P1-2 「预期=后续事件概率+后果严重程度」仍是写死常量
- 证据：chat_assist.py:895-899 `outcome_prob="经验："+style["outcome_prob"]`、outcome_prob_empirical=True，取自 STRATEGY_LIBRARY 常量。
- 影响：UI 的"70% 会正常回复"不是按对话实时算的。
- 建议：接 adversarial_engine 的 rollout 真实概率，或明确标注"经验值"（现已部分标注）。

### P1-3 记忆"召回通、写入弱"，实时链路基本不写
- 证据：召回已接（service_facade.py:1817-1845 分析路径、:3967-3993 overlay 路径均调 MemoryRecaller.render_prompt_block）；但写入侧 get_dogmaster_orchestrator()（dogmaster_orchestrator.py:410）无参构造 → _memory=None → `_write_memory`（:358-360）直接 return。DB 实测 long_term_memory 仅 30 行，而 persons=323、chat_messages=24,489。持久化在（SQLite，时间跨度 10-10～11-03），但覆盖极低。
- 影响：新对话几乎不沉淀长期记忆，越用越"不记得她"。
- 建议：get_dogmaster_orchestrator 支持注入 MemoryService，或 chat_assist 直接调 memory_service.add_memory。

### P1-4 依赖/环境：transformers 缺失、ollama 旧结论过时、venv 不可移植
- 证据：.venv 实测 transformers = ModuleNotFoundError；edge_tts/pywinauto/pyperclip/llama_cpp/openai 均 OK；Ollama 11434 实测 REACHABLE（"连接失败"为陈旧结论）；.venv/pyvenv.cfg 的 home 指向 E:\DoubaoCache\sandbox_runtime\...，.venv/Scripts 无 python*.dll。
- 影响：L1 safetensors 路径不可用（L2 llama.cpp 可用）；沙箱清理后整个 venv 报废。
- 建议：装 transformers 或明确走 llama.cpp；用 --copies 重建可移植 venv。

---

## P2 优化建议（锦上添花）

1. uia_desktop_bridge.py: `type_text` 退化到 type_keys（:230）会把 ascii `+ ( ) ^ % { }` 当修饰键/转义，含这些字符的话术会输错；ElementNotFoundError 后按标题重快照（:206）可能打错应用。建议转义或改剪贴板粘贴。置信度：中高。
2. next_step_predictor.py :175 `{"secure":...,"avoid":...,"anxious":...}[style]` 遇未知 style 抛 KeyError（被 facade :1872 吞→静默失败）；:160-164 自承桶分布与 rollout 采样不一致，good/bad 百分比与头条 feasibility 可能不自洽。建议补 style 兜底并统一采样口径。
3. cybergf 帧未提交：git status 显示 frames/idle_000~059（60 帧）+ character_final/fullbody 为未跟踪（??），干净 clone 后桌宠 idle 动画缺失。建议 git add 并提交。
4. 测试口径：全量 2501 用例未复跑，"E2E 全绿"仅为 -k "memory or chat_assist or wechat..." 子集；建议补一次全量或明确子集口径。

---

## 五个审查重点的直接回答

1. **主流程**：导入→分析→生成→填入 链路代码是通的；断点有两处——填入微信的对象校验被适配器旁路（P0-1）、实时监听默认关闭（P1-1）。
2. **记忆系统**：召回在生成前确实被调用（facade 两处）；写入侧实时链路空转，仅导入/分析少量沉淀，持久化没问题、覆盖很弱。
3. **回复质量**：3 条候选已加相似度闸（chat_assist.py:1100-1162，>0.6 或开头 4 字重复则带批评重做）+ CriticLoop + QA 四闸 + 五环（:926/:1027/:1182）；"预期"仍是写死常量；推荐器 v3 已接入（:502-688），且原 UnboundLocalError 崩溃已修（:487-499 预置默认值）。
4. **微信接入**：pywechat127 优先，否则 pyperclip+Ctrl+V，不自动回车（confirm_send 单独触发）；实时监听默认关；封号风险——本地库解密导入≈零风险，发送走 UI 自动化风险低，但"粘错窗口"风险高。
5. **已知问题**：venv 失效确认；transformers 确认缺失；ollama 11434 实测可达（旧结论过时）；edge-tts 依赖在（403 为网络风控，非缺包）；34 条失败上轮已核实为过时结论。

---

## 总体评价

**离"用户拿过来就能用"还有多远**：单机自用已能走完"建对象→导入→粘贴→生成→填入"，本地模型可出像样中文；但要交付给陌生用户，仍差三件事——交付件是旧的、填微信有社死风险、关系状态是假的。

**最需要先修的 3 件事**：
1. 把「填入微信」对象校验前移到适配器分支之前（P0-1）——成本低，是唯一会造成不可逆社交损失的点。
2. 关掉保留策略的默认真删（P0-2，改 opt-in / dry_run）——防止启动即丢 96% 聊天历史。
3. 用当前代码重打包（P0-4）——否则前面修的都发不出去。

**紧随其后**：把关系状态接上真实好感度（P0-3），这是"回复像不像认识她的人"的总开关。

---

## 与既有结论的交叉对照（本存档补充）

- P0-2 与 WorkBuddy 内历史审查"块4 P2-8 激进清理策略"完全重合（application.py:222 enabled=True/dry_run=False，预估删 96.1% 行），DeepSeek 独立复查后升级定性为 P0 致命问题，与历史总评"P0 级静默数据销毁隐患"一致。
- P0-3 与六项清单 P1-4（好感度 person_id 桥接）同源；DeepSeek 给出新增证据链 llm_gateway.py:278-285 注入单例 + game_system.py 单例恒 stranger/0 + record_interaction 无生产调用方。
- P0-4（交付件落后源码约 4 天）为**本轮新发现**：dist/LoveAI_final/LoveAI/LoveAI.exe mtime=10-30 03:41 早于 11-03 源码全部修改，E2E 全绿仅对源码成立。
- P1-3 与 G7g 轮自学闭环（self_diagnostics→self_study_log）不同：DeepSeek 指向的是长期记忆写入侧（dogmaster_orchestrator 无参构造导致 _write_memory 直接 return），属另一条链路，需单独接线验证。
- P1-4 与历史 P2-7（venv 解释器路径失效）重合，新增实测：Ollama 11434 当前可达（"连接失败"为过时结论）、transformers 确认缺失（L1 safetensors 不可用，L2 llama.cpp 可用）。
- P2-3（cybergf 帧未提交）与 WorkBuddy 历史审查"块4 cybergf 帧"重合，结论一致。
