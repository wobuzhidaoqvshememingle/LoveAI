# G7d — 20 个孤岛模块只读过筛决策表

> 工程：`F:\LoveAI_Portable\LoveAI-v2` ｜ 全程只读，未改任何代码
> 判定法：① 读 services\ 源码 docstring/导出符号；② 全工程 grep 生产调用点（排除 tests/scripts/benchmark/backtest/demo/work_logs/vendor；service_facade.py:38-89 的 `ALL_SERVICE_MODULES` 是**懒加载注册白名单**，列入 ≠ 已接线，仅作"可被 import"证据）；③ 需求文档 docs\功能需求文档.md 概念条目；④ 外部资源依赖。
> 四类：【要接】需求明确+可接真实数据流；【卡外部】依赖不可得资源；【deprecated】历史实验残留；【已接线】勘察纠正登记（其实已有生产调用）。

---

## 一、四类分布

| 分类 | 数量 | 名单 |
|---|---|---|
| **已接线（纠正登记）** | **3** | action_panel、interaction_rhythm、superstition_playalong |
| **要接** | **13** | baseline_surprise、character_file_renderer、level_clearing、nontext_analysis、nontext_processing、portrait_generator、proactive_outreach、psych_catalog、attribution_registry、model_race、realtime_feedback、tts_emotion、voice_emotion |
| **卡外部** | **3** | digital_human、realtime_digital_human、wechat_login_window_monitor |
| **deprecated** | **1** | hf_ssh_channel |

---

## 二、20 模块决策表（模块 / 分类 / 依据 / 接线建议）

### A 类（登记 14 个）

