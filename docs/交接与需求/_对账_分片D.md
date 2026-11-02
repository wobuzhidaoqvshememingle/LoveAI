# 分片D 对账结果（共 47 项）

> 范围：第二章微信链路 / 第三章自研小模型主线 / 第四章双轨情感 / 第五章借鉴登记 / 第七章 bug 清单 / 尾部 10-26~27 登记 + 全局"日志遗漏"盘点。
> 方式：只读对账（Read/Grep/Get-ChildItem/Get-FileHash 真实输出），未改任何代码；weights_c_v4.bin 仅做只读 SHA256 实测。
> 对账时间：2026-10-28。

## 一、声称项对账表

| # | 日志位置 | 声称(摘要) | 结论 | 证据(文件:行号/实测) | 建议 |
|---|---|---|---|---|---|
| 1 | L311 | R3.3-70 微信暂缓、纯文件解密链路保留 | 已实现 | services\wechat_db_decryptor.py 19315B 落盘；tools\wechat_db_decryptor.py 8565B 副本 | 维持 |
| 2 | L314 | 蛋卷会话全量导入 danjuan_incremental_import，11,608 条、单事务 | 已实现 | scripts\danjuan_incremental_import.py 14457B；docstring L16"全量导入后 11,608 条"；L231 注释"真实写入（单事务）"；tests\test_danjuan_incremental_import.py 8423B | 维持 |
| 3 | L315 | 远程桌面读微信方案（rdp_server→rdp_client→PrintWindow→扫红点#FA5151→OCR→事件） | 已实现 | 代码链全在：python\rdp_server.py/rdp_client.py、local_rdp_server.py/client.py/pipe_server.py/pipe_client.py/pipe_selftest.py、screen_mirror.py（本地屏幕镜像）、screen_read.py（三级 fallback）、ui_tree.py（UIA 只读控件）、wechat_ocr_reader.py（docstring"从 RDP 客户端窗口 PrintWindow 抓帧，扫红点+OCR"）、safe_wechat_listener.py（截屏+OCR 零封号监听） | 日志可补登各 Python 实现文件名（现仅写方案名） |
| 4 | L316 | 已否决方案清单（DLL注入/UIA枚举微信窗/直接PrintWindow截微信窗/SmsForwarder/WeFlow） | 已实现(决策记录) | 纯决策口径，无需代码；WeFlow 第九章 L552 已验死路一致 | 维持 |
| 5 | L335 | tokenizer_char.json 词表 4420 tokens | 已实现 | 实测 python 解析 tokenizer_char.json：stoi=4420 | 维持 |
| 6 | L335 | tokenizer_char.json = 147843B | 缺口(口径过期) | 实测现文件 56232B；旧版留档 models\loveai_gpt\tokenizer_char.json.polluted_20261027 = 148305B。词表数仍 4420，但 10-27 文件被重生成、日志体积未更新 | 补登"10-27 tokenizer_char.json 重生成（旧版 polluted 备份）"，体积改为现口径 |
| 7 | L339 | model_step{1000,2000,3000}_v4.pt 各 49996275B | 已实现 | 实测三个文件均 49996275B | 维持 |
| 8 | L345/L616 | weights_c_v4.bin = 49969482B | 已实现 | 实测 49969482B | 维持 |
| 9 | L674/L692 | weights_c_v4.bin SHA256 = C3F9AE1A...DD4E5（RPE 版终裁） | 已实现 | Get-FileHash SHA256 实测 = C3F9AE1AE64B760E2F2C5E93929AC7D93D7CB8B889263E676DECC8A9115DD4E5，逐位一致 | 维持；L365 的 F3F2933D 为旧版，日志已自洽迭代 |
| 10 | L346 | vocab_char.txt = 42918B、4421 行 | 已实现 | 实测 42918B | 维持 |
| 11 | L347 | tokenizer_char.c/.h 字符级哈希查表 | 已实现 | c\pet\tokenizer_char.c 2447B + tokenizer_char.h 678B | 维持 |
| 12 | L348/L615 | test_gpt_c.exe = 70733B | 已实现 | 实测 c\test_gpt_c.exe = 70733B；旁有 test_gpt_c_arg.exe/cfg/night 等衍生版 | 维持 |
| 13 | L367 | gpt_c_5outputs.txt = 1285B | 已实现 | 实测 1285B | 维持 |
| 14 | L369 | GENERALIZATION_REPORT.md = 2130B | 已实现 | 实测 2130B | 维持 |
| 15 | L375/L600-606 | 3.4.2 第二轮续训 train_v4_cont2.py；model_step11000_v4.pt 49996357B | 已实现 | python\train_v4_cont2.py 5112B（docstring"从 step10000 续训到 20000"）；实测 model_step11000_v4.pt = 49996357B | 维持 |
| 16 | L671 | RPE 续训 model_step1000_rpe.pt | 已实现 | 实测 49996357B；旁有 model_step500/1500_rpe.pt；python\train_v4_rpe.py 5250B + sampler_rpe.py 3312B | 维持 |
| 17 | L384 | pet_trigger.c 主动触发器 | 已实现 | c\pet\pet_trigger.c 1865B + pet_trigger.h 1417B | 维持 |
| 18 | L387 | 107+ 个 .c 真编译进 exe | 已实现(口径基本) | 实测 c\ 下 .c=192、.h=87（含 _test.c 测试件），非测试编译单元约 100+，与"107+"口径相容 | 维持 |
| 19 | L399/L119 | affection_engine loyalty 独立维度（反制线主指标） | 已实现 | services\affection_engine.py L119-129"R3.3-78 双轨指标：忠诚度 loyalty 独立维度"，LOYALTY_KEY="loyalty"，L392/L594 落库 | 维持 |
| 20 | L403 | 挽回线"不单独做 ex_recovery 模块" | 缺口(口径矛盾) | 实际存在独立模块：c\ex\ex_recovery.c 5594B（首行"分手挽回 5 阶段状态机"）+ ex_recovery.h 1544B + ex_test.c/ex_test.exe | 日志需更正：挽回线已独立成 ex/ 模块（5 阶段状态机：急性期→断联→厘清→首探→重建→巩固），与"不单独做"口径不符 |
| 21 | L415 | rules/backtest.c | 缺口(路径不符) | 实际落点 c\learning\backtest.c 2461B，非 rules\backtest.c | 更正路径登记 |
| 22 | L415 | rules/risk_mgmt.c | 缺口 | rules\ 下无 risk_mgmt.c；最接近 rules\risk_control.c 1730B + risk\risk_stop.c 1610B | 核实真实落点后更正文件名 |
| 23 | L415 | gateway/expected_value.c | 已实现 | c\gateway\expected_value.c 1804B + .h 473B | 维持 |
| 24 | L415 | rules/multi_factor.c | 缺口 | rules\ 全目录无 multi_factor.c（已列全 rules\ 37 个 .c，无此项） | 核实是未实现还是文件改名，日志更正 |
| 25 | L418 | pet_trigger.c 注意力成本 / chat_analysis/ai_detect.c（识别对方是否用 AI 回复） | 缺口(后者) | pet_trigger.c 已落；chat_analysis\ 下仅 chat_analysis.c/h/chat_cli.c，无 ai_detect.c | ai_detect.c 未实现或改名，日志补登状态 |
| 26 | L422 | counter.c 露馅检查 / implied_meaning.c | 已实现 | c\counter\counter.c 6620B；c\rules\implied_meaning.c 2396B | 维持 |
| 27 | L423 | rules/peak_end.c 峰终定律 | 已实现 | c\rules\peak_end.c 1055B + .h | 维持 |
| 28 | L424 | generate.c / gateway/chain.c / gateway/load_balance.c / rules/self_evolve.c / two_stage_gen.c / memory/fec.c | 已实现 | generate.c 10702B；gateway\chain.c 4167B；gateway\load_balance.c 585B；rules\self_evolve.c 1573B；two_stage\two_stage_gen.c 1834B；memory\fec.c 537B | 维持 |
| 29 | L444/L529 | tts.js 已接桌宠加载链（app.js 调用点） | 已实现 | renderer\js\tts.js 2634B；app.js L626 `ttsSay(text, emotion, audioPlayer)` | 维持 |
| 30 | L445/L529 | memory_continuity.js 已接（app.js 调用点） | 已实现 | memory_continuity.js 实测 1448B；app.js L622 `[memory_continuity] mc.final_prompt` | 维持 |
| 31 | L446 | pet/pet_voice.c 待建 | 缺口(进度未登) | 实际已落地：c\pet\pet_voice.c 1562B（首行"桌宠 TTS（Windows SAPI，零依赖）"）+ pet_voice.h | 日志"待建"应更新为已实现 |
| 32 | A1 L472 | free_model_router 429 双计 → _record_429 统一计一次 | 已实现 | services\free_model_router.py L1464 `def _record_429`，调用点 L1684 单次 | 维持 |
| 33 | A2 L473 | 跨 provider 同名污染 → channel_key(provider:model) | 已实现 | free_model_router.py L1362 `def _channel_key`，全文 20+ 处统一用 | 维持 |
| 34 | A3 L474 | digital_twin confidence 不写死 0.6 | 已实现 | digital_twin.py L1002-1016 从 LLM 返回 parsed 提取 confidence 再 cap；离线兜底=0.5（L428-464），非 0.6 | 维持 |
| 35 | A5 L476 | Electron 成功不预创建 Qt3D | 已实现 | app\application.py L1140-1142 `_electron_ok ... if not _electron_ok` 才建 Qt3D | 维持 |
| 36 | A6 L477 | pet_ws_server 二进制 PCM 不再静默丢弃 | 已实现 | app\pet_ws_server.py L195-201 注释"原来直接 return 丢弃二进制 PCM"，现记日志+预留语音钩子 | 维持 |
| 37 | B1/B3 L483/L485 | 多 Key 池 + 并发竞速改造 | 已实现(实现口径微差) | free_model_router.py L1650-1654 `ThreadPoolExecutor, as_completed` 并发首成返回（日志写 asyncio.gather，实际为线程池实现，功能等价） | 日志可注明实现为 ThreadPoolExecutor |
| 38 | B2 L484 | wechat_key_extractor raw_key 模式 | 已实现 | services\wechat_key_extractor.py L270 step=16、L273-274 `mode="raw_key"`（先快后慢） | 维持 |
| 39 | B4 L486 | boost_glide POMDP belief 回写 | 已实现 | services\boost_glide_planner.py L285-292"修复H3：belief...奖励回流到 Q 值"，belief_entropy×info_gain 入 q | 维持 |
| 40 | B5 L487 | deception_detector CUSUM 接主评分（第六维） | 已实现 | services\deception_detector.py L1291-1315"修复H4：CUSUM过程控制接入主流程"，cusum_update/cusum_alarm | 维持 |
| 41 | B6 L488 | attribution_registry.py 假账修复后写正式库 | 缺口 | services\attribution_registry.py 全盘不存在；仅 scripts\audit_claims.py L33 引用该路径；最接近的现存文件 services\stress_attribution.py 25882B | 核实是改名 stress_attribution.py 还是文件丢失，日志补登真实落点 |
| 42 | V6 L507 | app.js 双键兼容 currentModel/currentCharacter | 已实现 | app.js L473 `settings.currentCharacter || settings.pet.currentModel`，L471-472 注释原 bug | 维持 |
| 43 | L609/L612 | Qwen 蒸馏 loveai-qwen05b:latest；teacher_generate.py/merge_distill.py 就绪 | 已实现 | ollama manifest 存在于 archive\C_LoveAI_gate4\ollama_data\...\library\loveai-qwen05b；python\teacher_generate.py 3928B、merge_distill.py 2276B、batch_generate_select.py 3935B | 维持（模型已随 gate4 归档） |
| 44 | L620 | training_engine.py 自动训练闭环改造 | 已实现 | services\training_engine.py 38353B 落盘 | 维持 |
| 45 | L651 | 90 条跨学科机制补充包 39495B | 已实现 | docs\跨学科机制补充包_90条_20261026.md 实测 39495B | 维持 |
| 46 | L704-717 | Hermes（skill_grown.py/honcho_user_profile.py）+ MPT（batch_generate_select/teacher_generate reason/providers.toml+llm_router/clip_dispatcher） | 已实现 | skill_grown.py 3372B、honcho_user_profile.py 5220B、clip_dispatcher.py 2434B、llm_router.py 11838B、config\providers.toml 801B；设计文档 docs\hermes_借鉴落地设计.md 2193B、docs\mpt_借鉴落地设计.md 2215B | 维持 |
| 47 | L728-739 | 通宵 12 活交付物（c_side_compare_通宵/code_review_通宵/all_training_cleaned.jsonl/smoke_five_modules.py/auto_compare.py/wechat_vision_collect_design.md/wuyou_panel_reference.md/architecture_current.md/morning_verify.ps1/verify_night_shift.py/wechat_db_reader_integration.md） | 已实现 | 23 个目标文件全部落盘：data\c_side_compare_通宵_20261027.md 4082B、docs\code_review_通宵_20261027.md 6759B、data\training\all_training_cleaned.jsonl 6,039,192B、scripts\smoke_five_modules.py 4923B、c\auto_compare.py 4921B、docs\wechat_vision_collect_design.md 11512B、wuyou_panel_reference.md 6333B、architecture_current.md 9408B、scripts\morning_verify.ps1 10024B、verify_night_shift.py 5944B、wechat_db_reader_integration.md 5536B；另 adversarial_engine.py 25360B + logs\adversarial_engine_demo_20261027.txt 13960B + scripts\demo_adversarial_engine.py 7018B | 维持 |

