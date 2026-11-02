# 分片 C 双向对账（L/M/B 系列）

- 对账时间：2026-10-28
- 对账范围：日志 1.9 L1-L17（L209-229）、1.10 M1-M15（L233-249）、1.11 B1-B14（L255-268），共 46 项
- 取证方式：第一方代码只读核查（services\\、app\\、browser_ai\\、desktop-pet-electron\\electron|renderer|digital-human\\、tools\\installer\\、LoveAI.spec），排除 node_modules/.venv/vendor/_c2f_merge
- 结论口径：已实现＝证据链闭合；缺口＝声称找不到第一方证据；日志遗漏＝代码存在但日志未登记

## 分片C 对账结果（共 46 项）

| 日志位置 | 声称(摘要) | 结论 | 证据(文件:函数:行号或运行输出) | 建议 |
|---|---|---|---|---|
| L1 | 统一多模型聚合网关，DeepSeek→豆包→generic 三 provider | 已实现 | services\\llm_gateway.py:80-81 `_L3_PROVIDER_ORDER = ("deepseek","doubao","generic")`；:413-457 `_l3_providers()` 按序组装 DeepSeek→豆包→generic | 无 |
| L2 | 本机 AI 桌面连接器，5 个编程客户端（无 Cherry Studio） | 已实现 | services\\desktop_ai_connector.py:9-11 文件头列明 Trae/WorkBuddy/Qoder/CodeBuddy；:85-210 共 8 条 app_id（trae_cn/trae_solo_cn/trae_global/trae_solo_global/workbuddy/workbuddy_ai/qoder/codebuddy＝5 产品 8 变体） | 无 |
| L3 | 浏览器 AI 中枢，17 源国产网页 AI（无 ChatGPT/Claude 网页版） | 已实现 | services\\browser_ai_hub.py:103-179 注册表逐条数出 17 源（metaso/bochaai/tiangong/kimi/yuanbao/tongyi/chatglm/deepseek/stepchat/yiyan/sensetime/xinghuo/doubao/volcengine-ark 共 14 + Perplexity/Gemini/浏览器自带AI 共 3）；:98 注释"14 源+3 declared" | 无 |
| L4 | OpenRouter 免费模型自动发现与维护，五项修复 | 已实现 | services\\free_model_router.py:113 429 指数退避；:1135 "key后4位做标识，避免不同key互相污染"；:1366 "避免跨 Provider 同名模型互相污染"；:1596-1614 "R3.8 并发竞速" CONCURRENT_RACE_BATCH=3；:31 四维限流 RPM/RPD/TPM/TPD | 无 |
| L5 | 桌面端软件转 API 适配器，🟡 仅 5 个编程客户端在位 | 已实现（🟡 属实） | 与 L2 同源：desktop_ai_connector.py 8 条 app_id 即 5 产品，无更多客户端适配器，🟡 标注与代码规模一致 | 无 |
| L6 | 模型路由成本优化：DeepSeek 主力→豆包→通用→Ollama，并发竞速已修复 | 已实现 | services\\llm_gateway.py:80 链序；services\\free_model_router.py:1596 并发竞速；services\\loveai_gpt\\c\\gateway\\local_gguf.c:26-54 ollama L2 兜底 | 无 |
| L7 | 主模型包工头/子任务外包免费轮换（58行实质） | 缺口（命名无迹，功能实质在） | "包工头"全工程第一方代码 0 命中（仅 vendor pypinyin 词典有该词）；但功能实质存在：llm_gateway.py:351 `_call_free`、:532-544 `get_free_router()` 懒建 FreeModelRouter、:1499-1578 fallback_to 链含 "free_router" | 把证据行改为 llm_gateway.py:351/532-544，删"包工头(58行实质)"比喻或补对应函数名 |
| L8 | SSH chat.hf.co 免 Key 通道 | 缺口（✅ 标高了） | services\\hf_ssh_channel.py:2 文件头自注"占位/已探测不可用"；:16-21 实测 `ssh whatever@chat.hf.co exit`＝exit 255 连接被拒/DNS 不通；:35-36 需用户自配跳板且 ENABLED 默认 False | 日志应降级为 🟡/⬜，"✅"与文件自述矛盾 |
| L9 | 三层故障分级 P0/P1/P2 + 启动探活 + cooldown 表 | 已实现 | services\\fault_router.py:39-41 `FaultLevel.P0_IMMEDIATE_RECOVER/P1_DEGRADE_SWITCH/P2_MANUAL`；:33 DEFAULT_P2_THRESHOLD=3；services\\startup_probe.py:3 "probe_all_services" | 无 |
| L10 | Smart Turn 全双工+中文 EoT，🟡 voice_pipeline.py 825 行 | 已实现（🟡 属实） | services\\voice_pipeline.py 实测 43406B/825 行与声称逐位吻合；:5-8 文件头自注"当前为架构骨架……LiveKit 标注为可插拔后端"；:11 VAD→ASR→LLM→TTS 管线；services\\chinese_eot.py 存在 | 无 |
| L11 | 本地三层路由 L1/L2/L3，随包 ollama.exe serve 11434 + QTimer 探测 | 已实现 | ollama_runtime\\ollama.exe 存在（另有 dist_bundle\\payload\\ollama_runtime\\ollama.exe）；app\\application.py:330-331 检测 11434 在跑跳过拉起；:361 "用 QTimer 在事件循环内周期探测 11434"；:398 就绪日志 | 无 |
| L12 | 蒸馏训练闭环每晚 3 点 finetune，training_engine.py 38353B SHA E0DBE1D1...C64D4 | 已实现 | services\\training_engine.py 实测 38353B，SHA256＝`E0DBE1D1B7E7C13943219C702C6A297208621764D47A5A4AEB474B123E4C64D4` 与日志首尾逐位吻合；:539 `_do_mini_gpt_train`、:720 `start_daily_scheduler(trigger_hour=3)`、:494 `_do_real_lora` 死路径（:536 train_dataset=None）仍在；:622-626 从 val 真采样 test_set | 无 |
| L13 | 离线兜底质量门 | 已实现 | services\\local_statistical_fallback.py:124 `class LocalStatisticalFallback`；:65 NO_GENERATIVE_ANNOTATION="无生成模型，仅统计预测"；纯函数离线兜底 | 无 |
| L14 | mihomo 代理 7890 统一入口 | 已实现 | services\\proxy_service.py:29/:52 `config.get('proxy.port', 7890)` 默认 7890；:89 import_subscribe 订阅导入 | 无 |
| L15 | AI 服务商管理 | 已实现 | services\\llm_providers.py:39 `class LLMProvider`（base）；:54 LocalLlamaProvider；:114 OllamaProvider | 无 |
| L16 | 免 Key 网页登录态桥接 + browser_ai_hub Playwright 持久化上下文 | 已实现 | services\\browser_ai_hub.py:366 `connect_over_cdp` 挂用户在用浏览器复用登录态；:369 `launch_persistent_context` 独立 profile；browser_ai\\profile_manager.py ProfileManager（登录态复用/storageState 导入导出） | 无 |
| L17 | 免费合格池 ≥3 provider（3→4、通道 10→11） | 已实现 | services\\free_key_channels.py:110-443 FREE_KEY_CHANNELS 实测 10 通道（sambanova/zhipu/github_models/cloudflare_workers_ai/groq/cerebras/cohere/google_gemini/mistral/huggingface）；services\\free_channel_catalog.py:102 `openrouter_free` 目录条目（code_path _fetch_openrouter_free） | 无 |
| M1 | 桌宠=关主窗后桌面精灵，Electron 独立进程 + pet_ws_server 9876 fan-out | 已实现 | app\\pet_ws_server.py:4 监听 127.0.0.1:9876；:11 "多客户端广播 fan-out"；:39 `"port": 9876`；renderer\\js\\ws-client.js:22 默认 `ws://localhost:9876` 端到端闭合 | 无 |
| M2 | 双形象：妖女+仙君，RIFE 插帧 | 缺口（RIFE 无迹） | 全工程无 rife 文件名、media_pipeline 内无 RIFE/插帧代码；但双形象帧产物实存 assets_pet_build\\frames_xian/frames_demon/frames_male | 证据行改为帧产物目录；如确用外部 RIFE 工具离线插帧，补工具链说明 |
| M3 | 骨骼/参数驱动+用户自己的图，PixiJS 7 + Live2D Cubism4 | 已实现 | desktop-pet-electron\\package.json:15 `"pixi.js": "^7.4.2"`、:16 `"pixi-live2d-display": "^0.4.0"`；renderer\\lib\\pixi.min.js（456150B）+ live2d-cubism4.min.js（119922B）+ live2dcubismcore.min.js（207155B）；renderer\\js\\model-loader.js（13453B）主链 | 无 |
| M4 | 双模式 2D Live2D + 实时数字人；Electron 主 + PySide6 备，互斥已修复 | 已实现 | app\\application.py:1140-1142 "如果 Electron 桌宠已成功启动，就不预创建 Qt3D 桌宠"（_electron_ok in ("ok","already_running")） | 无 |
| M5 | 立绘自动生成（AI 生图+不撞脸） | 已实现 | services\\portrait_generator.py:110 `class PortraitGenerator`；:93-99 dedupe_portrait 汉明距离判"不撞脸"；:10 无云端 API | 无 |
| M6 | 动态立绘：呼吸/眨眼/表情/口型同步 | 已实现 | services\\pet_animator.py:50 `class PetAnimator(QObject)`；:6-9 呼吸 Y 缩放 1.0↔1.02/3s、眨眼 3-5s 随机、口型 a/i/u/e/o 五帧 | 无 |
| M7 | 桌宠自主行为（pet_animator + event_bus） | 已实现 | services\\pet_animator.py（同上）；services\\event_bus.py 存在（event_bus） | 无 |
| M8 | 赛博女友：语音+语音克隆+数字人，🟡 mode:off | 已实现（🟡 已演进过日志行） | digital-human\\config.json:2 现 `"mode": "local"`（非 off）；local\\driver.py 存在；local\\assets\\master.png + master_greenscreen.png 在位；local\\LivePortrait\\ 源码+pretrained_weights 在位；cloud\\client.py + output\\dh_talk.mp4 在位 | 日志行"mode:off"已过时，建议改记为 mode=local 已启用 |
| M9 | 桌宠视觉验收（真人感+像赛博小雅）R3.3-73 | 已实现（登记类） | 验收项登记 R3.3-73；docs\\交接与需求\\通宵工作记录_20261027.md 抓帧像素差记录佐证 | 无 |
| M10 | 桌宠不单独打包，整体联动交付 R3.3-76 | 已实现（登记类） | 登记项 R3.3-76；打包说明.md:37 安装版目录含 desktop-pet-electron\\ 佐证整体分发 | 无 |
| M11 | 重出桌宠 asar + 重放缺陷 B，win-unpacked.asar修复2_20261027_0323 | 已实现 | desktop-pet-electron\\dist\\win-unpacked.asar修复2_20261027_0323 目录实测存在（同目录还有修复_20261027_0305 与 7 个 failed/probe 副本链）；日志 L521 记录修复根因与 exit 0 | 无 |
| M12 | dev/打包态 settings.json 统一，main.js L29 钉死 userData | 已实现 | desktop-pet-electron\\electron\\main.js:29 逐字 `app.setPath('userData', path.join(app.getPath('appData'), 'loveai-desktop-pet'))`；:13-28 M12 注释块完整 | 无 |
| M13 | 桌宠悬浮球 Q 版替换 emoji | 已实现 | app\\widgets\\float_ball.py（15769B）；app\\window_manager.py:109 `from app.widgets.float_ball import FloatBall`；ui\\pet.html:5 title "LoveAI 悬浮球" | 无 |
| M14 | 数字人"会动"判据（抓帧像素差验证） | 已实现 | digital-human\\local\\out\\selftest.json：GTX 1050 真跑 75 帧 torch 2.6.0+cu124 fp16、fps_mean 1.21；docs\\交接与需求\\_stage3b_补包_section.md:23 4 帧像素差 32.90%/30.03%/19.52%（V6 参考值 7.90%） | 无 |
| M15 | 桌宠形象母版三份只读，改动只新增派生 | 已实现 | assets\\pet_portrait\\master_keyed.png 存在；assets_pet_build\\master.png（529872B）；desktop-pet-electron\\assets\\models\\cybergf\\character.png 存在；dist\\LoveAI\\_internal\\assets\\pet_portrait\\master_keyed.png 随包 | 无 |
| B1 | 随包分发：ollama.exe 随包 + 封包前检测 | 已实现 | ollama_runtime\\ollama.exe 实存；dist_bundle\\payload\\ollama_runtime\\ollama.exe 随包 payload；app\\application.py:330 启动检测 | 无 |
| B2 | 封包前必查清单 8 条（机制） | 缺口（无成文清单） | tools\\installer\\ 仅 build_portable.ps1/LoveAI.iss/PATCHES.md/打包说明.md；全 docs 搜"封包前必查/必查清单/封包检查"无 8 条清单文档 | 补成文检查清单进 tools\\installer\\打包说明.md，或把证据行改为现有脚本检查项 |
| B3 | 体积红线取消/启动放宽，实测 26.3s 启动（决策） | 已实现（决策类） | 日志 L257 决策记录；无反向证据 | 无 |
| B4 | PyInstaller hiddenimports + 中文路径 mklink | 已实现（mklink 未见） | LoveAI.spec:184-188 hiddenimports＝collect_submodules('services'/'app'/'models')；:200-215 附加隐藏导入；"中文路径 mklink"在 spec/脚本中无命中 | hiddenimports 已实锤；mklink 部分补证据或删 |
| B5 | 备份/恢复按钮 | 已实现 | services\\backup_service.py:30 `class BackupService`；:5-9 zip 备份/定时备份/导入恢复/保留策略 | 无 |
| B6 | 隐私：明文 SQLite 如实告知，🟡 encrypt_chat_history 空开关 | 已实现（🟡 属实） | CHANGELOG.md:182/:204 自承"encrypt_chat_history 为无人消费的空开关，对外不得宣称已加密"；docs\\功能需求文档.md:1126 明文 SQLite 如实登记 | 无 |
| B7 | 个人身份/密钥不入库 | 已实现 | .gitignore 含 `secrets.*`、`*.key`、`*.master_key`、`.master_key` | 无 |
| B8 | 插件系统：.md Skill + Python 插件（一切皆插件） | 已实现 | services\\plugin_service.py 实测 30929B/601 行，与声称"601行"逐位吻合 | 无 |
| B9 | 本地 skill 为绝对主体 | 已实现（偏弱） | skills\\ 目录存在但实测仅 4 项（恋爱婚姻/ 目录、conflict_repair.md、invitation.md、skill_list.json） | "绝对主体"表述与目录规模不符，建议补登或改口径 |
| B10 | 技术债务：好功能接上旧产物先吸收再删（机制） | 已实现（机制类） | 登记 R3.3-54/74；Backups 目录与 .bak 文件链佐证"先吸收再删" | 无 |
| B11 | 性能监控/启动探针 | 已实现 | services\\startup_probe.py:3 probe_all_services；:61 _check_ollama；:96 _check_free_sources | 无 |
| B12 | 模块权限+配置备份 | 已实现 | services\\batch9_admin.py:11 `class ModulePermission`（保守/平衡/激进三模板）；:20 `class ConfigBackup`（backup/restore）；实测 24 行纯函数，与声称类名逐一吻合 | 无 |
| B13 | 分发打包：便携/安装双模式 | 已实现 | services\\runtime_paths.py:57 "exe 同目录存在 portable.flag 空文件→便携模式"；tools\\installer\\LoveAI.iss（7988B）；build_portable.ps1:64-66 写 portable.flag；打包说明.md 双版本对照表完整 | 无 |
| B14 | 多端同步（手机 root），⬜ 无实现 | 已实现（⬜ 属实） | 全工程 services/app 无手机端/同步模块；与日志"无实现"自承一致 | 无 |

