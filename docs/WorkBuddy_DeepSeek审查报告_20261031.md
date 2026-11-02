# WorkBuddy + DeepSeek-V4.1-Flash 审查报告（2026-10-31）

> 来源：WorkBuddy AI V5.9.4，模型 Deepseek-V4.1-Flash，工作空间 F:\LoveAI_Portable\LoveAI-v2，耗时 31m14s
> 方法：源码静态核查 + 实际运行验证（不是读注释得出的结论）。所有数字都标了口径。

---

## P0 致命问题（不修不能用）

### 1. 交付物落后于源码整整一天——你测的不是用户装的
- `dist/LoveAI_final/LoveAI/LoveAI.exe` 时间戳 2026-10-30 03:41，而 `app/service_facade.py` 是 10-31 00:16、`app/widgets/main_window.py` 是 10-31 01:47、`services/chat_assist.py` 是 10-31 00:17
- 该产物是 PyInstaller 6.x onedir，PYZ 内嵌在 exe 里（`_internal/` 下没有 services/、没有独立 PYZ），所以 exe 里的代码就是 10-30 03:41 那一版
- `installer_output/LoveAI_Setup_v3.1.0.exe` 更旧：2026-10-15 23:40
- **影响**：14 模块接线、16 处 P1、二轮修复，全都不在成品里。"E2E 全绿"只对源码成立
- **修复**：重新打包，并把 build 时间/commit 写进关于页；否则后面所有验收都是自证

### 2. .venv 基座指向沙箱路径，便携包在任何其他机器上必崩
- `.venv/pyvenv.cfg` 里 `home = E:\DoubaoCache\sandbox_runtime\bases\c98c5042...\python`。该目录在本机存在（所以现在能跑），用户机不存在
- **影响**：双击启动 `LoveAI.bat` / `start.bat` 一律 `Fatal Python error: init_fs_encoding`
- **修复**：用目标机 Python 重建 venv，或只交付 exe 并删掉 bat 入口

### 3. 全新用户无法"新建对象"，主流程第一步就死
- `ServiceFacade.create_person()`（service_facade.py:711）全项目零 UI 调用；`_person_combo` 只由 `list_persons()` 填充（main_window.py:1738）；档案页 `_profile_fields` 只有 setText（main_window.py:1515），没有任何保存按钮、没有写回调用
- **影响**：空库首启，下拉框为空 → 提示"请先选择（或新建）对象" → 无路可走。唯一出路是"设置 → 微信导出 → 一键导入全部"，那会把全部微信会话灌进来
- **修复**：加"新建对象"+档案保存；或在首次启动种一个空白对象

### 4. 三条候选回复实测是复读/提示词泄漏，不是话术
- 用真实网关跑 `generate_replies("刚下班，好累啊，今天被领导骂了")`，输出：
  - 稳妥型：`[对方] 失误，我刚下班，好累啊，今天被领导骂了。`（复读输入）
  - 试探型：`【游戏状态】当前关系阶段：陌生人 好感度：0/100 ...`（把系统提示词吐出来）
  - 推进型：通篇是"你"在描述自己的一天，不是回复
- 根因三条叠加：① `_pick_complexity()` 返回 12，L2 是 `models_local/qwen2.5-0.5b-instruct-q4_k_m.gguf`（config 里写的就是 0.5B）；② 0.5B"成功返回"即终止降级链，永远到不了 free/l3；③ critic_loop 只查长度和 TODO 占位符，上面三条全部 passed
- **影响**：产品的核心价值（生成可发的话术）不成立

### 5. Prompt 角色错位定质重崩聊的主因（可一行修）
- `chat_assist.py:702` 写"你是一个恋爱助手，正在帮用户生成回复"，同时 `user_prompt=safe_message` 又把对方原话重复一遍，`llm_gateway.py:283` 再追加一段【游戏状态】
- 对照实验：同样的 0.5B，把 system 换成"你是用户本人，正在微信上回复喜欢的人。只输出一条可直接发送的微信消息" → "您好辛苦啊，我们都很理解。"；1.5B → "那你辛苦了，领导有时候确实会不理解我们。"
- **结论**：模型不是瓶颈，prompt 是
- **修复**：改角色框架 + 输出后处理（剥离解释行、[对方] 前缀、markdown）

### 6. "三选一"实际恒取第一条
- `main_window.py:2286` `reply_text = cands[0]`；三个候选框 `setReadOnly(True)`（:656），没有任何选中态变量。引导文案写"选中一条点「填入微信」"，实现里不存在这个动作
- **影响**：用户选第 2 条 → 进微信的是第 1 条
- **修复**：加 `_selected_cand_idx`，或每框配独立"用这条"

