# G7b 只读验收报告（acceptance_evidence_20261103_g7b.md）

- 日期：2026-11-03
- 工程根：`F:\LoveAI_Portable\LoveAI-v2`；venv `.venv\Scripts\python.exe`；主库 `data\loveai.db`（`mode=ro` 只读连接）
- 本轮范围：仅 `services/affection_engine.py` 一个文件（新增 `_b_signals()`：B1–B13 硬编码维度 + 反信号四象限 + LLM 维度 fail-soft 信号记录；`affection_reasoning.py` 未改）
- 验收脚本：`work_logs\_g7b_verify.py`（输出 `_g7b_verify_out.txt`）
- 约束：全程只读，未写 DB/代码、未删文件、未跑 GUI

---

## 总览：全部 PASS

| # | 验收项 | 结果 |
|---|---|---|
| 1 | 全量 pytest | **PASS** 2598 passed / 2 skipped / 0 failed |
| 2 | affection_engine 哈希 + .bak 链 | **PASS** post=F293…3C78C；bak=63A2…BEE7 |
| 3 | DB mode=ro 红线 | **PASS** 全命中（生产 total=73.9 未动） |
| 4 | R1–R6 冻结回归（11 文件） | **PASS** 前缀零漂移 |
| 5 | 双侧 config 四键一致 | **PASS** root==data |
| 6 | 功能源码抽查（_b_signals 接线/r7b 不入 WEIGHTS/fail-soft） | **PASS** |

---

## 1. 全量 pytest

```
2598 passed, 2 skipped, 110 warnings, 48 subtests passed in 710.86s (0:11:50)
```
- 2598 = R7 基线 2590 + G7b 新增 8，与预期「2598」精确吻合；**0 failed**。
- 2 skipped = C 编译链路未接入（环境性，历轮一致）。
- **PASS**

## 2. 哈希 + .bak 链

| 文件 | 实算 SHA256 | 期望 | 结果 |
|---|---|---|---|
| services/affection_engine.py（改后） | `F293A316D2206D92A401053183A8316159579C6A84665A518DEA553433F3C78C` | 前缀 F293 / 后缀 3C78C | **PASS**（前缀=True，后缀=True） |
| services/affection_engine.py.bak_20261103_g7b | `63A2F23F6D5E0A48BE27584515898371C45C8BE72F5E21088FD9486A4146BEE7` | 前缀 63A2 / 后缀 BEE7（=R7 G7 改后） | **PASS**（链闭合） |

- .bak_g7b 实算 = R7 验收时记录的 G7 改后值（63A2…BEE7），证明 G7b 改前基线正确、未越级改动。

## 3. DB mode=ro 红线

| 项 | 实算 | 期望 | 结果 |
|---|---|---|---|
| integrity_check | ok | ok | PASS |
| chat_messages | 24,489 | 24,489 | PASS |
| 蛋卷 0d3d74cd | 11,608 | 11,608 | PASS |
| 蛋卷 current_affection.total_score | **73.9** | 73.9 不动（G7b 未重跑生产） | PASS |
| loyalty | 28 | 28 | PASS |

## 4. R1–R6 冻结回归（本轮只动 affection_engine，其余零漂移）

| 文件 | 实算前缀 | 基线 | 结果 |
|---|---|---|---|
| app/application.py | 6CE22F7D | 6CE22F7D | PASS |
| services/dual_track.py | 5C1651DB | 5C1651DB | PASS |
| models/database.py | 5BA75580 | 5BA75580 | PASS |
| services/financial_analyzer.py | 0AA4B213 | 0AA4B213 | PASS |
| services/persona_analyzer.py | 39E22C5B | 39E22C5B | PASS |
| services/loveai_gpt/python/ocr_franken.py | F62E2B2F | F62E2B2F | PASS |
| services/data_pool.py | AA2739A2 | AA2739A2 | PASS |
| app/widgets/wechat_preview_panel.py | 181AB525 | 181AB525 | PASS |
| services/chat_retention.py | CEBAB776 | CEBAB776 | PASS |
| gateway/app/providers/registry.py | 1223F25E | 1223F25E | PASS |
| services/scam_patterns.py | 6E35D568 | 6E35D568 | PASS |

## 5. 双侧 config 四键一致

```
ROOT = [first_run:False, onboarding_done:True, wechat.monitor_enabled:False, wechat.vision_monitor_enabled:False]
DATA = [first_run:False, onboarding_done:True, wechat.monitor_enabled:False, wechat.vision_monitor_enabled:False]
equal = True
```

## 6. 功能源码抽查

| 抽查 | 源码证据（services/affection_engine.py） | 结果 |
|---|---|---|
| `_b_signals` 接线在 recalc 内 `_behavior_offsets` 之后 | `recalculate_from_history`(:1006)：:1127 `behavior=self._behavior_offsets(messages)` → :1137 `b_signals,b_offsets=self._b_signals(messages)` | PASS（顺序正确） |
| r7b_* 扩展键不在 WEIGHTS、不喂 get_total | :1143 注释「r7b_* 信号落 scores_json 扩展键（不在 WEIGHTS，不影响 get_total）」；:1145 `scores["r7b_quadrant"]`、:1146 `analysis["r7b_signals"]`；:1259 注释重申「不影响 get_total 加权」；:79 权重基数自检仍为 ΣWEIGHTS=107（18 维键集合未动） | PASS |
| B1–B13 维度 + 四象限 | `_b_signals`(:1272) 返回 (signals, offsets)；落 `r7b_b1_explore_rate … r7b_b13_q_trend`（:1391-1403）+ `r7b_quadrant` | PASS |
| LLM 维度 fail-soft 记录 | :1258「LLM 缺失/失败时该维度只记录不计分，不阻塞」；:1355「LLM 维度关键词 fallback 信号记录（fail-soft，不计分）」；:1404 `r7b_b8_jealousy`、:1405 `r7b_b12_exclusive` 标注「LLM fallback，fail-soft」 | PASS |

---

## 结论

G7b 单文件补充轮通过只读验收：**pytest 2598/2/0 全绿（=R7 2590+8）、affection_engine 改后 F293…3C78C 且 .bak=63A2…BEE7 链闭合、生产蛋卷 total=73.9 未动、11 冻结文件零漂移、双侧 config 四键一致、_b_signals 接线与 fail-soft 框架源码确认**。无回归、无误改。蛋卷红线（chat_messages=11,608、total=73.9）保持。
