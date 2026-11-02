# LoveAI 架构文档（服务端"常驻"版 · 通宵活8）

> 目标：LoveAI 作为**常驻后台服务**运行（不靠任何一次通宵 AI 前台跑），随时知道"蛋卷"在干嘛、随时可回复。
> 本文讲清楚：常驻怎么启动、六个组件各自在哪个目录/哪个程序/什么周期、钩子/路径/密钥。

---

## 1. 运行总览

```
┌──────────────────────── 常驻进程（开机自启，无需人工） ────────────────────────┐
│                                                                              │
│  [loveai_service.exe]  ← 主守护（Windows 计划任务开机自启）                    │
│    ├── 事件总线：events.log.jsonl（唯一事实来源，所有组件只读写这里）           │
│    ├── 采集：vision_collector（微信视觉采集，活6）→ 写 wechat_new_message      │
│    ├── 决策：loveai_gpt 推理（C 侧/Python 侧）→ 订阅事件 → 产回复              │
│    ├── 执行：vision_sender（WM_PASTE+Enter）→ 回读校验                        │
│    ├── 记忆：honcho_user_profile + skill_grown（异步沉淀）                    │
│    ├── 训练：train_d512_l8.py（离线批次，不占常驻时间线）                      │
│    └── 告警：进程死/连续失败 → 事件 → 桌面通知（活7 #10）                     │
└──────────────────────────────────────────────────────────────────────────────┘
```

## 2. 六组件明细

| # | 组件 | 目录/程序 | 周期 | 职责与钩子 |
|---|---|---|---|---|
| 1 | **事件总线** | `services\loveai_gpt\python\events.log.jsonl`（现有 emit_event） | 实时（append 即达） | 唯一事实来源。钩子：任何组件只在事件总线上收发，不直接互相调用（解耦）。事件类型：`wechat_new_message`/`reply_generated`/`reply_sent`/`escalate_request`/`error`/`heartbeat` |
| 2 | **采集（视觉）** | `services\loveai_gpt\python\vision_collector.py`（活6 设计，待实现）；现过渡用 `wechat_ocr_reader.py` | 左轨 2s 扫描红点；右轨事件驱动 OCR 0.8s | 钩子：PrintWindow/DXGI 抓帧 → 双轨 → 5s 沉降聚合 → 写 `wechat_new_message`。依赖：微信客户端在跑（离屏画布）、RapidOCR 引擎 |
| 3 | **决策（推理）** | `services\loveai_gpt\python\inference`（C 侧 test_gpt_c_arg.exe / Python 侧 train 模型） | 事件驱动（收到新消息即回） | 钩子：读事件 `wechat_new_message` → 组装上下文（用户:…\n蛋卷:…）→ 推理 → 写 `reply_generated`。权重：`models\loveai_gpt\weights_c_v4.bin`（现状 fallback）/ D512-L8（训练中，活1 结论：C 侧需重写架构才能接） |
| 4 | **执行（发送）** | `services\loveai_gpt\python\vision_sender.py`（活6 设计） | 事件驱动 | 钩子：读 `reply_generated` → 延迟 1-5s（活7#5）→ WM_PASTE+Enter → 2s 后右轨 OCR 回读校验 → 写 `reply_sent`/`send_failed`。三态模式：monitor/shadow/live（活7#1） |
| 5 | **记忆** | `services\loveai_gpt\python\honcho_user_profile.py` + `skill_grown.py` | 异步（对话结束后） | 钩子：对话结束 → honcho.on_event（吵架/表白识别）+ skill_grown.extract 沉淀。存储：`data\honcho_profile.json` + `data\skills_grown.jsonl` |
| 6 | **告警** | `config.json` alert 配置 + 事件扫描器 | 每 5 分钟扫 events.log.jsonl 的 error 级 | 钩子：连续 3 次 send_failed / OCR 连续失败 10 次 / heartbeat 超时 → 桌面通知（msg 弹窗）或 webhook |

## 3. 启动与自启