### 7. "填入微信"= 剪贴板 + 全局 Ctrl+V，不校验窗口
- `wechat_service.py:1117` `_simulate_ctrl_v()` 直接对当前前台窗口发 Ctrl+V，没有 `SetForegroundWindow`、没有标题/输入框校验；且模拟失败仍 `return True`（:1085）
- 另：Messages 类根本没有 `send_text/input_text/set_text`（用 .venv 实际枚举过），所以 UIA 分支是死代码，永远走剪贴板
- **影响**：亲密话术可能粘进浏览器、Word、别的聊天窗口或群
- **修复**：先激活并校验微信窗口 + 焦点，失败要明确报错，不要假成功

### 8. 好感度/关系阶段是死数据，且与 UI 双轨
- `GameSystem` 是全局单例（game_system.py:226），affinity 初始 0、不落盘、无 person 维度；生产代码里 `add_affinity` / `record_interaction` / `trigger_random_event` 零调用（只有测试调）
- 而 UI 好感度来自 `AffectionEngine`（DB、18 维、按人存）
- **影响**：每次生成都告诉模型"陌生人 0/100"，回复永远按陌生人语气；重启后游戏进度清零。"地球online恋爱小游戏"的核心状态不成立
- **修复**：game_state 改从 AffectionEngine 读；GameSystem 只做展示壳

---

## P1 重要问题（影响体验）

### 1. 记忆写入张冠李戴
- `_parse_chat_to_messages`（service_facade.py）只认 `我:` / `对方:`，但上下文实际格式是 `[我]` / `[对方]`。实测三条全部 direction=received，且 [我] 前缀原样保留。`extract_from_chat` 又硬编码

### 2. 记忆导入实为空
- 还是 source=manual 的测试数据。导入历史只有头时分析甲条消息才抽
- → "记忆系统"没有素材可召回；写入链路存在、读取链路存在，但实际产出≈0。重启不丢（SQLite 落盘），但也没有东西可丢

### 3. 记忆召回的相关性阈值形同虚设
- 中文按"单字 + 相邻二元组"切词，`MIN_SCORE = 1`（memory_recall.py:47）。任何含"你/我/的"的记忆都会命中
- → 一旦有记忆就近乎全量注入，挤占上下文、稀释指令

### 4. 自动分析白跑 3 次 LLM，结果被丢弃
- `_run_analysis` 每条消息都调 `_chat_assist_to_overlay`（:1842，3 次生成），但主窗口 `_extract_reply_candidates` 优先取 reply_candidates，且 `_populate_reply_candidates` 主动清空"预期"小字（main_window.py:2454）
- → 带预期的三条只在悬浮窗出现，主窗口显示的是另一条链路的候选

### 5. 每条消息被分析两次
- `signals.new_message` 同时连到 `facade._on_wechat_message_auto_analyze`（:169，带 20 条上下文）和 `ChatOverlay._on_new_message`（chat_overlay.py:300，只带单条）。悬浮窗开着时 = 2× LLM + 2× 记忆抽取

### 6. "预期=后续事件概率+后果严重程度"没有实现
- 卡片上的"对方 70% 会正常回复/风险极低"是 `STRATEGY_LIBRARY` 里的静态字符串（chat_assist.py:64-138），跟对话内容无关，每次一样
- 真正的引擎 `NextStepPredictor` 是能用的：实测返回 `overall_success_rate 0.625`
- `_chat_assist_to_overlay` 里 `candidate_script={"message": chat_text}` 传的是对方原话，等于"预测对方对自己刚说的话的反应"

### 7. 策略推荐器 v3 只接了"选 id"
- `rec.recommend()` 返回的 reason（"从结局倒推：trust；诊断目的：求安慰"）、level、gates_passed、gate_reason 全部被丢弃，只取 strategy_id（chat_assist.py:589）。且 current_task 恒空（TaskEngine 拿不到依赖，chat_assist.py:467 直接跳过）、direction_prob 在无罗盘数据时是 0.33/0.33/0.33 平局 → 不加权
- → "三重闸门"确实在跑，但用户看不到，且第三轮"放宽闸门"永远满 3 条，闸门最终是装饰

### 8. 学习闭环没闭合
- `strategy_history.record_choice()` 全项目 0 调用；`chat_outcome_log` 表在当前库不存在（DDL 有，库是 10-30 建的，下次启动才会建）；`data/strategy_history.json` 里 4 条全是测试残留（"想你了"/"嗯嗯"），其中 push=good、safe=bad 会持续给推荐器加偏置

