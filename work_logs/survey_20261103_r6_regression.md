# R6 勘察 A — R5 改动文件回归审查报告（只读）

- 日期：2026-11-03
- 范围：R5（commit 1e263ae）8 项修复，只读审查，未改任何文件/DB
- 方法：对照 R5 fix md + 读代码现状 + live DB `mode=ro` 抽查 + 跑新测试 19 例
- 红线核对：`chat_messages` = 24489（与 R5 fix md 一致，未破）；persons = 323

---

## 总结论

**8 项中 6 项 PASS，2 项发现低危问题（均不影响功能主链路，但与 fix md 自述形状不符）。**
无高危回归，无审计断链，无路由错选，无枚举/limit 残留。

| # | 项 | 结论 |
|---|----|------|
| 1 | financial_analyzer 迁移自洽 | **PASS** |
| 2 | chat_importer occupation/守卫 | **PASS** |
| 3 | affection_engine 审计链/快照 | **发现问题（低-中）** |
| 4 | game_system 回写审计行 | **PASS** |
| 5 | onboarding/main_window 双写 | **PASS** |
| 6 | registry ssh 收口 | **PASS** |
| 7 | ocr_franken 四层路径 | **发现问题（低）** |
| 8 | 新测试断言质量 | **PASS** |

---

## 1. financial_analyzer.py — PASS

证据（live DB `mode=ro` 抽查 75 行全量）：
- 列侧：`suggested_amount_limit<=0` = **0**；`consumption_level NOT IN (low,mid,mid_high,high)` = **0**；distinct = {mid, low, mid_high}。
- report_json 侧：75 行逐行 `json.loads`，`report_json.consumption_level` 非标准 = **0**，`report_json.suggested_amount_limit<=0` = **0**，列与 report_json 不一致 = **0**。
- 4 个原坏 person 最新行：person_4308df538e92 / wx_Lee512769 / wx_nimapi766492069 → level=mid, limit=6765.0；wx_YONG692282836 → level=low, limit=6765.0。与 fix md 第五节一致。

代码自洽性：
- `get_latest_report`（:385-441）：先建列侧 base dict，再 `report.update(json.loads(report_json))`，最后用 `raw_signals` 列覆盖。迁移同时改了列与 report_json，二者一致，update() 不会引入陈旧值。
- `_validate_llm_report`（:453-503）：`consumption_level` strip+lower 后必须 ∈ {low,mid,mid_high,high}；`suggested_amount_limit` 必须 ∈ [1.0, 1e6]（拒 0/负/NaN/Inf/天文数字）。中文枚举（'中'/'低'）一律拒绝 → 走 `_estimate_from_signals` 兜底。
- `_estimate_from_signals([])`（:556-654）：默认 consumption="mid"，`suggested_limit = max(500, ...)`。这与迁移决策"无/unknown → mid"语义同源。
- `check_demand_feasibility`（:219-288）：`limit<=0 → ratio=inf`。新写入路径（LLM 校验后 或 兜底 floor 500）永远 limit≥1；存量已清洗为 0 行残留。**ratio=inf 路径在新写入与存量两侧均已杜绝。**

无发现问题。

---

## 2. chat_importer.py — PASS

证据：跑 `tests/test_chat_importer_occupation.py` 5 例全绿。

`_occupation_candidate_ok`（:107-137）分句级 all() 逻辑手工推演：
- 「我爸是医生，我是学生」：fam_words=[我爸]；cand_clauses（"学生"）=["我是学生"]；"我是学生"不含"我爸" → all()=False → 保留学生。✓
- 「我爸职业是医生」：cand_clauses=["我爸职业是医生"]，含"我爸" → all()=True → 排除。✓
- 「我爸职业是老师，我职业也是老师」：cand_clauses=["我爸职业是老师","我职业也是老师"]；后者不含"我爸" → all()=False → 保留老师。✓
- 候选只在亲属分句 → 排除；自述分句含候选 → 保留。逻辑与注释一致。

