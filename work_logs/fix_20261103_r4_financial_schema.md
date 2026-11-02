# R4-W5#1 修复：financial_analyzer LLM 路径 schema 校验

- 日期：2026-11-03
- 唯一所有权文件：`services/financial_analyzer.py`
- 严重度：P2（生产实锤：人物所有礼物/大额需求恒判 dangerous）
- 触发：gui_stderr_r1.log:1425「消费水平=unknown, 建议上限=0」

## 问题根因

`_llm_analyze()`（原 :440-486）把 LLM 返回的 JSON 原样返回，无任何 schema/值域校验。
`generate_report()` 仅在 `report is None` 时回退 `_estimate_from_signals()`；
当 LLM 返回非 None 的垃圾 dict（`consumption_level="unknown"`、`suggested_amount_limit=0`）时，
既不抛异常也不触发兜底，`_save_report()` 直接落库 `limit=0`。
下游 `check_demand_feasibility()`（:238-242）`limit<=0 → ratio=inf → 恒判 dangerous`。
兜底路径 `_estimate_from_signals()`（:567）有 `max(500)` 保底，LLM 路径被绕过。

## 改动摘要（文件:行号）

文件：`services/financial_analyzer.py`

1. `generate_report()` LLM 分支（新 :139-150）：LLM 结果经 `_validate_llm_report()` 校验，
   返回 None（校验未过）即记 warning 并落到底层 `if report is None → _estimate_from_signals()` 兜底。
2. 新增类常量（新 :446-451）：
   - `_VALID_CONSUMPTION_LEVELS = frozenset({"low","mid","mid_high","high"})`
   - `_LIMIT_MIN = 1.0` / `_LIMIT_MAX = 1_000_000.0`
3. 新增方法 `_validate_llm_report()`（新 :453-497）：
   - report 必须为 dict；
   - `consumption_level` 须为字符串，strip+lower 后 ∈ 已知枚举（否则拒绝，整体回退）；
   - `suggested_amount_limit` 须可解析为 float 且 ∈ [1.0, 1_000_000.0]（拒绝 0/负数/NaN/Infinity/天文数字）；
   - `stress_index` 若提供须 ∈ [0,100]；
   - 校验通过返回归一化后的 dict；任一不过返回 None。
4. 正常 LLM 结果路径不变（合法值原样透传，仅做枚举归一化）。

## 备份与校验和

- 备份路径：`services/financial_analyzer.py.bak_20261103_r4_llm_schema`
- 改前 SHA256：`D77A6E52A5AD471B3D7BC28897BDE7435764DE4D168837D1C1BC3440594CD50A`
- 备份 SHA256（与改前一致）：`D77A6E52A5AD471B3D7BC28897BDE7435764DE4D168837D1C1BC3440594CD50A`
- 改后 SHA256：`0AA4B2137B0BF502E56B41853CAC6E0DA2088A40FDF9E3CB09E10218CEFFD94D`

## TDD 复现证据（修复前）

构造 LLM 返回 `consumption_level="unknown", suggested_amount_limit=0`，对 500 元礼物做可行性检查：

```
=== A_非法LLM(unknown/0) ===
  LLM返回: consumption_level='unknown', suggested_amount_limit=0
  落库:    consumption_level='unknown', suggested_amount_limit=0.0
  报告:    consumption_level='unknown', limit=0
  可行性检查(item=500.0): risk=dangerous, ratio=999.0, feasible=False   # <-- bug：连 500 元都被否
=== B_合法LLM(mid_high/5000) ===
  落库:    consumption_level='mid_high', suggested_amount_limit=5000.0
  可行性检查(item=500.0): risk=low, ratio=0.1, feasible=True
```

## 验证证据（修复后）

py_compile：`PY_COMPILE_OK`。

复现脚本重跑：

```
LLM 财务报告校验未通过（消费水平/建议上限非法），走规则兜底
=== A_非法LLM(unknown/0) ===
  落库:    consumption_level='mid', suggested_amount_limit=6765.0   # <-- 兜底，>500 保底
  报告:    consumption_level='mid', limit=6765.0
  可行性检查(item=500.0): risk=low, ratio=0.07, feasible=True      # <-- 不再 0/inf/dangerous
=== B_合法LLM(mid_high/5000) ===
  落库:    consumption_level='mid_high', suggested_amount_limit=5000.0  # <-- 合法路径不变
  可行性检查(item=500.0): risk=low, ratio=0.1, feasible=True
```

`_validate_llm_report()` 边界直测：

```
neg_limit(-500)    -> None   (拒绝)
str_limit("unknown")-> None  (拒绝)
cn_level("高")     -> None   (拒绝，非英文枚举)
nan_limit(NaN)     -> None   (拒绝)
huge_limit(99999999)-> None  (拒绝，超 1e6)
bad_stress(150)    -> None   (拒绝，超界)
ok_high(" HIGH ",12000,70) -> {'consumption_level':'high', ...}  (归一化放行)
```

既有单测：`python -m unittest tests.test_financial_analyzer -v`
→ `Ran 12 tests in 0.704s — OK`（含 `test_generate_report_llm_available` 合法 LLM 透传用例）。

## 约束遵守

- 只改 `services/financial_analyzer.py`；复现使用临时 SQLite 副本，未写生产库。
- 冻结区未碰；未跑全量 pytest（R4 验证轮统一跑）。