### 9. 冻结状态文件写不进去
- `strategy_history.py:16` 和 `affect_definer.py:288` 写 `__file__` 根（打包后是只读 _internal）；`route_backfill.py:24`、`task_state_machine.py:28` 写相对 CWD 的 `.state/`。全项目只有 free_model_router 走了 runtime_paths 兜底
- → 用户偏好、情绪反应链（"接下来 N 轮语气偏冷"）、路由回填，装机后全部静默失效

### 10. 微信 4.x 下导入/监听大概率不可用
- `import_chat_history`（wechat_service.py:859）只判断 pywechat_available，不判断 _mode。微信 4.x 时 `connect()` 已降级为 degraded（日志实测："微信监听已启动，模式=degraded"），但导入仍走 pyweixin UIA 搜索 → 失败；而"直读本库"兜底（零封号风险那条）永远不触发。degraded 下 `_get_new_messages()` 直接 return []（:398）
- → "实时监听微信消息"代码写了，实际不工作

### 11. 新消息没带 person_id
- `wechat_service.py:355` emit 的 msg 只有 person（昵称），facade 回落 active_person（:241）
- → 微信切到别人聊天时，消息、记忆、好感度会记到当前选中的人头上

### 12. 打包缺桌宠
- `dist/LoveAI_final/LoveAI/` 下没有 `desktop-pet-electron/` 也没有 `LoveAIPet.exe`；`pet_launcher` 找不到就回落 `npm start`（用户机没有 Node）
- → 桌宠永远起不来，只在日志里留一行

### 13. 生成延迟不可控
- 冷启动首次生成实测 96 秒（nvidia 目录 + 3 个本地桥 + ollama tags 四个探测各超时，再走 openrouter 重试，第 6 次才命中 pollinations）；热态 3 条约 22 秒

### 14. 分析链路的"预测下一步"恒空
- `service_facade.py:1863` `NextStepPredictor()` 无参调用，而 `__init__` 必填 opponent_persona → 必抛 TypeError → 被 logger.debug 吞掉

---

## P2 优化建议

- **qa_gates midstream 闸口恒失败**：`_mid_arts` 在 `wiring_debug` 填充（:926）之前取值，永远为空 → 永久"存疑"噪音
- **状态栏"预估命中率"读错键**：读 `predicted["success_rate"]`，实际键是 `feasibility.overall_success_rate`；"吵架预警"读 `fight_detected`，该值硬编码 False 从未赋值 → 两个卖点永不显示
- **critic_loop `_revise` 默认参数捕获**：for 循环结束后的 system_prompt 被闭包捕获，三条候选重做时共用最后一种战术的 prompt
- **`ServiceFacade.import_from_local_db` 定义两次**（:4141 与 :4696），后者覆盖前者，旧签名成死代码
- **`_ResultDict.__iter__` 被改成迭代 replies**：任何 `for k in result` 都会拿到候选 dict 而不是键——危险的隐式契约
- **全库 962 MB / 103 万条消息里混入几百个群与公众号**（wx_gh_*、*@chatroom、*@openim），非当前对象

---

## 总体评价

**工程能力是真的，产品闭环是假的。** 2478 个用例全绿、178 个模块能 import、单点算法（Wilson 区间、POMDP、18 维好感度）确实有实现——但"调用密度高、消费闭环少"：大量模块被调起来、结果被 logger.debug 吞掉或丢弃在 `_wiring_debug` 里，UI 上真正跑通的只有一条窄链路，且这条链路的关键节点（建对象、三选一、填入窗口）都有硬缺陷。

离"拿过来就能用"的距离：**3 类硬阻断 + 2 类体验阻断**。不是差打磨，是差"用户第一次打开能不能走完"。按当前 dist/ 里的 exe 交付，用户遇到的第一件事是下拉框空白。

---

## 最需要先修的 3 件事

1. **让交付物等于这个工程**：重打包（把 10-31 的代码打进 exe）+ 重建 venv（现在指向 E:\DoubaoCache 沙箱）+ 补桌宠或明确砍掉。否则本报告修的所有东西用户都看不到。
2. **修生成质量**：prompt 改"你是用户本人，只输出一条微信消息"、L2 从 0.5B 换 1.5B、加输出质量闸（拒答/复读/提示词泄漏即降级）。这是产品价值本身，且改动量最小、收益最大（已用真实模型对照验证）。
3. **补主流程三个断点**：新建对象 + 档案保存、三选一真选中、填入微信前校验窗口与焦点。这三处修完，"导入→生成→填入"才算真的通。

修完这三件，再回头看记忆（写入方向 + 批量蒸馏）和"预期"（把 NextStepPredictor 接到每条候选上）——那两项决定的是"用一周后还愿不愿意用"，而不是"能不能用"。