`_WX_NICK_TS` 守卫（:567-579）：`if known_dir or has_date` 才认「昵称 时间」行；裸「好的 12:30」（非已知别名、无日期）落回 content，不会被误当昵称切消息。R3 守卫有效。

二进制垃圾 b'\x' 过滤：R5 未改 chat_importer.py 解析逻辑（仅新增测试文件）。`_read_text_auto`（:461-474）utf-8 严格→gb18030→utf-8+replace，undecodable 字节变 U+FFFD。1755 条二进制垃圾是 plan 里"登记不修"项，非 R5 引入，本次不判回归。

无发现问题。

---

## 3. affection_engine.py — **发现问题（低-中）：快照 scores_json 形状与 current_affection 不一致**

### 发现 3-A（主）：take_daily_snapshot 写出的快照含 loyalty、丢 health

- 代码：`take_daily_snapshot`（:1249-1265）：
  ```python
  scores = self.get_current(person_id)          # :1250
  ...
  "scores_json": json.dumps(scores, ...)        # :1262
  ```
- `get_current`（:391-420）：从 WEIGHTS 建 18 维，再 :414 `scores[LOYALTY_KEY] = dual_track.read_loyalty(...)`。**它不返回 health**（health 不在 WEIGHTS 里，:403 只 loop WEIGHTS）。
- 因此代码路径写出的快照 scores_json = **18 维 + loyalty**，无 health。
- 而 `current_affection.scores_json` 经 `_save_current`（:615-644）= **18 维 + health**，无 loyalty（R3.3-78 刻意把 loyalty 剥离到独立表）。
- live DB 实测：
  - 种子快照 id=29（蛋卷，fix md 手动 SQL 插入）= 19 键 = 18 + **health**，**无 loyalty**。
  - current_affection 各行 = 19 键 = 18 + **health**，无 loyalty。
  - **二者形状一致——但这是手工 SQL 的结果，不是代码路径的结果。**
- 下次 `apply_daily_decay` 触发 `take_daily_snapshot` 时（:1244），DELETE 当日行后 INSERT 的新快照会变成 18 + **loyalty**（无 health），与 id=29 及 current_affection 形状分叉。
- fix_20261103_r5_audit_chain.md §3 自述"scores_json 取当前 current_affection（19 键：18 好感 + health，无 loyalty，R2 后保持）"——**该描述只对手工种子行成立，对代码路径不成立**。

影响评估：
- 低-中。`get_history`（:1267-1281）与冲突检测（:1426+）按 `date`/`total_score` 列取数，不逐维读 scores_json，故 total_score 曲线不受影响。
- 但：(a) 新快照把 loyalty 重新混进 scores_json blob，部分回退 R3.3-78 的剥离决策；(b) health 维度在快照曲线上自此丢失（id=29 之后的快照无 health）；(c) 下游若按 WEIGHTS 迭代读快照，多出的 loyalty 键被忽略，不出错，但形状漂移是事实。

建议修复方向：
- `take_daily_snapshot` 不要直接 `json.dumps(get_current())`，改为先 `_clamp_scores(scores)`（只留 WEIGHTS 18 维），再补 `HEALTH_KEY`（读 `_read_stored_health`），与 `_save_current` 落库形状对齐。即：快照 scores_json = 18 + health，无 loyalty。

### 其余子项 PASS

- **`_maybe_log_stage_up` 幂等**（:691-711）：`INSERT OR IGNORE` + `CREATE UNIQUE INDEX idx_stage_log_person_stage`（:360-363，live DB `PRAGMA index_list` 确认 unique=1）。重算回退再进已达阶段静默跳过，符合"阶段勋章一次性解锁"语义。live stage_log = 3 行（id=7 demo 4→5、id=11 demo 5→6、id=13 蛋卷 6→7@73.9），无重复。
- **recalculate_from_history**（:964-1089）：:1089 调 `_maybe_log_stage_up`，受 UNIQUE 约束保护，重算不会重复插同阶段行。
- **apply_daily_decay 接快照**（:1241-1246）：`take_daily_snapshot` 内部 DELETE 当日 + INSERT，同日重复调用幂等（一行）。空 person（有 chat_messages 无 current_affection）会被 `_save_current` 建全 50 行——此行为 R5 前已存在（:1235），非 R5 回归。
- **loyalty 衰减**（:1228-1234）：走 `dual_track.apply_loyalty_decay` 独立表，不污染 scores_json；读侧 get_current 从 loyalty 表读回补到返回 dict（仅内存返回，不落 scores_json）。dual_track 干净。

