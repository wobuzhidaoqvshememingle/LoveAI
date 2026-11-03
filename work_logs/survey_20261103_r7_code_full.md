# R7 勘察B（代码全量）— 核心链路新 bug 扫描

> 扫描时间：2026-11-03
> 工程正本：`F:\LoveAI_Portable\LoveAI-v2`
> 范围：services\、app\、gateway\、scripts\ 下核心 .py（398 个核心文件，已排除 vendor / loveai_gpt / wechat_*.py×17 / boost_glide_planner.py / __pycache__ / _archived / oneoff）
> 方法：对照 `work_logs\workbuddy_fixed.md` R1–R6 已修清单去重；静态全量扫「吞异常 / 硬编码盘号路径 / 配置键消费链 / DB 列契约 / 双阶段体系 / 调用方接线」+ 重点文件逐行核。只读勘察，未改任何工程文件/DB。
> 冻结区与登记项（二进制垃圾 1,755 / workflow JSON / OpenRouter key / R3.3-78 loyalty / config_service 默认路径）不报为新 bug。

---

## 一、问题清单（按优先级）

### N1 [P2] 双关系阶段体系漂移：game_system 5 级桶 vs affection_engine 10 级桶，注入 LLM 的阶段标签与权威库不一致

- **位置**：
  - `services/game_system.py:126-141` — `get_stage()` 阈值 `<10/<30/<50/<75` 返回 5 档字符串（stranger/acquaintance/friend/close/lover）；`STAGE_NAMES` 5 个中文。
  - `services/affection_engine.py:1171-1196` — `get_stage(total_score)` 返回 **10 级 int 0–9**（`<10/20/30/…/80/90`），并 `UPDATE persons SET relationship_stage=:stage`（:1092）。
  - 注入点：`services/llm_gateway.py:280-281` `gs.get_dialogue_context()` → `game_system.py:186-187` 输出「当前关系阶段：{get_stage_name()} / 好感度：{affinity}/100」。
- **证据**：蛋卷权威 `total_score=73.9`。R1 P1-4 桥接后 `game_system.load_from_db()`（:289）把 73.9 塞进 `self.affinity`。于是：
  - 权威侧 `affection_engine.get_stage(73.9)=7`（热恋，`<80`），`persons.relationship_stage=7`。
  - LLM prompt 侧 `game_system.get_stage()`：73.9 `<75` → `"close"` → 输出「**亲密**」。
  - 同一份 73.9 分，LLM 收到的阶段桶比权威库**低一档且词表不同**（5 中文 vs 10 中文）。
- **影响**：每次对话注入的关系阶段标签与 DB/侧卡不一致，LLM 人物关系 framing 偏差（把"热恋"当"亲密"）。分数数字本身（73.9/100）正确，故非崩溃/验收红线，判 P2。
- **建议修法**：`game_system.get_dialogue_context()` 不再用本类 5 级阈值，改读 `persons.relationship_stage`（或复用 `affection_engine.AffectionEngine.get_stage` 的 10 级中文映射）；`game_system.get_stage/get_stage_name` 标记为 legacy，避免双桶长期并存。

---

### N2 [P3] settings_dialog 微信监听开关默认值与「默认关闭」收口决策相反

- **位置**：`app/widgets/settings_dialog.py:654`
  `self.wechat_monitor.setChecked(self._config.get("wechat.monitor_enabled", True))`
- **证据**：同一键在他处默认全为 **False**：
  - `services/config_service.py:59` 默认 `"wechat": {"monitor_enabled": False, ...}`；
  - `app/application.py:720` `config.get("wechat.monitor_enabled", False)`（R3.3-70 决策保持关闭）；
  - R6 W7-6 已把根+data 两侧该键同步为 false。
- **影响**：当前 config.json 键存在时无影响；但一旦键缺失（老配置/新装走异常分支），UI 复选框默认**勾选**，用户一点保存即 `wechat.monitor_enabled=True`（:720 写回），违背"监听默认关闭"红线。属默认值漂移，非现网事故，P3。
- **建议修法**：:654 默认值 `True` → `False`，与 config_service/application 对齐。

---

### N3 [P3] scripts\ 运维脚本硬编码 `F:\LoveAI_Portable\...` 绝对路径漏网（运行时链已干净）