**小计：已实现 39 项；缺口 8 项（#6/#20/#21/#22/#24/#25/#31/#41，其中 #21 为路径更正、#31 为进度滞后登记）。**

---

## 二、分片D 日志遗漏候选（全局盘点）

> 判定法：目录全量清单 ∩ 日志全文提及文件名（正则抽取全 log 文件名后比对），未被日志点名、且头部注释能一句话说明功能者。

### A. services\loveai_gpt\python\ 顶层（45 个候选）

| 模块 | 功能（据头部注释/docstring） | 建议补登位置 |
|---|---|---|
| analyze_corpus.py | 统计训练语料高频情感词，产出标签体系+话术库候选 | 第三章 3.2 数据管道 |
| clean_legacy_chat.py | 从 legacy chat_history.json 抽真实对话对 | 第三章数据管道 |
| cloud_gateway.py | L3 云端兜底网关（被 gateway/cloud_web.c spawn） | 第五章 OpenClaw Zero Token 行 |
| daily_review.py | 每天自动复盘 | 第十章"AI 自动做" |
| deep_analysis.py | 深度分析组件 | 第五章/待办 |
| draft_killer.py | 话术草稿毙稿筛选（含 test_draft_killer.py） | 第五章 5.1 |
| dual_ai_evolution.py | 双 AI 互问进化 | 第五章全能助手审查类行 |
| experience_log.py | 经验日志（采纳率记录） | 第十章反馈飞轮 |
| export_tokenizer_char.py | tokenizer_char.json→vocab_char.txt（C 侧读） | 第三章 3.3 |
| export_weights.py | v1/v2 旧版 torch→C .bin 导出 | 第三章 3.3 历史 |
| four_color_signal_density.py | 四色信号密度分析（含测试） | 第五章 5.1 |
| four_layer_bridge.py | 四层记忆桥接 | 第三章 3.5 记忆层 |
| free_token_router.py | 免费 token 路由（与 free_model_router.py 并存的另一路由实现） | 第七章/第五章网关 |
| full_chain_smoke.py | 三批落库全链路真实联测 | 第八章待办 |
| image_b_channel.py | 图像 B 通道采集 | 储备项 |
| infer_v3.py | v3 自回归 greedy 推理脚本 | 第三章 3.1 病根（v3 遗物） |
| input_pipeline.py | 训练输入管道 | 第三章 3.2 |
| ioi_iod_detector.py | IOI/IOD 兴趣指标检测（含测试） | 第五章 5.1 |
| merge_dedup.py | 语料合并去重 | 第三章数据管道 |
| no_contact_timer.py | 断联计时器（含测试） | 第五章 5.1 |
| ocr_franken.py | OCR 拼接（frankenstein 式）+ _verify_franken_fallback.py | 第二章微信 OCR |
| online_learning.py | 在线学习回测：按采纳/不采纳周更策略胜率权重 | 第十章反馈飞轮 |
| race_gateway.py | L1(纯C)/L2(ollama) 竞速网关，谁快用谁，5s 超时 | 第五章算力众筹/第五章 5.1 |
| real_data_smoke.py | 真实数据冒烟 | 第八章 |
| reed_solomon.py | Python 版 RS 纠错（聊天记录解密容错，GF2^8） | 第五章算力众筹（memory/fec.c 已登，Python 对应件未登） |
| relation_graph.py | 关系图谱 | 第四章双轨情感 |
| reply_quality_scorer.py | 回复质量打分（含测试） | 第五章 5.1 |
| reverse_check.py | 逆向自检（"怎样必然搞砸"反着做减法） | 第五章 5.1 |
| run_all_tests.py | 一次跑 5 个算法模块单测汇总 PASS | 第九章机制 |
| safe_operation.py | 安全操作纪律封装 | 第九章纪律 |
| safe_wechat_listener.py | 截屏+OCR 微信新消息监听（零封号） | 第二章 L315 远程桌面方案（Python 实现未点名） |
| sampler_rpe.py | RPE 间隔重复+ZPD 课程采样器 | 尾部 RPE 续训节 |
| screen_distill.py | 录屏蒸馏框架：手动操作一遍录键鼠+帧差输出回放 json | 储备（安卓/自动化） |
| screen_mirror.py | 本地屏幕镜像服务（录屏式） | 第二章远程桌面方案 |
| screen_read.py | 三级 fallback 读屏调度 | 第二章远程桌面方案 |
| self_improve.py | 自我改进主件（12924B） | 第十章/第五章自进化 |
| skill_3d_generate.py | 3D 生成技能（含 2026-10-25 纠正记录） | 第九章"已验死路 TRIPO_API_KEY"行 |
| skill_auto_distill.py | 自动蒸馏技能 | 1.12 Qwen 蒸馏路线 |
| trace_log.py | 决策轨迹记录（每条回复记为什么这么回，可回放） | 第十章 AI 自动做 |
| train_continue.py / train_v2.py | v1/v2 旧训练脚本（从 step4000 续） | 第三章 3.1 历史病根 |
| train_v4_cont.py / train_v4_cont2.py / train_v4_rpe.py | v4 三轮续训脚本本体（日志只提 .log 与 .pt） | 第三章 3.4 各节 |
| ui_tree.py | UIAutomation 标准控件树只读 | 第二章 L315"写"功能预备 |
| vector_memory.py | 向量记忆 8966B | 记忆连续性层 |
| verify_named_pipe.py | named pipe 本地回环独立验证（监工用） | 通宵记录 |
| vision_collector.py | 视觉采集器 19006B | 第二章 wechat_vision_collect_design 对应实现 |
| wechat_db_export.py | 微信解密库导出 | 第二章纯文件链路 |
| wechat_ocr_reader.py | RDP 窗口 PrintWindow 抓帧+红点+OCR | 第二章远程桌面方案核心实现（未点名） |
| local_rdp_server.py / local_rdp_client.py / local_rdp_pipe_server.py / local_rdp_pipe_client.py / local_rdp_pipe_selftest.py | 本地 RDP 命名管道链路 5 件套 | 第二章 L315（仅写方案名） |

