
---

## 2026-10-27 03:31–04:30 阶段三 · 子代理167812（需求日志 8.2 #6/#7/#8/#12 四待办处理）

时间锚点：开工 03:31:11，训练 PID 14172 存活（CPU 满载期间全程规避 torch 重活）。

### A. P1-7 关系时间线/危机预警/性别自动切 UI —— 真做 ✅

**数据接口核实（真实源码精读）：**
- crisis_alert()：`services/batch6_tasks.py:49`，五级信号→{level 正常/黄/橙/红, score, repair_task}；facade 薄封装 `app/service_facade.py:5542 get_crisis_alert(pid)`
- 关系时间线：`app/widgets/common/timeline_widget.py` 已在 `main_window.py:709-711` 人物档案页挂载（2026-10-10 已完成，非本次新增），数据源 `facade.get_affection_history`
- 性别自动切：`services/batch7_group3.py:14 detect_gender(text)`；facade L2286 analyze_chat 内既有粗判回写接线

**本次产物：**
- 新建 `app/widgets/common/crisis_gender_panel.py`（危机预警三色等级徽标 + 信号分 + 修复任务 + 性别自动识别切换按钮，全部走 facade 真实接口，零写死）
- `app/service_facade.py` 追加 `auto_detect_gender(pid)`：读 chat_messages 最近50条→detect_gender→best-effort 回写 persons.gender
- `app/widgets/main_window.py`：import + 人物档案页时间线下方挂载 + 两处刷新钩子联动 + `_on_gender_switched` 回调
- 备份：main_window.py.bak_167812_20261027、service_facade.py.bak_167812_20261027（改前）

**真实运行输出（.venv python + loveai.db 只读/副本库）：**
- crisis_alert({})→正常/score0；{trust3,freq60}→橙/4；{neg65,slow}→橙/3；{neg70,trust4,freq60,noreply3}→红/8
- detect_gender('她的口红和新包包真好看')→女；('周末开车去打球，兄弟们约好')→男
- 副本库端到端：auto_detect_gender('0d3d74cd') 读真实聊天17442字→检测=女→prev=female→switched=False（与库一致）；get_crisis_alert→正常
- offscreen 渲染 PNG：`docs/交接与需求/_evidence_167812/crisis_gender_panel_offscreen.png`（红级徽标/金色修复文案/靛蓝按钮布局正确；headless 环境中文字体回退为方框，生产 Windows 字体下正常）

**SHA1：** crisis_gender_panel.py A89EECB4038F74A3635CB277BF76373619E0D2B1；main_window.py 425F5DB2938BDBB831FBF9A9E1E6E60CCF60FA19；service_facade.py FE315A67BFD3758D1A92E9C934E2714D59F162E1；verify_taskA.py E6A9C6C5D63B5060152E54369B57E6C15E53B754；PNG 9CA9E8A6D85E263A97F37E18044770BB873B1FB9

### B. P1-8 livekit 本体 —— 评估 ✅（SDK 已装，连接卡点=凭证）

- voice_pipeline.py:922 `LiveKitPipelineAdapter` 懒加载探测设计核实
- 实测：.venv 内 livekit 1.1.20 + livekit-agents 1.8.5 **已安装**（原"本体待装"缺口实际已消）
- 实例化 adapter → `livekit_available = True`；无凭证 connect() → fail-closed NotImplementedError 真实抛出（"已安装但未提供 LIVEKIT_URL/TOKEN，拒绝静默空连"）
- 带假 URL/Token connect() → 走到 AgentSession 构造，报 "There is no current event loop"（异步运行时未起）后降级空转——证明代码路径真实可达 SDK 层
- **卡点⛔**：真实通话需 ① livekit server 端点（自建 livekit-server 或云项目 wss://）② API key/secret 签发 room token ③ asyncio 运行时接线。所需输入：用户提供 livekit 账号/自建 server 决策。
- .workbuddy python 无 livekit 包；考虑到生产 voice pipeline 跑在 .venv 且 SDK 已可用，不重复往 .workbuddy 安装。
- 证据：verify_taskB.py SHA1 1259E82F4E5CCBDF137B13123D5875474DF990E1

