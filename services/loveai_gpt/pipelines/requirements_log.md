# LoveAI-GPT 需求日志 (requirements_log.md)

> 规则：每次新增需求 / 架构借鉴 / 重大设计决策，追加一条到这里。
> 日期格式：YYYY-MM-DD。每条要写清楚"为什么做、做什么、参考了什么、不做什么"。
> 这是活文档，不允许覆盖历史记录。

---

## 2026-10-24 — 借鉴 MiniCPM-V 4.7 LES 分片预取机制

**来源研究报告**：`services/loveai_gpt/pipelines/research_minicpmv_sharding.md`

**背景**：
调研面壁智能 MiniCPM-V 4.7-35B-A3B（2026-10-12 发布）如何把 35B MoE 压到手机上跑（~3GB 常驻、13+ tok/s）。核心机制叫 LES（Lookahead Expert Scheduling）：
- 权重按 expert 切片：主 `-les` 文件 + `experts/` 目录下 40 个 shard + manifest
- 算第 L 层时，后台线程预取第 L+1 层预判要的 expert
- 真 router 跑完后，已加载的 expert 直接算，没加载的边算边补
- 预判只影响加载顺序，不影响路由结果，不需要重训

**为什么我们要抄**（我们是 3-10M dense C 模型，不是 MoE）：
不是为了省显存（我们才 44MB），而是为了：
1. 冷启动快（现在一次性读 50 个散 .bin）
2. 多模块（dialogue/emotion/persona/router/critic）按需加载，常驻内存可控
3. 用户打字期间后台预取，回车即出字
4. 未来 persona 包 / 技能包可热切换

**要做的事（P0~P3 分阶段）**：
- P0：新建 `c/shard.h`、`c/shard.c`、`c/weights_manager.h`、`c/weights_manager.c`；把 50 个散 .bin 打包成 `core.bin + layer_X.bin + modules/*.bin + manifest.json`；`model.h` 的 `GPTModel` 挂 `WeightManager*`，`model.c` 的 `model_load` 改成只读 core，forward 循环里加 pin/prefetch/unpin。
- P1：加后台预取线程（Windows 原生 `CreateThread` + `CONDITION_VARIABLE`，不引 pthread dll），先做层间顺序预取（命中率 100%，最简单）。
- P2：扩 `router.h` 加 `router_predict_next_module()`，按关键词规则预判 emotion/persona/dialogue，预取对应模块片。
- P3：做 `persona_safe.bin` / `persona_avoidant.bin` 两个可切换包，测切换延迟。

**明确不做**（防止过度设计）：
- 不做 MoE（我们是 dense GPT）
- 不做量化（10M 参数 fp32 才 44MB，没必要）
- 不上 mmap / madvise / NUMA（片都才 5MB，malloc+fread 够）
- 不做投机解码（那是 DSpark 的活，跟分片无关）
- 不抄 MiniCPM 宣称的 5.86× 数字（那是 LES+量化+DSpark 三件套叠加，且无第三方复现）

**落地后必须测的三件事**：
1. `model_load()` 改造前后墙钟时间（`QueryPerformanceCounter`）
2. 生成 100 token 里 `wm_wait()` 真阻塞次数（miss 率）
3. LRU 命中 / 换出次数

**公开资料没讲透、需要后续看源码或实测的点**：
- LES 具体怎么预判下一层 expert（只说"cross-layer routing prediction"，没说算法）
- 内存里 expert cache 的 LRU 策略细节
- 40 个 shard 到底按 expert group 切还是按 layer 段切

**参考链接**：
- <https://www.aicoder.com/news/news-20261013-openbmb-minicpm-v-4-7-35b-a3b-on-device-moe>
- <https://we0.ai/articles/minicpm-v-4-7-35b-moe-on-iphone-les-and-l-9db57311>
- <https://threatfrontier.com/articles/minicpm-v-4-7-35b-moe-iphone-claim>
- <https://neuralspace.pro/en/blog/minicpm-v-4-7-on-device-moe/>
- <https://www.remio.ai/it/post/minicpm-les-brings-35b-moe-to-phones-without-restricting-experts-it>

## §20.26 vPhone 虚拟手机（预留）
- 以后安卓端 LoveAI 用虚拟手机跑真系统，行为上是真手机不会被检测
- 当前用远程桌面（rdp_server/rdp_client）方案，已抽象到 c/automation/backend.c/h
- 以后换 vPhone 只需改 backend.c 内部实现，AI 主流程不用改