- **位置**（R3 修了 services 运行时，scripts 仍漏）：
  - `scripts/_free_pool_snapshot.py:9` `ROOT = r"F:\LoveAI_Portable\LoveAI-v2"`
  - `scripts/_inspect_state_db.py:4` DB 硬编码
  - `scripts/_wire_openrouter.py:7` CFG 硬编码
  - `scripts/check_c1c18_status.py:10`、`scripts/clean_training_data.py:15`、`scripts/verify_night_shift.py:12`、`scripts/write_bugfix_report.py:8` `PROJ = Path(r"F:\...")`
  - `scripts/cybergf_sd_batch_gen.py:15-18` 四个路径硬编码 F:\（含 F:\LoveAI_Portable\ComfyUI）
  - `scripts/migrate_xml_garbage_20261102.py:16`、`scripts/smoke_five_modules.py:19-20`、`scripts/oneoff/_test_engine.py:2`、`scripts/oneoff/_test_sched.py:2,23`
- **证据**：运行时 services/app/gateway 全量扫无 `[FGE]:\LoveAI` 命中（仅 C:\Windows\Fonts、C:\Program Files 等系统路径，合理）；硬编码盘号全部落在 scripts\ 一次性/运维脚本。
- **影响**：换盘符/搬家后这些运维脚本直接失效（但不影响运行时桌宠）。P3。
- **建议修法**：统一 `Path(__file__).resolve().parents[1]` 推导（与 R4-9 loveai_gpt 同口径）；oneoff 目录可直接归档不改。

---

### N4 [P3] affection_events 审计链：relation_bonus / health_offset 派生跳变不落事件（R6 勘察 P1-1 同源未闭环）

- **位置**：`services/affection_engine.py:460-469` `get_total_with_bonus()`
  - total = `get_total(scores)`（18 维加权）+ `_get_relation_bonus()`（:433，按"首次消息距今天数"跨 `RELATION_BONUS_TIERS` 档）+ `health_offset(health)`（R3.3-84 健康度有界偏移）。
  - 写事件点 `_log_event`（:661）仅 event_type ∈ {message, recalc, decay, milestone, bonus, loyalty_bonus}。
- **证据**：bonus 随自然日跨档、health 随 Gottman 比变化时，`current_affection.total_score` 会跳变，但这两种派生变化**不产生 affection_events 行**，导致审计链 `total_before(N) ≠ total_after(N-1)`。R6 勘察 P1-1（6.0 断档）即此现象；R6 只隔离了 game_system 双写（W7-1），未给 bonus/health 派生跳变补事件。
- **影响**：好感度审计可追溯性缺口；终点值仍正确（get_total_with_bonus 实时算）。P3。
- **建议修法**：在 bonus 跨档或 health_offset 显著变化时补写 `event_type='tier_bonus'/'health_shift'`（dim=__derived__），或在 decay/recalc 事件里同时记录 base_total 与 bonus_total 分列。

---

### N5 [P3] game_system.record_interaction 的随机 bump 当次即被 load_from_db 覆盖（R6 W7-1 注释与实现不符）

- **位置**：`services/game_system.py:199-249`
  - :209 `add_affinity(random 1~3)`、:213/:218 亲密/信任关键词 `add_intimacy/add_trust(random 2~5)`；
  - :224 调 `_writeback_affection_delta(da,di,dt)`（:232-249）体内仅 `self.load_from_db()`；
  - `load_from_db` :289/:291/:295 把 `self.affinity=int(total_score)`、`self.intimacy/trust` 从 scores_json **重新覆盖**。
- **证据**：R6 W7-1 注释称"随机 bump 只留内存侧作游戏手感展示"，但实现里 `_writeback` 末尾 `load_from_db()` 立即把这组随机增量冲掉——内存最终恒等于权威 DB 值，随机 bump 当次即死。
- **影响**：无功能错误（内存=DB 反而一致），但注释承诺的"游戏手感随机增量"不生效，属误导性死代码。P3。
- **建议修法**：要么删掉 :209-219 的随机 add（既然要 reload），要么 `load_from_db` 后把本次 da/di/dt 再内存侧叠加一次以兑现注释；二选一，消除注释与实现分裂。

---

## 二、已核对为「非新 bug / 已闭环」的点（避免重复上报）