---

## 4. game_system.py — PASS

`_writeback_affection_delta`（:232-306）：
- **字段对齐**（:278-296）：INSERT 列 = (person_id, changed_at, dim, delta, reason, total_before, total_after, stage_before, stage_after, event_type)。live DB `PRAGMA table_info(affection_events)` = 11 列（id PK + 上述 10 列），完全对齐。event_type 硬编码 'interaction_writeback'，dim='__total__'。
- **事务原子性**：:249 `BEGIN IMMEDIATE` → :270 UPDATE current_affection → :278 INSERT affection_events → :297 commit；:302-304 except → rollback。UPDATE 与 INSERT 同事务，异常一起回滚，无审计行/更新断链。
- **stage 计算**：:293-294 `max(0,min(9,int(total//10)))`。对照 `affection_engine.get_stage`（:1171-）按 <10/<20/.../>=90 分档，在 [0,100] 钳制域内完全等价（边界 70.0→7、100→9 均一致）。
- **float 精度**：delta/tb/ta 均 round(.,2)/(.,1)；new_total clamp [0,100]。无精度漂移。
- scores_json 部分更新（:259-273）：loads 全行（含 health）→ 仅改 intimacy/trust → dumps 回写，health 不丢。

无发现问题。

---

## 5. onboarding.py / main_window.py — PASS

- **双写时序**（main_window.py :316-349）：:321 `cfg.get("onboarding_done")` 读存活 ConfigService 内存；向导关闭后 :338-339 `cfg.set("onboarding_done", True); cfg.set("app.first_run", False)`。
- **内存不被回盖**：`config_service.set`（:101-111）先 `config[keys[-1]]=value` 改内存 `self._config`，再 `self._save()` dump 整份内存。引导完成后内存 first_run=False，后续 settings_dialog 全量 `_save()` dump 的是这份内存，不会回写 True。fix md §项1 的"内存快照陈旧覆盖"根因已收口。
- `is_first_run()`（onboarding.py :62-97）无参读 live config.json 顶层 onboarding_done，读不到回退旧 marker 文件。`complete_onboarding()`（:100-）无参仍写旧 `data/onboarding_done.json`（dead write，生产无人读，fix md 已说明为兼容缝，无害）。
- live `data/config.json` 未改（两键本就一致），无残留隐患。

无发现问题。

---

## 6. gateway/app/providers/registry.py — PASS

- huggingface_ssh（:134-156）：`enabled_by_default=False`、`priority=80`、`verified_status="needs_ssh"`（:1397）。
- **路由选择**：`zero_config_entries()`（:1444-1454）排序键 = `(_ORDER[verified_status], priority)`。_ORDER：verified_ok=0 / needs_local=1 / needs_ssh=2 / needs_browser=3 / unverified=4 / verified_bad=5。ssh 在 needs_ssh 桶（order=2），priority=80 只在桶内沉底；所有 verified_ok（order=0）条目无论 priority 都排在它前面。
- main.py 自动注册只挑 verified_ok（fix md 已述），ssh（needs_ssh）本就不会被自动路由。priority 1→80 仅影响 Dashboard 在 needs_ssh 桶内的展示顺序，**不会选到 ssh，也不挤压其他 provider**（verified_ok 桶顺序完全不变）。

无发现问题。

---

## 7. services/loveai_gpt/python/ocr_franken.py — **发现问题（低）：权重目录未走冻结感知 app_root**

### 发现 7-A