### B. app\ 顶层与 widgets\（18 个候选）

| 模块 | 功能 | 建议补登 |
|---|---|---|
| background_scheduler.py | v2.0 后台定时调度器 | 第十章系统后台 |
| pet_config.py | 桌宠共享配置（R3.3-76 双端一致） | 3.5 桌宠层 |
| pet_launcher.py | Electron 桌宠进程拉起器（生命周期托管） | 第七章 A5 关联 |
| signals.py | 全局信号定义 | 架构附录 |
| wechat_detector.py | 微信窗口检测器 | 第二章 |
| window_manager.py | v3.0 四档窗口管理器 | 第六章 C1 |
| widgets\analysis_output_card.py | R3.3-22 单轮分析输出悬浮卡 | UI 清单 |
| widgets\chat_overlay.py | 代聊悬浮窗 | UI 清单 |
| widgets\consult_mini.py | 咨询小窗 | UI 清单 |
| widgets\digital_twin_panel.py | 数字分身管理面板（需求26.2.10） | UI 清单 |
| widgets\float_ball.py | 悬浮球双模式 | UI 清单 |
| widgets\four_windows.py | 四档窗口基础框架 | UI 清单 |
| widgets\immersive_voice_window.py | R3.3-49 沉浸式语音交互窗 | UI 清单 |
| widgets\kanban_widget.py | 任务看板（需求26.2.5） | UI 清单 |
| widgets\profile_optimize_card.py | 个人资料优化建议卡（需求23.7） | UI 清单 |
| widgets\quick_panel.py | 右侧快捷面板（26.3.14） | UI 清单 |
| widgets\status_bar.py | 迷你状态栏 | UI 清单 |
| widgets\training_settings_widget.py | v3.0 AI 反哺训练设置面板 | 第八章训练链 |
| browser_ai\profile_manager.py | 浏览器登录态复用+多任务隔离（浏览器自动化能力） | 第五章 OpenClaw Zero Token 落地 |