| 点 | 结论 |
|---|---|
| `privacy.encrypt_chat_history` / `upload_anonymous_data` 无人消费、settings_dialog 写 `privacy.encrypt_chat`/`allow_analytics` | **需求文档 docs\功能需求文档.md:1126 已自登记为「未实现/空开关」**（`[待实现]`），非 R7 新发现，不报。 |
| `active_person_id` 读写键 | service_facade:579/588/931/946 与 game_system:267 同键 `settings.key='active_person_id'`，一致，无断裂。 |
| affection_events event_type 枚举 | 写入点仅 affection_engine 6 类（message/recalc/decay/milestone/bonus/loyalty_bonus），R5 W5-4/R6 W7-1 已移除 interaction_writeback，无越界写入。 |
| scores_json 键契约 | 18 维 + health、无 loyalty（R2/R3 剥离、R6 快照形状对齐）；读侧 game_system:285/task_engine:1879/person_state_snapshot:173 均 `json.loads(... or "{}")` 防御，空值安全。 |
| financial_reports 列↔report_json | get_latest_report（financial_analyzer.py:411-428）先列后 `report.update(parsed)`，R5 W6-1/R6 W7-4/W7-7 已同步列与 JSON；stress_index/summary 已统一。 |
| vision_monitor / monitor_enabled 读取路径 | application.py:720/797、wechat_preview_panel.py:199 均读 `wechat.*` 子键；R6 勘察P2-1 已收口，无残留顶层读。 |
| 吞异常 `except Exception: pass` | 全量扫约 200+ 处，绝大多数为 GUI slot / 服务降级 / 缓存探测的刻意容错（带 logger.debug 或在非关键路径），未发现「关键写路径吞错导致数据丢失且无日志」的单点；不逐项上报。 |
| 运行时硬编码路径 | services/app/gateway 运行时链 0 个项目盘号路径命中（漏网全在 scripts\，见 N3）。 |
| no_reply_detector / dogmaster_orchestrator / proactive_outreach / strategy_history | 均有生产调用方（analysis_orchestrator、strategy_advisor、task_engine、chat_assist、chat_overlay），非死模块。 |

---

## 三、分区逐文件结论（核心主链）

| 分区 | 文件（抽查/重点核） | 结论 |
|---|---|---|
| services 好感/财务 | affection_engine.py、game_system.py、dual_track.py、financial_analyzer.py、data_pool.py | N1/N4/N5；其余 PASS（枚举/列契约已对齐 R5/R6） |
| services 导入/画像 | chat_importer.py、persona_analyzer.py、chat_retention.py、memory_service.py、deception_detector.py | PASS（R1–R6 已修；空值均 `or {}`/`or []` 防御） |
| services 网关/路由 | llm_gateway.py、free_model_router.py、free_router_kernel.py、registry/registry.py、scam_patterns.py、ocr_auto_router.py、ocr_franken 相关 | PASS（P0-8 降级链、R5/R6 registry 收口已核） |
| services 策略/任务 | strategy_advisor.py、task_engine.py、strategy_history.py、no_reply_detector.py、dogmaster_orchestrator.py | PASS（接线完整） |
| services 其他 | mood_service.py、medal_service.py、medal_service、runtime_paths.py、config_service.py、wiring_hooks.py、rag_service.py、backup_service.py | PASS（吞异常均降级容错；config_service 默认路径为登记项不报） |
| app 启动/门面 | application.py、service_facade.py（冻结只读）、background_scheduler.py、pet_config.py、pet_ws_server.py | PASS（service_facade 二进制垃圾为登记项） |
| app UI | main_window.py、settings_dialog.py、chat_overlay.py、immersive_mode.py、status_bar.py、wechat_preview_panel.py、onboarding.py | N2（settings_dialog:654 默认值）；其余 PASS（onboarding 双写 R5 已收口） |
| gateway | app\core\*、app\providers\*、各 probe/test_cherry | PASS（除 cherry/colibri 平台探测属外部工具适配） |
| scripts | 全部 .py | N3（硬编码 F:\ 绝对路径）；其余为一次性运维/演示脚本 |

---

## 四、结论

- **P0/P1**：本轮**未发现**新的验收红线崩溃或明显功能错；R1–R6 修复无回归（冻结文件哈希口径外抽查未发现新破损）。
- **P2×1**：N1 双阶段体系漂移（注入 LLM 的关系阶段桶与权威库不一致）——建议下一轮收口。
- **P3×4**：N2 settings 默认值、N3 scripts 硬编码路径、N4 审计派生跳变、N5 随机 bump 死代码。
- 最大可操作项：**N1**（统一阶段桶）与 **N2**（一行默认值 True→False，零风险）。

> 同批产物：本报告（R7 代码面）。需求-实现逐条差距由勘察C专项核对，合流时以本报告代码实证为准。
