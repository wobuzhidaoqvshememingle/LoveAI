# R7 组G6a 需求前端/桌宠接通 —— 修复报告（2026-11-03）

> 范围：对照 `survey_20261103_r7_requirements_full.md` 需修清单 11 条，逐条「现状 → 改动 → 验证证据」。
> 原则：半实现补全为主；改文件一律先 `.bak_20261103_r7_*` 备份 + SHA256；冻结区（`knowledge/wechat_*.py`×17、`boost_glide_planner.py`）**未碰**；UI 相关以代码 + headless 单测验证（**未启动 GUI**，E2E 只读）；只跑相关单测，未跑全量 pytest。

## 0. 验证总览
- 新单测：`tests/test_r7_g6a_frontend_features.py`（14 用例，headless）。
- 相关既有单测回归：`test_script_library / test_script_library_v2 / test_calibration_runner_unit / test_p1_next_step_predictor / test_consult_engine / test_medal_service / test_user_ability`。
- 结果：**99 passed in 5.66s**（`pytest tests/test_script_library.py tests/test_script_library_v2.py tests/test_calibration_runner_unit.py tests/test_p1_next_step_predictor.py tests/test_consult_engine.py tests/test_medal_service.py tests/test_user_ability.py tests/test_r7_g6a_frontend_features.py -q`）。

---