## 分片C 日志遗漏候选

- browser_ai\\profile_manager.py：ProfileManager 登录态复用/多任务隔离/storageState 导入导出（约 160 行）——建议挂接 L16 证据行
- desktop-pet-electron\\renderer\\js\\atmosphere.js：桌宠氛围背景层（2695B）——建议补登 M3/M6 实现侧
- desktop-pet-electron\\renderer\\js\\audio-player.js：TTS 音频播放控制（4609B）——建议挂 M8 语音链路
- desktop-pet-electron\\renderer\\js\\bubble.js：对话气泡组件（1092B）——建议补登 M1
- desktop-pet-electron\\renderer\\js\\dh-view.js：数字人视图组件（7849B）——建议挂 M8
- desktop-pet-electron\\renderer\\js\\emotion.js：桌宠表情系统（3680B）——建议挂 M6
- desktop-pet-electron\\renderer\\js\\image-character.js：非 Live2D 图片角色模式（5005B）——建议挂 M3
- desktop-pet-electron\\renderer\\js\\interaction.js：点击/拖拽交互（3869B）——建议补登 M1
- desktop-pet-electron\\renderer\\js\\memory_continuity.js：记忆连续性（1448B）——建议补登 M7
- desktop-pet-electron\\renderer\\js\\pet-frames.js：帧动画播放（5865B）——建议挂 M2/M6
- desktop-pet-electron\\renderer\\js\\placeholder.js：占位角色（5554B）——建议补登 M3
- desktop-pet-electron\\renderer\\js\\settings-panel.js：桌宠设置面板（9678B）——建议挂 M12（settings.json 统一的渲染侧）
- desktop-pet-electron\\renderer\\js\\state-machine.js：桌宠状态机（1989B）——建议补登 M7
- desktop-pet-electron\\renderer\\js\\tts.js：桌宠 TTS 接线（2634B）——建议挂 M8
- desktop-pet-electron\\renderer\\js\\voice-input.js：桌宠语音输入（4868B）——建议挂 M8
- desktop-pet-electron\\electron\\auto-launch.js：开机自启（electron/ 子进程）——建议补登（日志无对应行，落 B 区或 M 区）
- desktop-pet-electron\\electron\\dh-manager.js：数字人生命周期管理（electron/ 子进程）——建议挂 M8
- services\\chinese_eot.py：中文 EoT 端点检测——建议挂 L10 Smart Turn 证据行
