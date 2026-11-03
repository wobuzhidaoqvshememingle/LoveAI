# loveai_gpt 子项目接线孤岛盘点（Part B · 只读）

- 工程根：`F:\LoveAI_Portable\LoveAI-v2`
- 盘点范围：`services\loveai_gpt\` 全部 `.py`（已排除 `vendor_lightrag\`、`__pycache__\`、`backups\`、`skills_archive\`）
- 盘点日期：2026-11-03
- 原则：只读，未改任何工程文件；所有结论附 grep 证据（文件:行号）

---

## 0. 总量与分层

| 层 | 文件数 | 说明 |
|---|---|---|
| **loveai_gpt 在范围 .py 总数** | **1491** | 任务给定口径，实测一致 |
| ├─ `python\vendor\` 第三方 pip 镜像 | 1396 | numpy / PIL / onnxruntime / tokenizers / huggingface_hub / sqlite_vec / click / anyio / tqdm … 非本项目自有代码 |
| ├─ `python\` 顶层自有松散脚本 | 82 | 本次盘点主体 |
| ├─ 根目录 `loveai_gpt\*.py` | 7 | `__init__.py` / dataset.py / generate.py / model.py / tokenizer.py / train.py / smoke_test.py（nanoGPT 原始骨架） |
| ├─ `c\`  | 1 | `auto_compare.py`（同目录另有大量 .c/.exe 非 .py，不在本次统计） |
| └─ `data\` | 5 | `_gen_dialog.py` / `_gen_templates.py` / `_inspect_tok.py` / `_smoke_tok.py` / `validate_with_tokenizer.py` |

> 1491 = 1396(vendor) + 82(python 松散) + 7(根) + 1(c) + 5(data)。
> **vendor 1396 个文件是第三方库镜像，不是 loveai_gpt 自有代码，下文"死文件/孤岛"统计只针对 95 个自有文件。**

---

## 1. 主工程运行时真接线的文件（✅ 已活）

全工程 grep（app/ gateway/ scripts/ tools/ plugins/ services/ tests/ browser_ai/ media_pipeline/，排除 loveai_gpt 自身与 venv/node_modules/dist）命中的所有 `loveai_gpt` 引用，逐条核实后，**真正被主程序运行时 import 的只有 2 个文件**：

| 文件 | 字节数 | 功能一句话 | 接线状态 | 证据（引用方文件:行号） |
|---|---|---|---|---|
| `services\loveai_gpt\python\safe_wechat_listener.py` | 4995 | 截屏+红点+OCR 轮询微信窗口，事件写 events.log.jsonl（零封号 B 类远程镜像链路） | ✅ 运行时已活（config 开关 `safe_wechat_listener.enabled`，默认关） | `app\application.py:196` 启动时调 `_init_safe_wechat_listener()`；`:323-327` 把 `python\` 加进 sys.path 后 `import safe_wechat_listener as _swl`，`:330` 起 daemon 线程 `_swl.listen()` |
| `services\loveai_gpt\python\vision_collector.py` | 19004 | WeChatVisionCollector：按 HWND 抓前台窗口 BGR 帧（MCP 截图/OCR 工具的真实后端） | ✅ 运行时已活（MCP 工具触发，异常静默降级） | `services\codex_adaptation.py:400-403` `_tool_screenshot` 内 `sys.path.insert` 后 `from vision_collector import WeChatVisionCollector`；`:437-440` `_tool_ocr` 同样 import，`:409/:445` 调 `.capture_bgr()` |

**关键定性**：
- safe_wechat_listener 是"默认关"的 daemon——用户在 config.json 打开才真跑，但**代码接线是活的**（启动链上挂着）。
- vision_collector 是 MCP `screenshot`/`ocr` 两个工具的真实实现后端，用户/Agent 调工具即活。
- 其余 grep 命中点均为"路径字符串 / 数据文件 / 验收脚本"，**不构成 import 接线**：
  - `app\widgets\wechat_preview_panel.py:214` —— 只读 `python\events.log.jsonl` 这个**数据文件**（safe_wechat_listener 的产物），不 import 任何 .py。
  - `services\training_engine.py:547` —— 读 `models/loveai_gpt/tokenizer_char.json`（数据文件）。
  - `tools\franken_ocr\make_test_img.py:6` —— `sys.path.insert` 指向 `python\vendor`，但脚本本身只用 PIL，该 insert 是**残留死路径**，未 import 任何 loveai_gpt 自有模块。

---

## 2. 被外部脚本/子进程/测试引用的文件（⚠️ 离线脚本，不在启动链）

| 文件 | 字节数 | 功能一句话 | 接线状态 | 证据 |
|---|---|---|---|---|
| `python\export_weights_v4.py` | 2854 | 把训练后的 .pt 权重导出成 C 侧 `weights_c_v4.bin` | ⚠️ 离线（被 training_engine 子进程拉起，训练本身默认关） | `services\training_engine.py:661-662` `subprocess.run([sys.executable, exp_script])`，exp_script 即此文件 |
| `python\skill_grown.py` | 3403 | 从对话抽取技能、追加 jsonl、按 query recall | ⚠️ 离线 smoke | `scripts\smoke_five_modules.py:13` `from skill_grown import SkillGrown` |
| `python\honcho_user_profile.py` | 5230 | 用户画像/事件记忆，产出 recall_prompt | ⚠️ 离线 smoke | `scripts\smoke_five_modules.py:14` `from honcho_user_profile import HonchoProfile` |
| `python\batch_generate_select.py` | 3959 | 生成 n 条候选回复并打分选优 | ⚠️ 离线 smoke | `scripts\smoke_five_modules.py:15` `from batch_generate_select import BatchGenerator` |
| `python\llm_router.py` | 11858 | 读 providers.toml，按策略选 LLM provider | ⚠️ 离线 smoke | `scripts\smoke_five_modules.py:16` `from llm_router import LLMRouter` |
| `python\clip_dispatcher.py` | 2470 | 按情绪选 clip 片段，可接 honcho 画像 | ⚠️ 离线 smoke | `scripts\smoke_five_modules.py:17` `from clip_dispatcher import ClipDispatcher, ClipPick` |
| `c\auto_compare.py` | 5010 | 对比 C 侧 exe 输出与期望，产出 md 报告 | ⚠️ 离线验收（一次性） | `scripts\verify_night_shift.py:70-71` 仅 `f5.exists()` 判存，不 import |

**测试侧（pytest，非运行时）**：
- `tests\test_ai_detect_c.py:17-24` 校验 `c\chat_analysis\ai_detect.c` 存在 + 函数签名（C 文件，不在本次 .py 范围）。
- `tests\test_multi_factor_c.py:16-23` 校验 `c\rules\multi_factor.c` 存在（同上，C 文件）。
- 两个测试都不 import 任何 loveai_gpt 的 .py。

---

## 3. 子项目内部接线（python\ 82 个松散文件互引）

用脚本抽取全部 import/from 边（排除 vendor/__pycache__/自引用），得到内部调用图：

### 3.1 内部有被调用方的模块（13 个，链条如下）

| 模块 | 字节数 | 被谁 import（内部证据） | 定性 |
|---|---|---|---|
| `four_layer_bridge.py` | 6983 | `honcho_user_profile.py`、`relation_graph.py`、`skill_grown.py`、`full_chain_smoke.py` | 内部桥接中枢 |
| `vector_memory.py` | 9008 | `four_layer_bridge.py` | 被桥调用 |
| `ocr_franken.py` | 9860 | `vision_collector.py`、`_verify_franken_fallback.py` | OCR 后端（vision_collector 内部用） |
| `ui_tree.py` | 1507 | `screen_read.py` | 被屏幕读取用 |
| `wechat_ocr_reader.py` | 6310 | `safe_operation.py` | 被安全操作层用 |
| `cloud_gateway.py` | 2432 | `dual_ai_evolution.py`、`free_token_router.py` | 云网关抽象 |
| `sampler_rpe.py` | 3312 | `train_v4_rpe.py` | RPE 训练专用采样器 |
| `reed_solomon.py` | 5450 | `_selftest_rs_20261028.py` | 纠错编码自测对象 |
| `draft_killer.py` | 6758 | `test_draft_killer.py` | 草稿扼杀器 |
| `four_color_signal_density.py` | 6286 | `test_four_color_signal_density.py` | 四色信号密度 |
| `ioi_iod_detector.py` | 7756 | `test_ioi_iod_detector.py` | IOI/IOD 检测 |
| `no_contact_timer.py` | 6617 | `test_no_contact_timer.py` | 断联计时 |
| `reply_quality_scorer.py` | 7314 | `test_reply_quality_scorer.py` | 回复质量打分 |

> 注：`vision_collector.py` 同时被外部（§1）和内部（`screen_read.py`、`_verify_franken_fallback.py`）import；`skill_grown/honcho_user_profile/batch_generate_select/llm_router/clip_dispatcher` 同时被外部 smoke（§2）和内部 `real_data_smoke.py` import。

### 3.2 内部 smoke/自测入口（手动跑，非启动链）

`real_data_smoke.py`(4844B)、`full_chain_smoke.py`(4748B)、`run_all_tests.py`、`_verify_franken_fallback.py`(2562B)、`_selftest_rs_20261028.py`(2088B) 等——全是 `python xxx.py` 手动执行的验证脚本。

---

## 4. 零接线 / 手动入口文件分组统计

loveai_gpt **自有代码 95 个 .py** 中，除 §1/§2/§3 已点名的 22 个有明确引用方外，剩余 ~73 个按子目录/命名模式分组（代表文件 3-5 个，不逐个列名）：

| 分组 | 数量(约) | 代表文件 | 定性 |
|---|---|---|---|
| `python\` 训练入口脚本 | 9 | `train_v4.py`(6600B)、`train_v3.py`、`train_v2.py`、`train_v4_cont.py`、`train_v4_cont2.py`、`train_v4_rpe.py`、`train_d512_l8_cont.py`、`train_continue.py`、`infer_v3.py` | ⚠️ 手动训练/推理入口（无 importer，但本来就是 `python xxx.py` 直跑） |
| `python\` 导出/蒸馏脚本 | 5 | `teacher_generate.py`(3965B)、`export_weights.py`(776B)、`export_weights_v4_cfg.py`(3598B)、`export_tokenizer_char.py`(567B)、`merge_distill.py` | ⚠️ 手动后处理 |
| `python\` 测试/selftest 脚本 | 12 | `test_draft_killer.py`、`test_ioi_iod_detector.py`、`run_all_tests.py`、`_selftest_consensus_rs_20261028.py`、`_selftest_deception_detector_20261028.py`、`_selftest_direction_compass_20261028.py` | ⚠️ 手动 pytest/自测 |
| `python\` RDP/截屏工具 | 10 | `rdp_server.py`、`rdp_client.py`、`local_rdp_server.py`、`local_rdp_client.py`、`local_rdp_pipe_server.py`、`local_rdp_pipe_client.py`、`local_rdp_pipe_selftest.py`、`screen_mirror.py`、`screen_distill.py`、`verify_named_pipe.py` | ⚠️ 手动工具脚本 |
| `python\` 数据清洗/语料分析 | 8 | `analyze_corpus.py`、`analyze_ocr_template.py`、`analyze_ocr_template2.py`、`inspect_data.py`、`merge_dedup.py`、`clean_legacy_chat.py`、`wechat_db_export.py`、`input_pipeline.py` | ⚠️ 离线数据处理 |
| `python\` 孤立策略/实验模块 | ~15 | `daily_review.py`、`deep_analysis.py`、`dual_ai_evolution.py`、`experience_log.py`、`free_token_router.py`、`image_b_channel.py`、`online_learning.py`、`race_gateway.py`、`reverse_check.py`、`safe_operation.py`、`self_improve.py`、`skill_3d_generate.py`、`skill_auto_distill.py`、`trace_log.py`、`no_contact_timer`(已算§3) | ❌ 疑似死文件（无任何 importer、无 workflow 引用、无外部脚本调用，属实验/遗留模块） |
| 根目录 nanoGPT 骨架 | 7 | `model.py`(8597B)、`train.py`(9936B)、`generate.py`(6354B)、`dataset.py`、`tokenizer.py`(13844B，唯一被 `data\_smoke_tok.py` import)、`smoke_test.py`、`__init__.py`(511B) | ⚠️ 早期 nanoGPT 原始骨架，已被 `python\train_v4*.py` 取代，仅留作历史参照 |
| `data\` tokenizer/数据生成脚本 | 5 | `_gen_dialog.py`、`_gen_templates.py`、`_inspect_tok.py`、`_smoke_tok.py`、`validate_with_tokenizer.py` | ⚠️ 手动数据生成/校验 |
| `python\vendor\` 第三方镜像 | 1396 | numpy / PIL / onnxruntime / tokenizers / huggingface_hub / sqlite_vec … | 📦 vendored 依赖（不是 loveai_gpt 自有代码，靠 sys.path 裸用） |

---

## 5. R3 修过路径的文件现状

grep `Path(__file__).resolve().parents[3]` 命中 **36 个文件**（任务口径 ~40；另有 3 个用 `parents[2]` 变体，合计 39 ≈ 40）。名单：

```
python\teacher_generate.py    python\four_layer_bridge.py    python\train_v2.py
python\infer_v3.py            python\_verify_franken_fallback.py  python\deep_analysis.py
python\ocr_franken.py         python\train_v4_rpe.py         python\export_weights.py
python\train_d512_l8_cont.py  c\auto_compare.py              python\llm_router.py
python\export_weights_v4_cfg.py  python\skill_grown.py       python\daily_review.py
python\train_v4_cont2.py      python\train_v4_cont.py        python\vision_collector.py
python\honcho_user_profile.py python\export_tokenizer_char.py python\full_chain_smoke.py
python\verify_named_pipe.py   python\clip_dispatcher.py      python\experience_log.py
python\wechat_db_export.py    python\train_v3.py             python\train_v4.py
python\export_weights_v4.py   python\analyze_ocr_template.py python\analyze_corpus.py
python\relation_graph.py      python\real_data_smoke.py      python\batch_generate_select.py
python\vector_memory.py      python\analyze_ocr_template2.py python\clean_legacy_chat.py
```

**接线现状定性**：
- 其中真接线的：`vision_collector.py`（§1 ✅）、`export_weights_v4.py`（§2 ⚠️ subprocess）、`skill_grown/honcho_user_profile/batch_generate_select/llm_router/clip_dispatcher`（§2 ⚠️ smoke）、`four_layer_bridge/vector_memory/ocr_franken`（§3 内部链）、`c\auto_compare.py`（§2 验收）。
- 其余 ~25 个 R3 文件属 §4 的离线训练/分析/实验脚本组——路径修好了，但依旧没人调用，仍在孤岛状态。

---

## 6. daily_retrain_workflow.json 引用文件存在性核对

文件位置：`services\loveai_gpt\pipelines\daily_retrain_workflow.json`（`"active": false`，本身已停用）。

| workflow 节点 | JSON 里写死的命令路径（行号） | 实测存在性 | 结论 |
|---|---|---|---|
| step1_crawl (L26) | `F:\LoveAI_Portable\LoveAI-v2\python\crawl_love_content.py` | ❌ **不存在**（工程根无 `python\` 目录，Test-Path=False；全工程递归搜索无此文件） | 死引用 |
| step2_clean (L40) | `F:\LoveAI_Portable\LoveAI-v2\python\clean_and_append.py` | ❌ **不存在**（同上） | 死引用 |
| step3_train (L54) | `F:\LoveAI_Portable\LoveAI-v2\c\train.exe` | ❌ **不存在**（工程根无 `c\` 目录；全工程递归无 `train.exe`） | 死引用 |
| step4_smoke_log (L68) | 写 `logs\daily_retrain.log` | 日志目录存在 | 唯一能跑通的节点 |

**结论**：该 n8n 流程 4 个节点里 3 个命令目标全部不存在（路径还写错了层级——实际文件应在 `services\loveai_gpt\` 下，而 JSON 指向了工程根），且 `"active": false`。**整条 daily_retrain 链是死的，从未真正跑通过。** 真实训练回流走的是 `services\training_engine.py`（config 开关，默认关）。

---

## 7. 汇总数字

| 指标 | 数量 |
|---|---|
| loveai_gpt 在范围 .py 总数 | **1491** |
| └ `python\vendor\` 第三方镜像（非自有） | 1396 |
| └ 自有代码（python 松散 82 + 根 7 + c 1 + data 5） | **95** |
| **✅ 运行时已活**（主程序启动链/MCP 真调） | **2**（safe_wechat_listener、vision_collector） |
| **⚠️ 离线脚本**（外部脚本/subprocess/test/内部链/手动训练入口） | **~78**（含 20 个有引用方 + ~58 个手动入口/数据脚本） |
| **❌ 疑似死文件**（无任何引用、实验/遗留模块） | **~15**（见 §4"孤立策略/实验模块"组） |

**一句话结论**：loveai_gpt 是个以离线训练/实验脚本为主的独立子项目；主工程运行时只真正接了 2 个文件（safe_wechat_listener、vision_collector）；daily_retrain_workflow.json 是三条命令全失效的死流程；R3 修过路径的 ~40 个文件里，只有 ~10 个真正被接线，其余仍在孤岛。