| 模块 | 分类 | 依据 | 接线建议 |
|---|---|---|---|
| action_panel | **已接线** | `services/analysis_orchestrator.py:682-683` `from services.action_panel import build_action_panel` 并 `result["action_panel"]=build_action_panel(result, persona)`，在分析主流水线内真调用（:684 记 modules_called=ok）。登记"零调用"不准。 | 无需接；建议补一条"analysis 产出 action_panel 后由谁消费到 UI"的下游确认（当前只写进 result dict）。 |
| interaction_rhythm | **已接线** | `analysis_orchestrator.py:693-694` `InteractionRhythm().on_user_message(...)` 真调用，:697 记 ok。 | 无需接；同上确认 rhythm 结果是否进 prompt/UI。 |
| superstition_playalong | **已接线** | `analysis_orchestrator.py:705` `maybe_playalong(...)` + `auto_strategy_pipeline.py:463` `_safe_import` 双入口真调用；需求文档"superstition"命中 3 处（R3.3-46 已标注实现=playalong.py 惰性加载 knowledge/belief_bridge.json）。 | 无需接；冻结区 knowledge/belief_bridge.json 在位。 |
| baseline_surprise | **要接** | 纯函数 `evaluate_reply_surprise`（信息值/回复惊喜度）；生产 0 调用（仅 proactive_outreach.py:65 docstring 引用）。 | 接 `services/no_reply_detector.py` 或 `proactive_outreach.py`：在"是否主动触达"门控里喂真实回复延迟样本（`services/baseline_surprise.py:125` 已有 `_extract_reply_latencies`），用蛋卷 chat_messages 真数据验证 surprise 非 None。 |
| character_file_renderer | **要接** | 纯 HTML+CSS+内联 SVG 角色档案页渲染器（关系阶段/双轨好感/情绪折线/策略卡），无外部依赖；生产 0 调用（仅注册表白名单）。 | 接 `app\widgets\` 某个 QWebEngine/档案页入口：把 analysis_orchestrator 的 result + current_affection + relationship_stage 喂进 `render(...)`，用蛋卷 persona_profile.json 验证渲染出图。 |
| digital_human | **卡外部** | docstring 明确"可选项，需 GPU+外置 SadTalker/Wav2Lip 推理服务 HTTP 对接，否则 degraded_2d"；本机 GTX1050 4GB 不适合实时。生产 0 调用。 | 不接生产；保留接口+degraded_2d 降级。用户若自备数字人推理服务（HTTP endpoint）再配 `digital_human.config` 启用。 |
| realtime_digital_human | **卡外部** | R3.3-56 模式B，懒探测本机 SadTalker/Wav2Lip 命令行，探测失败降级 2D 序列帧；0 调用。 | 同 digital_human，属同一外置推理依赖；等用户装了 SadTalker/Wav2Lip 再开 capability()。 |
| hf_ssh_channel | **deprecated** | docstring 自述"占位/已探测不可用"：`ssh chat.hf.co` exit=255/DNS 不通；`free_channel_catalog.py:167-174` 标 disabled 占位；R6 registry 轮已收口（enabled_by_default=False）。 | 不接；建议归档到 `_archived`，目录登记即可，勿删（留证据）。 |
| level_clearing | **要接** | 纯 Python 11 关闯关逻辑（依赖 batch7_group1.LEVELS11/stage_to_11），只读不写库；0 调用。 | 接 `services/game_system.py` 或 `task_engine.py`：好感度段位变化时调 `unlock_levels(stage)` 产出通关奖励文案，用蛋卷 stage=7 验证关卡解锁。 |
| nontext_analysis | **要接（进行中）** | 非文本标注读取接口；生产 0 调用（仅注册表白名单）。另一条语音链路工作正接。现状：`nontext_processing.py:288` 内部已 `from services.voice_emotion import VoiceEmotionService`，但**无任何生产入口调用 nontext_processing/nontext_analysis**。 | 接聊天消息到达钩子（service_facade 收到含图片/语音消息时）→ 调 nontext_processing 流水线。验证：丢一条带语音附件的真消息，确认 VoiceEmotionService 被走到且 degraded=False。 |
| nontext_processing | **要接（进行中）** | 非文本消息高深度流水线，内部 import voice_emotion；0 生产入口调用。 | 同上，作为 nontext_analysis 的下游流水线入口；与语音链路工作对齐后用真实 .wav/.jpg 消息验证。 |
| portrait_generator | **要接** | AI 立绘：本地 SD/ComfyUI(localhost:7860) 优先 + **PIL 程序化占位兜底** + 预设角色图；无云端 key。0 调用（需求文档"portrait_generator"命中 2 处，R3.3-50）。 | 接档案页/设置里的"生成头像"按钮：无 ComfyUI 时走 PIL 兜底（始终可验证），有 ComfyUI 时走 SD。用 character_desc="温柔学姐" 验证 dedupe_portrait 不撞脸。 |
| proactive_outreach | **要接** | 产出 `task_engine.add_custom_task(source="proactive_outreach")` 主动触达建议；0 生产调用（docstring 自指 task_engine）。 | 接 `app\background_scheduler.py` 定时 worker：每 N 小时调 proactive_outreach 生成建议任务，落 task_engine。验证：蛋卷沉默期（latest msg 距今>阈值）真产出一条建议 task。 |
| psych_catalog | **要接（低）** | 心理学定律目录/参考库；0 直接调用（需求文档"心理"命中 51 处）。 | 接 `persona_analyzer`/`strategy_advisor` 作知识注入源（与 psychology_laws 并联）；先确认是否已被 psychology_laws 覆盖，避免重复接线。 |
| baseline…（见上） | — | — | — |

### B 类（登记 6 个）

| 模块 | 分类 | 依据 | 接线建议 |
|---|---|---|---|
| attribution_registry | **要接** | B6 外部来源登记簿（SQLite→data/attribution_registry.db，记录知识/话术每条来源 web/user_feedback/built_in/external）；生产 0 调用。 | 接 `rag_service`/`script_library` 写入点：新增条目时同步 `record(source, tags)`。验证：导入一条外部借鉴话术，确认 attribution_registry.db 落行且可按来源查询。 |
| model_race | **要接** | C38 多模型竞速（外层并行多个 gateway.chat() 取最快合法返回，不绕过 L1/L2/L3 降级）；纯编排，依赖 llm_gateway（已在位）；0 调用。 | 接 `llm_gateway.chat()` 外层或 settings"竞速模式"开关：complexity/temperature/max_tokens 多候选并行。验证：mock 两个不同时延 gateway.chat，断言 FIRST_COMPLETED 返回最快者且不崩溃。 |
| realtime_feedback | **要接** | C41 实时语气反馈（per-person 环形缓冲+情感分析+趋势+feedback dict，on_feedback 回调抛 UI）；依赖 emotion_analyzer（在位）；0 调用。 | 接消息到达钩子：对方消息到达即 `push()`，on_feedback 回调到悬浮球/UI。验证：连发 3 条情感递增消息，确认趋势 stable→gradual 正确、回调被触发。 |
| tts_emotion | **要接** | C37 战术→edge-tts 语气映射（voice/rate/pitch），离线降级 ok=False；0 调用。 | 接 `voice_pipeline.py`/桌宠 speak()：按当前战术选语气参数调 edge-tts。验证：战术="推拉" vs "真诚" 产出不同 voice/rate/pitch；无 edge-tts 时 ok=False 不抛异常。 |
| voice_emotion | **要接（进行中）** | C35 语音声学情绪融合（wave+numpy 标准库，懒加载 speech_service/emotion_analyzer）；当前唯一引用是 `nontext_processing.py:288`（链内），而 nontext_processing 本身无生产入口。 | 随 nontext_processing 一起接入语音链路；验证：喂一段高能量快语速 .wav，断言 angry/excited 强度上调、degraded=False。 |
| wechat_login_window_monitor | **卡外部** | 微信登录窗口上升沿触发全进程 MiniDump（只读内存，不注入）；依赖"微信登录窗口出现"事件，而 R3.3-70 决策微信监听默认关闭、key 提取链路非自动启动；0 调用。 | 不接自动生产；保留为 key 提取排障手动工具。用户走微信 key 提取流程时手动 start()。需用户明确开启微信采集才适用。 |

---

## 三、关键纠正与备注

1. **登记纠偏**：原 P2 报告把 action_panel / interaction_rhythm / superstition_playalong 归"零调用半成品"，实测三者已在 `analysis_orchestrator.py` 分析主流水线真调用（action_panel:682、interaction_rhythm:693、superstition:705），另有 auto_strategy_pipeline:463 双入口。→ 改判【已接线】。
2. **语音链路（nontext_analysis/nontext_processing/voice_emotion）现状**：内部依赖链 `nontext_processing:288 → voice_emotion` 已存在，但**生产入口仍缺失**（voice_pipeline.py 对三者 0 引用）。判【要接·进行中】，与并行语音工作对齐入口钩子即可，勿重复造链。
3. **service_facade.py:38-89 的 ALL_SERVICE_MODULES 注册表白名单 ≠ 接线**：本次 20 模块几乎全在该白名单内，但只有上面 3 个有真实调用，其余 17 个确为注册了却无生产调用方。
4. **数字人双模块（digital_human/realtime_digital_human）** 与 wechat_login_window_monitor 均为"依赖外部事件/硬件才有意义"，保留降级/手动形态，不需现在接生产。

> 同批产物：本决策表（只读过筛）。后续接线以本表"接线建议"落点为准。

---

## 四、证据附录（逐模块：实跑命令 + 真实输出粘贴）

> 实跑环境：`F:\LoveAI_Portable\LoveAI-v2`，venv python。生产调用扫描范围 = `services/ app/ gateway/`，已排除本模块自身文件、`vendor/loveai_gpt/__pycache__`，并剔除 `app/service_facade.py:38-89` 的 `ALL_SERVICE_MODULES` 注册表白名单行（`"module_name",` 形式）——列入该白名单 ≠ 已接线。
> 说明：命中行为模块 docstring/注释里提及的，**不计为生产调用**（已逐行判定）。

### action_panel —— 已接线
```
$ rg "action_panel" services/ app/ gateway/ --type py   # 剔除 service_facade 注册表行
services/analysis_orchestrator.py:682: from services.action_panel import build_action_panel
services/analysis_orchestrator.py:683: result["action_panel"] = build_action_panel(result, persona)
services/analysis_orchestrator.py:684: result["modules_called"]["action_panel"] = "ok"
services/analysis_orchestrator.py:686: result["modules_called"]["action_panel"] = "failed"
services/analysis_orchestrator.py:687: logger.debug("action_panel 构建失败（已降级，不阻断）: %s", e)
# 需求文档: Select-String docs\功能需求文档.md -Pattern 'action_panel' -> 0 hits
```

### baseline_surprise —— 要接
```
$ rg "baseline_surprise" services/ app/ gateway/ --type py
services/proactive_outreach.py:18: G3 基线偏移触发：用 baseline_surprise 的 information_value…   <- 模块 docstring，非调用
services/proactive_outreach.py:65: surprise: baseline_surprise.evaluate_reply_surprise 的输出（可 None）。 <- 函数 docstring，非调用
# 判定：2 处命中全是 docstring 文本，无真实 import/调用 -> 真孤儿
# 需求文档: 'baseline_surprise' -> 0 hits（概念对应"主动触达/基线偏移"）
```

### character_file_renderer —— 要接
```
$ rg "character_file_renderer" services/ app/ gateway/ --type py
(除 service_facade 注册表白名单行外) -> 0 真实命中
# 需求文档: 'character_file_renderer' -> 0 hits（概念"形象/档案页"对应 形象=21 hits）
```

### digital_human —— 卡外部
```
$ rg "digital_human" services/ app/ gateway/ --type py
(除 service_facade 注册表行外) -> 0 真实命中
# 模块 docstring: "可选模块，需 GPU+外置 SadTalker/Wav2Lip HTTP 服务，否则 degraded_2d；本机 GTX1050 4GB 不适合实时"
# 需求文档: 'digital_human' 字面 0 hits（概念"数字人"=29 hits，对应 R3.3-56）
```

### hf_ssh_channel —— deprecated
```
$ rg "hf_ssh_channel" services/ app/ gateway/ --type py
services/free_channel_catalog.py:167: "code_path": "services/hf_ssh_channel.py",
services/free_channel_catalog.py:174: "（DNS 不存在，才是真不可达）。本项目 services/hf_ssh_channel.py 仍为 disabled 占位"
# 需求文档: 'hf_ssh_channel' -> 1 hit:
#   "- 状态：⛔ 实测不可达（2026-10-10 chat.hf.co/benchmark-hf.co exit=255；services/hf_ssh_channel.py 写 disabl…"
```

### interaction_rhythm —— 已接线
```
$ rg "interaction_rhythm" services/ app/ gateway/ --type py
services/analysis_orchestrator.py:693: from services.interaction_rhythm import InteractionRhythm
services/analysis_orchestrator.py:694: result["interaction_rhythm"] = InteractionRhythm().on_user_message(
services/analysis_orchestrator.py:697: result["modules_called"]["interaction_rhythm"] = "ok"
services/analysis_orchestrator.py:699: result["modules_called"]["interaction_rhythm"] = "failed"
services/analysis_orchestrator.py:700: logger.debug("interaction_rhythm 失败（已降级，不阻断）: %s", e)
# 需求文档: 'interaction_rhythm' -> 0 hits
```

### level_clearing —— 要接
```
$ rg "level_clearing" services/ app/ gateway/ --type py
(除 service_facade 注册表行外) -> 0 真实命中
# 模块 docstring: "24.1.1 11级闯关系统…纯函数…只读不写正式库，依赖 batch7_group1.LEVELS11"
# 需求文档: 'level_clearing' -> 0 hits（概念"闯关/关卡"）
```

### nontext_analysis —— 要接（进行中）
```
$ rg "nontext_analysis" services/ app/ gateway/ --type py
(除 service_facade 注册表行外) -> 0 真实命中
# 需求文档: 'nontext_analysis'/'nontext' -> 0 hits
```

### nontext_processing —— 要接（进行中）
```
$ rg "nontext_processing" services/ app/ gateway/ --type py
(除 service_facade 注册表行外) -> 0 真实命中
# 内部链: nontext_processing.py:288 已 `from services.voice_emotion import VoiceEmotionService`，但本模块自身无生产入口
# 需求文档: 'nontext_processing'/'nontext' -> 0 hits
```

### portrait_generator —— 要接
```
$ rg "portrait_generator" services/ app/ gateway/ --type py
(除 service_facade 注册表行外) -> 0 真实命中
# 需求文档: 'portrait_generator' -> 2 hits:
#   "**[已有可复用]**：ai/portrait_generator.py、assets/下已有的男女Q版立绘帧…"
#   "- 状态：已实现（2026-10-10 补完：services/portrait_generator.py——本地SD/ComfyUI探测真POST + PIL 程序化兜底 + 感知哈希不撞…"
```

### proactive_outreach —— 要接
```
$ rg "proactive_outreach" services/ app/ gateway/ --type py
services/baseline_surprise.py:33: 应降频不施压——见 proactive_outreach 的门控。   <- docstring，非调用
# 判定：唯一命中是 baseline_surprise.py:33 的 docstring 文本 -> 真孤儿
# 需求文档: 'proactive_outreach' -> 0 hits（概念"主动"=123 hits）
```

### psych_catalog —— 要接（低）
```
$ rg "psych_catalog" services/ app/ gateway/ --type py
(除 service_facade 注册表行外) -> 0 真实命中
# 需求文档: 'psych_catalog' -> 0 hits（概念"心理"=51 hits）
```

### realtime_digital_human —— 卡外部
```
$ rg "realtime_digital_human" services/ app/ gateway/ --type py
(除 service_facade 注册表行外) -> 0 真实命中
# 模块 docstring: "R3.3-56 模式B…懒探测本机 SadTalker/Wav2Lip 命令行，探测失败降级 2D 序列帧"
# 需求文档: 'realtime_digital_human' -> 0 hits（概念"数字人"=29 hits）
```

### superstition_playalong —— 已接线
```
$ rg "superstition_playalong" services/ app/ gateway/ --type py
services/analysis_orchestrator.py:705: from services.superstition_playalong import maybe_playalong
services/analysis_orchestrator.py:707: result["modules_called"]["superstition_playalong"] = "ok"
services/analysis_orchestrator.py:709: result["modules_called"]["superstition_playalong"] = "failed"
services/analysis_orchestrator.py:710: logger.debug("superstition_playalong 失败（已降级，不阻断）: %s", e)
services/auto_strategy_pipeline.py:463: sp = _safe_import("services.superstition_playalong")
services/auto_strategy_pipeline.py:474: logger.warning("superstition_playalong 接入失败: %s", e)
# 需求文档: 'superstition_playalong' -> 1 hit:
#   "- 实现现状（2026-11-03 补记，R3.3-46 已完成）：模块实为 services/superstition_playalong.py（识别迷信类型+接住话术+借力引…"
```

### attribution_registry —— 要接
```
$ rg "attribution_registry" services/ app/ gateway/ --type py
-> 0 真实命中
# 模块 docstring: "外部来源登记簿(B6)…SQLite->data/attribution_registry.db，记录知识/话术每条来源"
# 需求文档: 'attribution_registry' -> 0 hits
```

### model_race —— 要接
```
$ rg "model_race" services/ app/ gateway/ --type py
-> 0 真实命中
# 模块 docstring: "P1 需求 C38：多模型竞速…外层并行多个 gateway.chat() 取最快合法返回，不绕过 L1/L2/L3 降级"
# 需求文档: 'model_race' -> 0 hits（C38 需求条目）
```

### realtime_feedback —— 要接
```
$ rg "realtime_feedback" services/ app/ gateway/ --type py
-> 0 真实命中
# 模块 docstring: "P1 需求 C41：实时语气反馈…per-person 环形缓冲+情感分析+趋势+on_feedback 回调"
# 需求文档: 'realtime_feedback' -> 0 hits（C41 需求条目）
```

### tts_emotion —— 要接
```
$ rg "tts_emotion" services/ app/ gateway/ --type py
-> 0 真实命中
# 模块 docstring: "P1-C37: TTS 战术→edge-tts 语气映射…离线降级 ok=False 不抛异常"
# 需求文档: 'tts_emotion' -> 0 hits（C37 需求条目）
```

### voice_emotion —— 要接（进行中）
```
$ rg "voice_emotion" services/ app/ gateway/ --type py
services/nontext_processing.py:288: from services.voice_emotion import VoiceEmotionService   <- 真实 import，但 nontext_processing 自身 0 生产入口
# 需求文档: 'voice_emotion' -> 0 hits（C35 需求条目）
```

### wechat_login_window_monitor —— 卡外部
```
$ rg "wechat_login_window_monitor" services/ app/ gateway/ --type py
-> 0 真实命中
# 模块 docstring: "微信登录窗口上升沿触发全进程 MiniDump…只读内存不注入；依赖微信登录窗口出现事件"
# 需求文档: 'wechat_login_window_monitor' -> 0 hits（R3.3-70 决策微信监听默认关闭）
```

### 复核脚本
- 证据由 `_scratch\r7_orphan_evidence.py`（只读，遍历 services/app/gateway）实跑产出，原始输出存 `_scratch\r7_orphan_evidence_out.txt`。
- service_facade.py:38-89 `ALL_SERVICE_MODULES` 注册表白名单行（形如 `"module_name",`）已从"生产调用"中剔除——故上表"0 真实命中"的模块确为注册了但无生产调用方。