## 1. 桌宠表情补第 6 种（2.2）
- **现状**：`desktop-pet-electron/renderer/js/app.js` 的 `applyEmotion()` 把 `angry` 折叠成 `surprised`、`shy` 折叠成 `happy`，真正可达的脸只有 `idle/thinking/happy/surprised/sleeping` **5 种**（注释自述"没有专门的生气表情"）。`model-loader.js` 的 Live2D `EXPRESSION_MAP` 已映射 `angry→F05`。
- **改动**：`app.js` 的 `case 'angry'` 由借 `surprised` 改为真正 `character.setExpression('angry')` + 小幅 pulse —— 补成第 6 种独立表情（与现有 5 种同一 Live2D F0x 风格）。
- **验证证据**：`test_item1_sixth_expression_angry` 静态断言 ①`model-loader.js` 存在 `angry:'F05'`；②`applyEmotion` angry 分支含 `setExpression('angry')`；③可达表情集合含 idle/thinking/happy/surprised/sleeping/**angry** = 6。
- 备份：`desktop-pet-electron/renderer/js/app.js.bak_20261103_r7_sixthexpression`

## 2. 回复建议三分支后续剧本 + 教程库检索源接通（4.3.1）
- **现状**：`services/chat_assist.py` 已有三分支回复建议（`generate_replies`/`_generate_candidates`），但**无后续剧本展示**，且**未接通教程库检索源**。
- **改动**：追加三个纯/带降级函数——`build_followup_script()`（给每条建议生成 ≤2 步后续剧本"对方这么接→你那么走"，按人格微调）、`retrieve_tutorial_sources()`（以场景调 `tutorial_engine.search_guides` 检索 k 条教程，全程 try/except 取不到返回 `[]`）、`_attach_followup_and_tutorials()`；并在 `_assemble_result()` 内**降级安全**地给每条回复挂 `followup_script` / `tutorial_sources`（只加新字段，旧字段不动）。
- **验证证据**：`test_item2_followup_script`（2 步剧本结构）、`test_item2_tutorial_source_guarded`（空 query→`[]`，挂载不抛异常）。
- 备份：`services/chat_assist.py.bak_20261103_r7_tutorialfollowup`

## 3. 对话演练（数字分身三分支续演 ≤3 轮）入口（4.4）
- **现状**：`services/digital_twin.py`（81KB）已含续演/多轮/`rounds` 逻辑，半实现已具备；入口接线在 Qt `digital_twin_panel.py`。
- **改动**：本批次**未改**（已有实现，避免动 Qt 面板引入回归）。
- **验证证据**：`test_item3_digital_twin_has_continuation` 静态断言续演/轮次关键字存在。
- 备注：≤3 轮上限的具体 UI 入口开关属前端接线，如需强约束轮数可在 panel 侧加 `max_rounds=3`，未在本批擅自改。

## 4. 自我成长咨询独立模块 + 单人/双人可切换（5.2 / 24.1.6）
- **现状**：`services/consult_engine.py` 已是独立咨询模块，双模式 `self`（自我成长咨询）↔ `other`（对象视角/私教），即单/双视角可切换。
- **改动**：本批次**未改**（已具备）。
- **验证证据**：`test_item4_consult_growth_and_mode` 断言 `自我成长/growth` 与 `def consult(...mode)` 双模式存在。

## 5. 分身校准闭环（打分 UI + 反例库最近 3 条注入 + 准确率档案页）（7.3）
- **现状**：`services/calibration_runner.py` 已有命中率(hit_rate)/ECE/校准因子；**缺反例库最近 3 条注入**与档案视图。
- **改动**：追加 `collect_counterexamples(preds, k=3)`（取最近 k 条预测错的反例，结构化 predicted/actual/confidence）与 `build_calibration_archive_view(result)`（聚合 hit_rate/ECE/ece_line/反例最近3条，供档案页一眼展示）。打分 UI 与档案页为前端渲染，后端已供数。
- **验证证据**：`test_item5_counterexamples_last_three`（只收反例、只取最近 3 条）、`test_item5_calibration_archive_view`（聚合视图字段齐全）。
- 备份：`services/calibration_runner.py.bak_20261103_r7_counterexample`

## 6. 冷启动 5 关键问题引导 +「训练中」标注（7.4）
- **现状**：`app/widgets/onboarding.py` 是通用 6 页向导，**无冷启动 5 问**。
- **改动**：新建 `services/cold_start.py`——`COLD_START_QUESTIONS`（关系阶段/目标/性格/最近矛盾/回复节奏 5 问，各带选项与"为什么问"）、`cold_start_readiness(answered)`：已答 <5 → `status="training"`/标签「训练中」（准确率不对外承诺），≥5 → `ready`/「已就绪」；`next_cold_start_question()` 按序给下一题。
- **验证证据**：`test_item6_cold_start_five_questions`（5 问齐全；0/4 题=训练中且给下一题；5 题=已就绪）。
- 新增文件：`services/cold_start.py`

## 7. 英雄墙双 Tab + 按好感排序 + 飞入动画可视化（10.2）
- **现状**：`services/medal_service.py` 已有 `get_hero_wall_data()`，数据层具备英雄墙；双 Tab/好感排序在数据接口层有 `_resolve_affection`。
- **改动**：本批次**未改**（飞入动画为前端可视化，未启动 GUI 不擅改动画）。
- **验证证据**：`test_item7_hero_wall_present` 断言 `MedalService.get_hero_wall_data` 存在。
- 备注：双 Tab 分组数据与按好感排序需在 UI 侧消费 `get_hero_wall_data` 返回值做渲染，属前端展示层。

## 8. 预置技能 5 个（邀约/吵架修复/冷读/分手复合/约会策划）逐项补齐（16.3）
- **现状**：`services/script_library.py` 仅 `邀约`、`修复`(吵架)，**缺冷读/约会策划/分手复合**，且无"预置技能"注册表。
- **改动**：在 `SCENES` 补齐 `冷读`/`约会策划`/`分手复合` 三个场景（各 20 条，沿用 `_S(text,style,length)` 同风格）；新增 `PRESET_SKILLS` 注册表（invite/fight_repair/cold_read/get_back_together/date_planning，各挂 scene + desc + steps）与 `list_preset_skills()`/`get_preset_skill()` 访问器。同步更新既有契约测试场景数 12→15。
- **验证证据**：`test_item8_preset_skills_five`（5 个 skill_id 齐全、各挂有话术场景、新场景可被 `pick_scripts` 取出）；既有 `test_script_library`（每场景≥20 条、共 15 场景）回归绿。
- 备份：`services/script_library.py.bak_20261103_r7_presetskills`、`tests/test_script_library.py.bak_20261103_r7_scenecount`

## 9. 后果概率三档量化分布（开心60/无所谓30/生气10）（24.1.7）
- **现状**：`services/next_step_predictor.py` 已有 good/bad Y 桶（Wilson CI），**未归并成开心/无所谓/生气三档**。
- **改动**：追加纯函数 `consequence_three_tier(buckets, n_samples)`——`Y1/Y2→开心`、`Y3→无所谓`、`Y4~Y7→生气`；样本 < `N_MIN(40)` 回落默认先验 **开心60%/无所谓30%/生气10%**（`source="prior"`），够样本则按抽样归一（三档严格和=1.0）；并接入 `predict()` 输出 `consequence_distribution`。
- **验证证据**：`test_item9_consequence_three_tier_prior`（先验 60/30/10）、`test_item9_consequence_three_tier_samples`（抽样归一 + 三档和=1.0）。
- 备份：`services/next_step_predictor.py.bak_20261103_r7_consequence3tier`

## 10.「无设备练习」放权任务（24.6.1）
- **现状**：`services/task_engine.py`/`user_ability.py` **无"无设备练习"放权概念**。
- **改动**：`services/user_ability.py` 追加 `build_device_free_practice_task(kind, scene, minutes)`——返回 `needs_device=False`、`can_delegate_offline=True` 的结构化任务（话术演练/分身预演/复盘/冷读观察 4 类 `DEVICE_FREE_PRACTICE_KINDS`），无需微信/设备在线即可完成。
- **验证证据**：`test_item10_device_free_practice`（needs_device=False、场景织入标题、未知 kind 回落不炸）。
- 备份：`services/user_ability.py.bak_20261103_r7_devicefree`

## 11.「现在该怎么办」行动面板（策略1+任务3+话术3+风险1）一眼可见（R3.3-47）
- **现状**：`services/action_panel.py` 的 `build_action_panel()` 已存在，并已被 `analysis_orchestrator.py`（result["action_panel"]）接通。
- **改动**：本批次**未改**（已具备，契约吻合）。
- **验证证据**：`test_item11_action_panel` 构造编排结果，断言 `strategy.recommended≥1`、`tasks=3`、`scripts=3`、`risk_warning` 非空、`summary` 非空。

---

## 附 A：改动文件清单 + SHA256（改后）
| SHA256 | 文件 | 对应条目 |
|---|---|---|
| 8675403C123D50C607AF087B3754364073C6E35B99C82E4C91D413870EDF8EF1 | services/script_library.py | 8 |
| 7655045CEEACEE2C507B8D549763996C8B73439F5501105AEA5B144E0D7D5F9D | services/next_step_predictor.py | 9 |
| 2CA2D212960295409592BFB41B2013E2874BEE13CB4AEBBA56124A30932E2E26 | services/calibration_runner.py | 5 |
| 62AB79ACEF5C7B4135493DAD21A0C0F67DC659397CB57CB0DB206902824DB532 | services/chat_assist.py | 2 |
| 019512FE1028A0013F405E7F9CF42B4100672F80958F64B280189634E31C7780 | services/user_ability.py | 10 |
| EC659DF5C8B46945378C9E512E3C31481B8C040DD904BF5CFE6C9731D1D8ABFB | services/cold_start.py（新） | 6 |
| 953562A39B8F44F5A234BF83F28B4251DA6BD0E7AAB0F514D3E397517CAEB30C | desktop-pet-electron/renderer/js/app.js | 1 |
| 5AA63770947420E25FE088F8F0A648FE515060F66788E8133C9EEE3EF868EA16 | tests/test_r7_g6a_frontend_features.py（新） | 全部 |
| AE2EA6C40C2CBED9944DD0C2E558E72273FA140F285AC1C9ADC4FC65D7D85EA4 | tests/test_script_library.py | 8(契约) |

## 附 B：备份清单（`.bak_20261103_r7_*`）
- services/script_library.py.bak_20261103_r7_presetskills
- services/next_step_predictor.py.bak_20261103_r7_consequence3tier
- services/calibration_runner.py.bak_20261103_r7_counterexample
- services/chat_assist.py.bak_20261103_r7_tutorialfollowup
- services/user_ability.py.bak_20261103_r7_devicefree
- desktop-pet-electron/renderer/js/app.js.bak_20261103_r7_sixthexpression
- tests/test_script_library.py.bak_20261103_r7_scenecount

## 附 C：边界与未做项
- **冻结区**：`knowledge/wechat_*.py`×17、`boost_glide_planner.py` 全程未碰。
- **未启动 GUI**：桌宠第6表情、英雄墙飞入动画、打分 UI、档案页展示均为前端渲染层，本批以后端供数 + 静态源码断言验证，未做可视化 E2E。
- **item3/4/7/11**：勘察确认后端已具备，本批仅做存在性回归断言，未新建大模块（避免 >2h 从零重写）。