## §20.30 《冒姓琅琊》跨学科深挖——9轮56个点
- 9 轮对话从网文《冒姓琅琊》挖出 56 个可借鉴机制
- P0 12 / P1 20 / P2 24
- 详细见 LoveAI-跨学科启发清单.md
- 已接：rules/fsm.c / cwnd.c / attachment.c / gottman.c / oxytocin.c / peak_end.c / anchoring.c / imprint.c / repair.c / closing.c / emotion.c / tom.c

## §20.31 防偷懒作为最底层第一条准则
- core/core_principle.c：所有模块必须遵守"不假做、不糊弄、真跑真接"
- 优先级最高，比任何业务规则都高
- 已接：core_principle.c（已跑通）

## §20.32 PowerToys 12 个功能全部自己 C 实现
- 不依赖外部程序（AutoHotkey / Python 脚本）
- 每个功能写成独立 c/xxx.c 模块
- 状态：框架在，部分已实现，部分 P2 壳子

## §20.33 远程桌面自己做
- OCR 自己写（ocr_templates.h）
- 读我们自己客户端窗口（PrintWindow），不读真实桌面
- 不调用 Tesseract / Windows.Media.Ocr
- 状态：ocr_templates.h 框架在，模板库不全（P1）

## §20.34 训练方案
- Python 先训完（train_v2.py），转权重到 C（weights_c.bin）
- 以后纯 C 训练（c/train.c）
- 状态：weights_c.bin 71MB 已生成，train_v2.py 还在写

## §20.35 挽回线嵌在引导线和反制线里
- 不是独立第三条线
- ex/ex_recovery.c 的逻辑嵌在 rules/ 和 counter/ 里触发
- 状态：ex_recovery.c 独立存在，需要嵌进主流程

## §20.36 双轨——引导线 + 反制线
- 引导线：健康建议（默认）
- 反制线：隐藏彩蛋 + 风险警告
- 不是两条独立路径，是每条回复同时带两面
- 状态：counter/counter.c 独立，需要和 rules/ 融合输出


## §20.37 本地远程桌面方案（自己给自己套一层）
- 截屏 → 编码 → 传输 → 解码 → 渲染 → AI 操作 → 操作事件传回映射
- 不是真远程，是本机套一层：AI 看到的是"远程桌面客户端窗口"，不是真桌面
- 好处：隔离 + 安全 + 不暴露用户真实操作
- 落地：python/rdp_server.py + rdp_client.py（已有雏形）

## §20.38 照片转 3D 模型做 3D 桌宠
- 工具链：腾讯混元 3D / Tripo Studio（生成）+ Mixamo（自动绑骨+动画库）+ Blender（减面导出 .glb）+ Three.js（WebGL 渲染）
- 动画映射：沉默→idle / 说话→talk / 被夸→wave / 被冷落→sad
- 2D 保留作 fallback，3D 是升级路径
- 详细见 c/PET_3D_BORROW.md

## §20.39 DeepSeek Bot 三角色分工
- 分析官（implied_meaning.c）：读懂对方话里话外
- 生成官（reply_pipeline.c + ev_rank.c）：3 候选选最优
- 风控官（counter.c + risk_control.c）：风险检查熔断
- 全局 registry.c 共享能力池（一次加规则三角色都能用）
- 详细见 c/DEEPSEEK_FIRERPA_BORROW.md

## §20.40 FIRERPA 三级 fallback + 观察决策循环
- 读三级 fallback：UI Automation 树 → OCR → 图像匹配（只读）
- 观察→决策→操作→再观察 循环（safe_operation.py）
- 详细见 c/DEEPSEEK_FIRERPA_BORROW.md

## §20.41 远程桌面模式全套借鉴（RealDeskPro）
- 读屏：UI 树 + OCR + 图像匹配（三级 fallback，只读）
- 写屏：模拟真人操作——打字 100-300ms 随机间隔、鼠标贝塞尔曲线
- 安全机制：不直接调 SetWindowText/PostMessage（防封号）
- 备选 P2：UIAutomation 直接操作控件（测试/原型用）
- 隐私屏：只截微信聊天区域，不截全屏
- 详细见 c/REALDESK_BORROW.md