### C. desktop-pet-electron\renderer\js\（14 个候选）

| 模块 | 功能 | 建议补登 |
|---|---|---|
| atmosphere.js | 氛围层 | 5.3 桌宠渲染层 |
| audio-player.js | 音频播放封装 | 5.3 TTS 链路 |
| bubble.js | 聊天气泡组件 | 5.3 |
| emotion.js | 情绪状态映射 | 第四章双轨 |
| image-character.js (R3.3-82) | 图片角色渲染升级 | M3 桌宠 |
| interaction.js | 用户交互逻辑 | M3 |
| model-loader.js | 模型/角色加载器 | M3 |
| pet-frames.js (R3.3-82) | 桌宠帧动画 | M3 |
| placeholder.js | 占位组件 | M3 |
| settings-panel.js | 设置面板 | 5.3 |
| state-machine.js | 桌宠人格状态机 | 3.5 人格状态机 |
| voice-input.js | v2 真麦克风语音输入 | 5.3 |
| ws-client.js | WebSocket 客户端（对应 pet_ws_server） | 第七章 A6 关联 |
| dh-view.js | 实时数字人视图（local 模式直连驱动 WS） | 第八章 #6 LivePortrait 叠加层 |

### D. services\loveai_gpt\c\ 未点名的重要第一方模块（约 40 个，按域分组）

