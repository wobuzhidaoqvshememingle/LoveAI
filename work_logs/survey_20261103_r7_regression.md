# R7 勘察A：R6 修复回归审查报告（survey_20261103_r7_regression）

- 日期：2026-11-03（UTC+8）
- 工程根：`F:\LoveAI_Portable\LoveAI-v2`
- 性质：**只读勘察**——未写任何工程代码/配置/生产数据；DB 全程 `mode=ro`；仅在 `work_logs\` 留两个临时探针脚本（`_r7_survey_probe.py`、`_r7_config_probe.py`）。
- 依据：9 份 `fix_20261103_r6_*.md` + `acceptance_evidence_20261103_r6.md`（先全读）+ `workbuddy_bugs.md` 第7轮清单 + `workbuddy_fixed.md` R6 段。
- 方法：① 实算当前文件 SHA256 与 fix md「改后值」全串比对；② 冻结文件前缀基线比对；③ 关键源码段直读；④ DB `mode=ro` 抽查；⑤ mtime 扫描替代 git status。

---

## 总览结论

**R6 12 项修复全部 PASS，未发现 P0/P1/P2 级回归。**
- 11 个 R6 改后文件 SHA256 **全串 MATCH**（含 loveai.db、根 config.json）。
- 8 个 R1–R5 冻结文件前缀 **零漂移**（含 `app/service_facade.py` 453E6D00…，确认 R6 未碰）。
- DB 红线全部保持：integrity=ok / 39 表 / chat_messages=24,489 / 蛋卷=11,608 / total=73.9 / **interaction_writeback=0**。
- 新发现 3 项均为 **P3**（行为观察/文档注释/工具链），无数据正确性问题。

---

## 一、哈希核验（实算，全串）

| # | 文件 | fix md 改后值（前16） | 当前实算（前16） | 结果 |
|---|---|---|---|---|
| 1 | services/persona_analyzer.py | 39E22C5B CF875A98 | 39E22C5B CF875A98 | **MATCH** |
| 2 | services/affection_engine.py | F7BF3364 3379AAB1 | F7BF3364 3379AAB1 | **MATCH** |
| 3 | services/game_system.py | 4FB4B172 F2A10ECB | 4FB4B172 F2A10ECB | **MATCH** |
| 4 | services/loveai_gpt/python/ocr_franken.py | F62E2B2F 2A488A4C | F62E2B2F 2A488A4C | **MATCH** |
| 5 | services/data_pool.py | AA2739A2 8394A92C | AA2739A2 8394A92C | **MATCH** |
| 6 | app/widgets/wechat_preview_panel.py | 181AB525 9D541C17 | 181AB525 9D541C17 | **MATCH** |
| 7 | services/chat_retention.py | CEBAB776 6C9C8A37 | CEBAB776 6C9C8A37 | **MATCH** |
| 8 | gateway/app/providers/registry.py | 1223F25E 087A3B1D | 1223F25E 087A3B1D | **MATCH** |
| 9 | services/scam_patterns.py | 6E35D568 0E343B02 | 6E35D568 0E343B02 | **MATCH** |
| 10 | data/loveai.db | CA3BC3D7 C3F8B161 | CA3BC3D7 C3F8B161 | **MATCH** |
| 11 | config.json（根，gitignored） | 5CF854F1 9EE111F6 | 5CF854F1 9EE111F6 | **MATCH** |

**11/11 MATCH。**

## 二、冻结区回归（R1–R5 基线前缀）

| 文件 | 当前前缀 | 基线前缀 | 结果 |
|---|---|---|---|
| app/application.py | 6CE22F7D B9B6E983 | 6CE22F7D | MATCH |
| app/widgets/settings_dialog.py | 530F3D4C 63CD0152 | 530F3D4C | MATCH |
| app/service_facade.py | 453E6D00 784668B5 | 453E6D00 | MATCH |
| services/dual_track.py | 5C1651DB 2B7F71AE | 5C1651DB | MATCH |
| services/deception_detector.py | 1747586C A31F9ED0 | 1747586C | MATCH |
| models/database.py | 5BA75580 80CADDBE | 5BA75580 | MATCH |
| services/chat_importer.py | F8B017B7 …911F6901 | F8B017B7…1F6901 | MATCH（尾缀同） |
| services/financial_analyzer.py | 0AA4B213 …CEFFD94D | 0AA4B213…CEFFD94D | MATCH（尾缀同） |

**8/8 零漂移。** service_facade.py 未改（与 R6 约束一致）。

---

## 三、逐项现状（12 项）

### 1. 双写隔离（game_system）—— PASS（附 P3 行为观察，不修）

- **哈希**：game_system.py = 4FB4B172… MATCH。
- **源码实读**：
  - `_writeback_affection_delta`（:232-249）方法体仅 `self.load_from_db()`，无 `UPDATE current_affection`、无 `INSERT affection_events`。
  - 全文件 grep `UPDATE|INSERT|DELETE|current_affection`：唯一 SQL 是 `load_from_db` 内 :275 的 **SELECT**。
- **唯一 DB 写分路径确认**：全仓 grep `UPDATE/INSERT OR REPLACE current_affection`，生产代码仅 `services/affection_engine.py:635`（`_save_current` 内）一处；其余命中全部在 `tests/`、`scripts/`、`work_logs/`。`service_facade.py:3281` 与 `:4596` 两处调用方均汇入 `update_from_message` → `_save_current`。**update_from_message 确为唯一生产写分路径。**
- **调用链**：service_facade.py:1203 `_update_affection_from_analysis`（权威写）→ :1209 `get_game_system().record_interaction(chat_text,"")`（唯一生产调用方，已全仓 grep 确认）。
- **行为影响审查（按任务要求只审不修）**：
  - 生产代码中 `add_affinity/add_intimacy/add_trust` 的唯一调用点就是 `record_interaction` 自身（:209/214/219）——**不存在其它合法内存增量来源**，故 `load_from_db()` 重载不会丢任何「游戏侧已积累的合法增量」。
  - **但需指出**：:209/214/219 的随机 bump 在同一次调用内随即被 :247 `load_from_db()` 覆盖回 DB 权威值——fix md 所称「随机 bump 只留内存侧作游戏手感展示」**实际观察不到**（内存每轮都被重载成 DB 值）。净效果：内存恒=DB 权威分，DB 侧零随机泄漏。隔离目标达成，但「游戏手感随机递进」已不存在。
  - 重启/切人：`load_from_db` 每轮读 `settings.active_person_id` 重载，切人后下一条消息即对齐新人物 DB 值；重启后首轮消息自愈。**未引入新不一致**（反而比 R5 更一致）。
  - stage 跃迁现完全由 `update_from_message` 确定性驱动，`get_dialogue_context` 展示的 affinity/intimacy/trust 即 DB 值。

### 2. focr env 优先（ocr_franken._find_focr）—— PASS

- :124-133 顺序实读：① `os.environ["OCR_FOCR_EXE"]`（exists 即返回）→ ② `shutil.which("focr"/"focr.exe")` → ③ `DEFAULT_FOCR_CANDIDATES` 循环 → None。与 fix md 一致。

### 3. 根 config.json 四键同步 —— PASS

- 实读两文件比对（探针 `_r7_config_probe.py`）：

| 键 | 根 config.json | data/config.json |
|---|---|---|
| app.first_run | False | False |
| onboarding_done | True | True |
| wechat.monitor_enabled | False | False |
| wechat.vision_monitor_enabled | False | False |

`four_keys_equal = True`；两侧顶层 `vision_monitor_enabled` 均不存在（无旧路径残留）。微信两开关 false/false 铁律保持。

### 4. financial_reports 残留 —— PASS（DB mode=ro 实算）

- id=63：列 `stress_index=88`，JSON `stress_index=88`，match=True。
- id=65：列 `stress_index=88`，JSON `stress_index=88`，match=True。
- id=6 / id=61：`summary='0'`（str），非字符串行数=0。
- `suggested_amount_limit<=0` 残留=0。

### 5. registry 三条收口 —— PASS

- free_llm_com（:169-170）：`enabled_by_default=False` / `priority=81`。
- ovhcloud_anon（:185-186）：`enabled_by_default=False` / `priority=82`。
- nvidia_build（:343-344）：`enabled_by_default=False` / `priority=83`。
- R5 的 huggingface_ssh（:153-154 False/80）保持未动；可达 verified_ok 条目（llm7/pollinations enabled=True）未受影响。

### 6. scam_patterns 措辞 —— PASS

- :360 `f"加权信号强度仅为 {total_hits}（阈值 {MIN_SIGNALS_FOR_CONFIDENT}），"`
- :385 `f"对话中「{top_pattern.value}」加权信号强度达 {total_hits}，"`
- 阈值比较/confidence 公式未动（grep 无「个弱信号/个疑似/个信号」旧措辞残留）。

### 7. persona 最新 200 窗口 + b" 过滤 —— PASS

- :4623-4626：有 `created_at` → `sorted(msgs, key=..., reverse=True)[:200]`（最新 200）；无时间戳 → `msgs[-200:]` 兜底。
- :4629：`re.match(r'^b[\'"][^\'"]*\\x', t)` 同时过滤 b' 与 b" 形式。

### 8. 快照形状（take_daily_snapshot）—— PASS

- :1250-1259 实读：`raw=get_current()`（18+loyalty）→ `_clamp_scores(raw)`（丢 loyalty）→ health 取自 raw，缺则 `_read_stored_health`，clamp 后补回 → `get_total_with_bonus` 先补 health 再算总分 → dumps。与 `_save_current`（:616-643，18 clamped + health、loyalty 走 dual_track UPSERT）同序同口径。
- DB 实算蛋卷快照（2026-11-03/73.9）：**19 键 = 18 维 + health，无 loyalty**，has_health=True。

### 9. data_pool 枚举补「极高」—— PASS

- :42 `"enum": {"risk_level": ["低", "中", "高", "极高", "观察"]}`。

### 10. wechat_preview_panel 配置路径 —— PASS

- :198-199 `wechat_cfg = cfg.get("wechat", {})` → `wechat_cfg.get("vision_monitor_enabled", False)`，与 `app/application.py` 同键；旧顶层读已移除。

### 11. retention A 策略归一化 —— PASS

- :245 ROW_NUMBER CTE：`PARTITION BY person_id ORDER BY REPLACE(created_at, 'T', ' ') DESC, id DESC`；B 策略 :150 `MAX(REPLACE(...))` 早已在位，两策略现已同口径。

### 12. 第 7 轮全部 8 条落地状态 —— 全部落地（PASS）

对照 `workbuddy_bugs.md` 第7轮新 bug 清单（P2×4 + P3×4）逐条核验：

| 第7轮条目 | R6 修复落点 | 本轮核验 |
|---|---|---|
| W7-1 双写 current_affection（P2） | game_system._writeback→load_from_db | PASS（见项1） |
| W7-2 focr env 被 PATH 抢占（P2） | ocr_franken._find_focr 顺序 | PASS（见项2） |
| W7-3 根 config first_run/onboarding_done（P2） | 根 config 四键同步 | PASS（见项3） |
| W7-4 financial id=63/65 stress_index（P2） | DB report_json 对齐列值 88 | PASS（见项4） |
| W7-5 registry 三条 verified_bad（P3） | enabled=False + priority 81/82/83 | PASS（见项5） |
| W7-6 根 config wechat.monitor_enabled=true（P2） | 根 config 同步 false | PASS（见项3） |
| W7-7 financial id=6/61 summary 类型（P3） | JSON summary→'0' | PASS（见项4） |
| W7-8 scam_patterns 措辞（P3） | 文案改「加权信号强度」 | PASS（见项6） |

---

## 四、DB mode=ro 抽查结果（实算）

| 项 | 实算 | 期望/基线 | 结果 |
|---|---|---|---|
| integrity_check | ok | ok | PASS |
| 表数量 | 39 | 39 | PASS |
| chat_messages | 24,489 | 24,489 | PASS |
| 蛋卷 0d3d74cd 消息 | 11,608 | 11,608 | PASS |
| 蛋卷 current_affection.total_score | 73.9 | 73.9 | PASS |
| affection_events event_type 分布 | decay=55 / recalc=1 / bonus=1 | decay=55/recalc=1/bonus=1 | PASS |
| **affection_events interaction_writeback 行** | **0** | 0（双写隔离后路径移除） | **PASS（真实）** |
| affection_stage_log | 恰 3 行（id7 demo 4→5@52 / id11 demo 5→6@63 / id13 蛋卷 6→7@73.9） | 3 行 | PASS |
| 蛋卷 snapshot scores_json | 19 键=18+health，无 loyalty | 18+health 无 loyalty | PASS |
| fr id=63/65 stress_index 列 vs JSON | 88 vs 88（一致） | 一致 | PASS |
| fr id=6/61 summary | '0' / '0'（str） | 全字符串 | PASS |
| fr summary 非字符串行 | 0 | 0 | PASS |
| fr suggested_amount_limit≤0 | 0 | 0 | PASS |

**interaction_writeback=0 已由 DB 实证**（非仅源码推断）：双写隔离后该审计写入路径确已不存在于生产行为。

---

## 五、git status / 工作树洁净度

- `.git` 目录存在，但 **git CLI 不在 PATH**（R6 记录同样「git 不可用」），常见安装路径（Program Files / LOCALAPPDATA / LoveAI_Portable）均未找到 git.exe → **无法执行 `git status`，该项登记为受限未核**。
- **替代核验（mtime 扫描）**：以 R6 验收时间 2026-11-03 08:07:20 为界，全工程递归扫描（排除 .git/.venv/__pycache__/work_logs）——此后唯一被触碰的文件是 `data/loveai.db-shm`（09:09:51），系本轮 `mode=ro` 打开 WAL 库自动触碰共享内存索引所致（与 R6 文档说明一致，-wal 无页写入）。**R6 验收后无任何代码/配置/生产数据文件被外部改动**；叠加 11/11 哈希全串 MATCH 与 8/8 冻结前缀零漂移，工作树功能等价于「干净」。

---

## 六、新问题清单（R7 本轮发现）

| # | 优先级 | 问题 | 影响面 | 建议（本轮不修） |
|---|---|---|---|---|
| N1 | **P3** | `game_system.record_interaction` :209/214/219 的随机 bump（affinity+1~3/intimacy+trust+2~5）在同一次调用内被 :247 `load_from_db()` **立即覆盖回 DB 值**——fix md「随机 bump 只留内存侧作游戏手感展示」实际观察不到；且 :203-206 计算的 before/delta 与 :224-227 传入的 da/di/dt 参数成为**死算术**（新 `_writeback_affection_delta` 已不消费它们）。 | 无数据正确性问题：DB 隔离目标已达成、内存恒=权威库、stage 由确定性写驱动。仅：① fix md 描述与实际行为有出入；② 每轮对话的「游戏手感随机递进」实际不存在；③ 死代码/死参数。 | 后续轮次二选一：要么真正保留内存 bump（`_writeback` 不再 reload），要么删死算术+改注释与文档。 |
| N2 | **P3** | `game_system.py:221` 注释仍写「F-R2-2：把实际生效的增量回写 current_affection（短事务，DB += delta）」——与现状（只 reload 不写 DB）不符，属 stale 注释。 | 仅文档误导，阅读时可能误判写路径。 | 下次触碰该文件时顺手改注释。 |
| N3 | **P3** | `record_interaction` 每条消息新增 1 次 `sqlite3.connect` + 2 条 SELECT（`load_from_db` 内 settings + current_affection）。 | 性能微成本（每轮对话 1 次同步 DB 读），当前量级无感知；高频对话下可考虑连接复用/懒重载。 | 登记，暂不修。 |

**无 P0/P1/P2 新问题。** R6 修复未引入数据不一致、未破坏冻结区、未破红线。

### R6 已登记遗留（本轮复核仍在，不重复报）
- `services/config_service.py:16` 默认 `config_path="config.json"`（相对 CWD）与生产 `runtime_paths.config_path()`（data/config.json）口径不统一；若干测试/脚本仍裸 `ConfigService()` 读根模板。
- `persona_analyzer.py` data_sufficient=False 时兜底写 `"未知"`，不在 data_pool 枚举内（无下游消费点）。
- `unwarranted_attention.risk_level` 英文子枚举（low/medium/high/critical）未纳入顶层契约校验。
- `aita_diagnosis.py:150` 的 `deception_risk in ("高","high","4","5")` 未列「极高」。

---

## 七、受限与未做项

1. **git status 未能直接核验**（git CLI 不可用）——以 mtime 扫描 + 全量哈希 MATCH 替代，结论如上。
2. **未重跑全量 pytest**（R6 验收轮 2550 passed/2 skipped/0 failed，耗时约 15 分钟；本轮所有被验文件哈希与验收时逐串一致，pytest 结论可继承）。
3. 本轮为只读勘察，未执行任何修复；N1–N3 均按任务要求「行为影响审查，不修」登记。

---

## 结论

R6 轮 12 项修复（自主勘察 4 + 第7轮清单 8）现状全部 **PASS**：11 改后文件哈希全串 MATCH、8 冻结文件零漂移、DB 红线与 interaction_writeback=0 经 mode=ro 实证、双侧 config 四键一致。双写隔离的唯一权威写分路径（affection_engine.update_from_message → _save_current:635）已全仓确证。新发现仅 3 项 P3（游戏手感随机 bump 实际被 reload 覆盖的文档/死代码观察、stale 注释、每轮一次 DB 读的微成本），无 P0–P2 回归。