- `_resolve_app_root()`（:36-44）：优先 `runtime_paths.app_root()`，回退 `__file__.parents[3]`。focr.exe 候选 :59 走 `_resolve_app_root() / "tools"/"franken_ocr"/"focr.exe"`，冻结感知正确。
- **但 `DEFAULT_FOCR_MODEL_DIR`（:72）硬编码**：
  ```python
  DEFAULT_FOCR_MODEL_DIR = Path(__file__).resolve().parents[3] / "tools" / "franken_ocr" / "models"
  ```
  **未走 `_resolve_app_root()`**。PyInstaller 冻结态下 `__file__` 指向解压临时目录（_MEIPASS），与 `runtime_paths.app_root()`（安装/运行目录）可能不同 → 权重目录查找位置与 focr.exe 不一致。
- 影响：低。权重 4.16GB 本就不打包，`_detect_weights`（:90-102）找不到时 `weights_ready=False`，`available()` 仍可能 True（focr.exe 在），但真实 OCR 调用 focr 会因缺权重返回非零 → `_run` 抛 RuntimeError（:150）。不崩溃，降级为 NOT_READY。与修复前相比不新增故障，只是冻结态下权重查找路径与 focr 路径口径不统一。
- env 覆盖：`OCR_FOCR_EXE`（:55-57）与 `FOCR_MODEL_PATH`（:93/:108）均最高优先，可手工纠偏。
- FrankenOCR 构造失败降级：__init__ 找不到 focr 时 self.focr=None，available()=False，ocr_image 抛 FileNotFoundError（:135-139），调用方应先查 available()（selftest :192-194 已示范）。

建议修复方向：把 :72 改为 `_resolve_app_root() / "tools"/"franken_ocr"/"models"`，与 focr.exe 候选同根。

无其他问题。

---

## 8. 新测试文件 — PASS

- `tests/test_chat_importer_occupation.py`（5 例）：
  - a) 「我爸是医生，我是学生」→学生（自述不被亲属连坐）
  - b) 「我爸职业是医生」→None（家人职业仍排除）
  - c) 「我爸职业是老师，我职业也是老师」→老师（all() 不连坐）
  - d) 「我的专升本是网课」→学生（专升本在读）（真实信号）
  - e) 「我在上课的时候不能玩手机」→None（场景描述非身份）
  - 断言打在 `_extract_occupation_birthday` 的真实输出值上，覆盖真边界（自述 vs 亲属分句、否定前瞻 `(?![的时间])`），不是只测实现细节。
- `tests/test_financial_analyzer.py`（新增 2 例，共 14）：
  - `test_validate_llm_report_invalid_falls_back`：unknown/0、-100、NaN、1e9、中文'中'/'低' → 均 assertIsNone；合法 " HIGH " → 归一化 high。
  - `test_generate_report_bad_llm_falls_back_with_floor`：LLM 返回 unknown/0 → 回退兜底 limit>0 → 对 500 元礼物不再 dangerous。端到端覆盖。
- 实跑：`pytest tests/test_chat_importer_occupation.py tests/test_financial_analyzer.py -q` → **19 passed in 2.26s**。

无发现问题。

---

## 遗留/未决（登记，不修）

1. 快照 scores_json 形状漂移（发现 3-A）：低-中，建议下一轮把 `take_daily_snapshot` 对齐 `_save_current` 形状（18+health，无 loyalty）。
2. ocr_franken 权重目录未走 app_root（发现 7-A）：低，建议一行改为 `_resolve_app_root()`。
3. 1755 条二进制垃圾聊天行：plan 已登记"不修（待用户拍板口径）"，非 R5 回归。
4. game_system `_writeback_affection_delta` 的 total_score 只 += da（affinity delta），intimacy/trust 增长不入 total——此为 F-R2-2 旧设计，非 R5 引入，本轮不判。

## 勘察产物

- 临时脚本：`work_logs/_r6_survey_probe.py`、`work_logs/_r6_survey_rj.py`（只读 mode=ro，可留）
- 本报告：`work_logs/survey_20261103_r6_regression.md`
