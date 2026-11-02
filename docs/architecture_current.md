# LoveAI 架构文档（当前版 · 通宵活8）

> 写于 2026-10-27 通宵批次。内容：项目文件树（核心目录）+ 模块依赖关系 + 数据流（训练→蒸馏→weights→C侧推理）。
> 常驻服务版（进程/自启/告警）见 `docs\loveai_architecture.md`，两者互补：本文件讲"代码和数据怎么组织"，那份讲"怎么跑起来"。

---

## 1. 项目文件树（核心目录）

```
F:\LoveAI_Portable\LoveAI-v2\
├── train_d512_l8.py              # D512/L8 训练主线（当前，27.68M 参数，CPU 1.5s/step）
├── _distill_gen_b.py             # Qwen 蒸馏生成（append+flush，单条 31-36s）
├── _train_d512.log / _distill_gen_b.log   # 训练/蒸馏日志
├── d512_l8_step1000.pt / step2000.pt / step3000.pt   # 训练 checkpoint（step3000 为最新）
├── config\
│   ├── config.json               # 全局开关（enable_safe_wechat_listener 等）
│   └── providers.toml            # LLM provider 网关（openrouter/deepseek/ollama_local/qwen_local_gguf）
├── models\
│   └── loveai_gpt\
│       ├── weights_c_v4.bin      # fallback 权重（D384/L6，SHA1=4EA9E82C，红线只读）
│       └── vocab_char.txt        # 字符级词表（4420 tokens）
├── data\
│   ├── training\
│   │   ├── all_training.jsonl          # 原始训练数据（38,122 行，未改动）
│   │   └── all_training_cleaned.jsonl  # 活3 清洗产物（38,104 行）
│   ├── emotion_labels_20261026.json    # 情感标签（难度桶）
│   ├── c_side_compare_通宵_20261027.md # 活1 C侧对比报告
│   └── auto_compare_result_*.md        # 活5 多权重对比报告
├── services\
│   └── loveai_gpt\
│       ├── python\                     # 五模块 + 训练/蒸馏脚本（60 个 .py）
│       │   ├── skill_grown.py          #   技能自生长（Hermes 借鉴）
│       │   ├── honcho_user_profile.py  #   用户画像闭环（Hermes 借鉴）
│       │   ├── batch_generate_select.py#   N=3 候选生成+打分选优（MPT 借鉴）
│       │   ├── llm_router.py           #   provider 网关+健康检查（MPT 借鉴）
│       │   ├── clip_dispatcher.py      #   预制片段库+选片（MPT 借鉴）
│       │   ├── train_v4*.py / train_v4_rpe.py   # 旧训练主线（D384/L6）
│       │   ├── teacher_generate.py     #   teacher 生成（Qwen）
│       │   ├── merge_distill.py / merge_dedup.py # 数据合并去重
│       │   └── wechat_ocr_reader.py    #   微信视觉采集雏形（PrintWindow）
│       └── c\
│           ├── test_gpt_c.c            # C 侧推理测试（硬编码输入）
│           ├── test_gpt_c_arg.c/.exe   # 活5：argv 权重路径版
│           ├── auto_compare.py         # 活5：多权重自动对比
│           └── test_dxgi.c / test_capture.c  # 抓帧试验
├── scripts\
│   ├── clean_training_data.py          # 活3：数据清洗
│   ├── smoke_five_modules.py           # 活4：五模块真实数据 smoke
│   ├── verify_night_shift.py           # 活10：通宵验收（Python 版，24 项）
│   └── morning_verify.ps1              # 活10：明早验收（PowerShell 版，任务包指定）
├── docs\
│   ├── 交接与需求\                     # 交接文档/需求日志/工作记录（唯一记忆库）
│   │   ├── 通宵任务包_20261027.md
│   │   ├── 通宵工作记录_20261027.md
│   │   └── LoveAI需求日志_融会贯通版.md
│   ├── code_review_通宵_20261027.md    # 活2 审查报告
│   ├── wechat_vision_collect_design.md # 活6 纯视觉采集设计
│   ├── wuyou_panel_reference.md        # 活7 无忧面板借鉴
│   ├── architecture_current.md         # 本文件（活8）
│   ├── wechat_db_reader_integration.md # 活12 解密库查看器整合
│   └── loveai_architecture.md          # 常驻服务架构
├── knowledge\                          # 冻结目录（红线只读）
└── logs\                               # 运行日志（本轮 smoke/auto_compare/clean 输出）
```