```
启动：双击 F:\LoveAI_Portable\LoveAI-v2\start_loveai_service.bat
  或：schtasks /create /tn LoveAI-Service /tr "F:\...\start_loveai_service.bat" /sc onlogon /rl highest
  或：现有通宵/监工 cron 继续负责"保活"（heartbeat 超时重启）
```

`start_loveai_service.bat` 内容（示意）：
```bat
@echo off
cd /d F:\LoveAI_Portable\LoveAI-v2
start "" "C:\Users\87433\.workbuddy\binaries\python\versions\3.13.12\python.exe" services\loveai_gpt\python\wechat_ocr_reader.py
timeout /t 3
start "" "C:\Users\87433\.workbuddy\binaries\python\versions\3.13.12\python.exe" services\loveai_gpt\python\reply_daemon.py
```

**常驻三原则**：
1. 进程崩溃 → 告警 + 计划任务重启（不静默死）。
2. 所有状态落盘（events.log.jsonl / honcho / skills），重启不丢。
3. 每个组件独立可启停（stop_collector.bat / stop_reply.bat），互不拖累。

## 4. 路径与密钥

| 项 | 路径/说明 |
|---|---|
| 项目根 | `F:\LoveAI_Portable\LoveAI-v2`（C 盘旧路径已废弃，脚本里出现即 bug，见活2 C2） |
| 训练数据 | `data\training\all_training_cleaned.jsonl`（活3 清洗产物，原始在 data\training\all_training.jsonl） |
| 权重 | `models\loveai_gpt\weights_c_v4.bin`（fallback，SHA1 4EA9E82C 未改）；训练中 `d512_l8_step3000.pt` |
| 微信密钥 | DLL 控制器法（见 `docs\微信密钥获取-DLL控制器法-移植说明书.md`）；登录后重取，存 `data\wechat\wx_key.txt`（待活12 落地统一管理） |
| LLM providers | `config\providers.toml`（llm_router 已能解析：openrouter/deepseek/ollama_local/qwen_local_gguf） |
| 事件总线 | `services\loveai_gpt\python\events.log.jsonl` |
| 画像/技能 | `data\honcho_profile.json` / `data\skills_grown.jsonl` |
| 未命中登记 | `data\unmatched_registry.jsonl`（活7#4，待实现） |
| 影子回复 | `data\shadow_replies_<ts>.jsonl`（活7#1，待实现） |

## 5. 钩子契约（组件间事件格式）

```json
{"event": "wechat_new_message", "payload": {"sender": "蛋卷", "msgs": ["...", "..."], "ts": 1770000000}, "ts": 1770000001}
{"event": "reply_generated", "payload": {"sender": "蛋卷", "reply": "...", "model": "c_v4", "ts": 1770000005}}
{"event": "reply_sent", "payload": {"sender": "蛋卷", "ts": 1770000009, "ok": true}}
{"event": "error", "payload": {"source": "vision_sender", "msg": "send_failed x3"}, "ts": 1770000100}
```

## 6. 现状差距与落地顺序

| 差距 | 说明 | 优先级 |
|---|---|---|
| 采集未常驻 | wechat_ocr_reader.py 有雏形但依赖手动开窗口/校准；活6 设计已出，实现 vision_collector | 🔴 |
| 推理是 C 侧旧架构 | D512/L8 新权重 C 侧接不上（活1 结论）；过渡期用 Python 推理或继续 v4 | 🔴 |
| 执行/发送未实现 | vision_sender 待实现（活6 设计完成） | 🔴 |
| 守护/自启/告警未做 | start_loveai_service.bat + 计划任务 + heartbeat 告警 | 🟡 |
| 解密库查看器 | 活12 设计完成，按落地顺序实现 | 🟡 |

## 7. 与现有文档关系
- 本架构 = 服务端常驻视角；`docs\交接与需求\LoveAI交接文档_给下一个AI.md` = 历史交接；`docs\wuyou_panel_reference.md` = 面板功能借鉴；`docs\wechat_vision_collect_design.md` = 采集落地。
- 演进顺序：活6/7 采集+面板 → 活12 数据 → 本架构的守护/告警 → D512/L8 训练完成后的推理切换。

## 留痕
- 本活只出设计文档，未改代码