### C. P1-12 记忆连续性 + BreezeTTS2 真接入 —— 真修 ✅（发现 merge 丢接线并补回）

- **实锤发现**：c2f 合并后 F 盘工作树 `desktop-pet-electron/renderer/js/app.js`（30360B 版）已丢失 tts/memory 两模块的 import 与调用点——需求日志 L444/L445 "已真接"在工作树实际为假；两模块孤立在 services/loveai_gpt/renderer/js/（旧草稿 2414/2464B，IIFE 无 export，接不上）
- 修复：从 merge 备份 moved_from_c 取回正式 ES module 版（tts.js 1570B / memory_continuity.js 1448B）拷入 renderer/js/；app.js 补 L18-19 import + ai_speak 内 memoryTone 语气反推日志 + ttsSay 兜底调用（备份 app.js.bak_167812_20261027）
- **顺带修假路径**：tts.js breezeSay 原是 TODO 注释空壳 → 改为真实 POST fetch 127.0.0.1:9880/tts（2s AbortController 超时，不可达 fail-soft 回退占位，真 blob 出来走 audioPlayer 同链路播放）（备份 tts.js.bak_167812_20261027）
- 真实验证：node v22 加载三模块——generateTone(75/吵架/猫/约会)→熟络+小心翼翼+投其所好+暧昧；ttsSay 占位引擎真执行；setEngine('breeze')→真 fetch 9880（当前未监听）→"fetch failed"→正确回退占位
- **BreezeTTS2 真引擎卡点⛔**：9880 端口未监听；models/ 下无任何 TTS 模型文件（仅 loveai_gpt checkpoint ledger）；项目现行真 TTS=edge-tts 7.2.8（语音桥 scripts/pet_voice_bridge.py）。所需：选定本地 TTS 模型（GPT-SoVITS 级数 GB 下载）+ 起 9880 服务；训练满载期间不下载大模型，待训练结束后补
- SHA1：app.js 394634E736A1013A33072C997A314EEDDE6D025C；tts.js 90E9B414F20C6B3C874E52D845F48697DB91350A；memory_continuity.js 868DC02751DB7C02BDD057A228350A4CF9494FDA

### D. P1-6 LivePortrait 叠加层 —— 接线改完 ✅，推理验证待空闲 ⏸

- 配置链核实：electron/dh-manager.js 优先读 userData(loveai-desktop-pet/digital-human/config.json)→回退 bundled(digital-human/config.json)；userData 原无 config.json，bundled mode=off 为生效配置
- 按用户拍板"打开"：bundled config.json 改 off→local（备份 config.json.bak_167812_20261027）；并按 app 自身 writeConfig 行为写 userData 全量副本 mode=local（两副本 SHA1 一致 770E31E043EFB62AA099FA0CBC81435E5A953A52）
- 权重已齐（无需下载）：pretrained_weights 共约 628MB——insightface 2d106det.onnx 4.8MB/det_10g.onnx 16.1MB/landmark.onnx 109.4MB + liveportrait appearance 3.2/motion 107.3/spade 211.5/warping 173.7/stitching 2.3 MB
- **推理验证卡点⛔（未跑通，如实记录）**：① .venv-liveportrait\Scripts\python.exe 已死（exit 103，指向旧 sandbox runtime，复活=重建 venv 重装 torch/onnxruntime，重负载大下载，训练在跑不做）；② .workbuddy python 缺 insightface（pip 安装需构建链/重下载），cv2 5.0.0/numpy 2.5.4/torch 2.14.1+cpu/onnxruntime 1.31.0 已具备；③ 历史 GTX1050 CUDA OOM 记录 + 8GB 内存，i7-8750H 帧率受限须如实提示。**单帧实测耗时未跑，绝不在此宣称已跑通**；补跑时机=训练结束/机器空闲后重建 venv（或 .workbuddy 补 insightface）再 driver.py 单张母版推理
- 安全兜底：mode=local 后 driver 起不来时 dh-manager fail-closed 广播 error→渲染进程回落 2D，不会崩桌宠

### 红线遵守
未碰 weights_c_v4.bin / knowledge\ / boost_glide_planner.py（SHA 未验改）/ PID 14172；正式 loveai.db 全程只读或副本操作；所有改动同目录 .bak。