## 2. 模块依赖关系

```
┌─ 数据层 ───────────────────────────────────────────────┐
│ all_training.jsonl → clean_training_data.py            │
│   → all_training_cleaned.jsonl                         │
│   → merge_distill/merge_dedup → 回写训练集             │
│ teacher_generate.py / _distill_gen_b.py → 蒸馏数据      │
│   → merge_distill → all_training_cleaned.jsonl          │
└──────────────────────┬─────────────────────────────────┘
                       ▼
┌─ 训练层 ───────────────────────────────────────────────┐
│ train_v4*.py（D384/L6 旧线）→ model_step*.pt           │
│ train_d512_l8.py（D512/L8 主线）→ d512_l8_step*.pt     │
│   └→ export_weights_v4.py → weights_c_v4.bin（fallback）│
└──────────────────────┬─────────────────────────────────┘
                       ▼
┌─ 推理层 ───────────────────────────────────────────────┐
│ C 侧：test_gpt_c_arg.exe + weights_c_v4.bin + vocab    │
│   ← auto_compare.py（活5，多权重对比）                  │
│ Python 侧：llm_router（provider 网关）                  │
│   ← batch_generate_select（候选选优）                   │
└──────────────────────┬─────────────────────────────────┘
                       ▼
┌─ 记忆层 ───────────────────────────────────────────────┐
│ skill_grown（skills_grown.jsonl）                      │
│ honcho_user_profile（honcho_profile.json）             │
│ clip_dispatcher（预制片段库 + honcho 联动）             │
└──────────────────────┬─────────────────────────────────┘
                       ▼
┌─ 采集/执行层（微信，活6/活12 设计）──────────────────────┐
│ 读：wechat_db_reader（解密库，主方案，活12）             │
│     vision_collector（纯视觉 OCR，备用，活6）            │
│ 写：vision_sender（WM_PASTE+Enter，活6）                │
│ 事件总线：events.log.jsonl（所有组件只在此收发）          │
└────────────────────────────────────────────────────────┘
```

## 3. 数据流（训练→蒸馏→weights→C侧推理）

```
① 原始语料 all_training.jsonl（38,122 行）
   └─ 活3 清洗 → all_training_cleaned.jsonl（38,104 行，坏样本/重复已去）
② 蒸馏补量：teacher_generate.py（Qwen 生成带 reason 的候选）
   └─ _distill_gen_b.py（502 条桶采样）→ merge_distill → 训练集
③ 训练：train_d512_l8.py（RPE 采样 + Overrecovery 调度）
   └─ 产出 d512_l8_step3000.pt（最新 checkpoint）
④ 导出：export_weights_v4.py（V=4420/D=384/L=6 格式）
   └─ 产出 weights_c_v4.bin（fallback，SHA1=4EA9E82C，红线只读）
      ⚠️ 活2 审查发现：导出缺 tensor 只 print 不 abort → 必须 76 tensor 全齐再落盘
⑤ C 侧推理：test_gpt_c_arg.exe 读 weights + vocab_char.txt
   └─ auto_compare.py 跑 5 条固定场景 → 对比报告
      ⚠️ 活1 结论：当前 fallback 输出不可用（复读/语法断裂/无 eos）
      ⚠️ 活2 结论：D512/L8 新权重与 C 侧 D384/L6 架构不兼容 → 需重写 C 推理
```

## 4. 关键现状（2026-10-27 通宵后）

| 项 | 状态 |
|---|---|
| fallback weights_c_v4.bin | 未动（SHA1=4EA9E82CD2823EA1）✅ |
| D512/L8 训练 | 进程已死，停于 step3700；有 step3000 ckpt 可续（监工告警已记） |
| 蒸馏 | 进程已死，停于 150/1000；需重跑决策 |
| 五模块 | 活4 修复 + smoke 5/5 PASS |
| 训练数据 | 活3 清洗完成（38,104 行） |
| C 侧对比 | 活1 完成 + 活5 auto_compare.py 自动化就绪 |
| 微信采集 | 活6 纯视觉设计 + 活12 解密库设计（主备关系已定） |
| 需求日志 | 活9 已合并通宵批次，含 7 条新增需求 |

## 5. 留痕
- 本活只出文档。数据流/依赖图与当前代码实况核对过（train_d512_l8.py、export_weights_v4.py、llm_router.py 等）。
- 常驻服务运行细节见 `docs\loveai_architecture.md`。