| 域 | 模块（功能据头部注释） | 建议补登 |
|---|---|---|
| rules\ 心理效应族 | rosenthal.c（罗森塔尔正面强化）/ gottman.c（四骑士硬约束）/ attachment.c（依恋类型推断+模板池）/ tom.c（ToM 三槽+"没事"改写）/ oxytocin.c（绑定进度门控）/ imprint.c（印刻）/ anchoring.c（锚定）/ exposure_effect.c（曝光效应）/ loss_aversion.c（损失厌恶） | 第五章 5.2 八条连线（X4 印刻/X5 锚定 等可点名落点） |
| rules\ 策略族 | repair.c（台阶检测）/ repair_channel.c（吵架>5轮转语音）/ meetup_push.c（推约会）/ silence_mode.c（她生气进沉默）/ global_optimum.c（安全话题打转检测）/ no_laziness.c（反偷懒）/ probe_detect.c（试探反试探）/ prove_understanding.c / reopen_tone.c（复联正向开场）/ trust_gate.c / emotion_bank.c / closing.c / cwnd.c（TCP慢启动）/ pitfalls.c（避坑闸六条）/ bayesian_state.c / fsm.c（8意图分类）/ detour.c（迂回）/ escalate.c（吵架断路器） | 第五章《冒姓琅琊》/峰终/情绪银行各行的实际落点 |
| memory\ | four_layer.c（四层记忆+神经元衰减，13KB）/ audit_chain.c（L1原始/L2结论/L3综合可审计链）/ consistency.c（承诺兑现率）/ memory_compress.c（三档压缩） | 3.5 桌宠记忆层 |
| gateway/router | cloud_web.c（L3 云端兜底 spawn python）/ confidence.c（置信度评估）/ local_gguf.c（L2 本地 curl 调 ollama）/ circuit.c（断路器三态）/ tool_router.c（三维路由+四层 fallback）/ reply\ev_rank.c（候选回复按 EV 排序） | 第五章算力众筹行 |
| 工程基座 | core_principle.c（最底层元规则）/ real_logic.c（12 模块真逻辑）/ observe_act_loop.c（观察→决策循环，借 FIRERPA）/ task_system.c（三维路由+避坑闸+断路器+经验日志+长征8条）/ skills\skills.c+skills_gates.c（技能库+三道闸）/ lazy\lazy_loader.c（MapViewOfFile 懒加载骨架）/ automation\backend.c（rdp_server 抽象，可换 vPhone）/ atomic_write.c / path_check.c / selfcheck.c / trace.c / verify.c | 3.5"C 侧工程落地" |
| 模型训练 C 侧 | v4_main.c（langya 全链路主程序）/ model_fwd.c（forward-only 推理）/ adamw.c / train.c（纯 C 训练最小版）/ tokenizer.c | 第三章 3.3 |
| pet\ | pet_voice.c（SAPI TTS，日志误标"待建"）/ pet_sleep.c（睡眠状态机）/ pet_local_rdp.c（本地远程桌面窗口）/ interrupt_detect.c（打断识别，Realtime-Venus 对应件）/ bezier_mouse.c / dxgi_capture.c / h264_encode.c / jpeg_encode.c 等 | 第五章 Realtime-Venus 行 / 3.5 |
| ex\ | ex_recovery.c（分手挽回 5 阶段状态机） | 第四章（口径更正，见对账 #20） |
| bayesian\ | markov.c（马尔可夫关系状态转移）/ relationship_bayes.c | 第五章 X6 贝叶斯连线 |

---

## 三、缺口清单（逐条）

1. **#6 tokenizer_char.json 体积口径过期**：现 56232B≠日志 147843B（词表 4420 仍正确，旧版留 .polluted_20261027 备份）——10-27 重生成未回写日志。
2. **#20 ex_recovery 口径矛盾**：日志称"不单独做 ex_recovery 模块"，实际已有独立 c\ex\ex_recovery.c（5 阶段挽回状态机）+ .h + 测试件。
3. **#21 rules/backtest.c 路径不符**：实际在 c\learning\backtest.c。
4. **#22 rules/risk_mgmt.c 不存在**：最接近 rules\risk_control.c / risk\risk_stop.c。
5. **#24 rules/multi_factor.c 不存在**：rules\ 全目录无此文件。
6. **#25 chat_analysis/ai_detect.c 不存在**：chat_analysis\ 目录无此文件。
7. **#31 pet/pet_voice.c 进度滞后**：日志标"待建"，实际已落地 SAPI TTS。
8. **#41 attribution_registry.py 缺失**：B6 修复落点文件不存在，仅 audit_claims.py 引用；最接近 services\stress_attribution.py，需确认改名或丢失。
