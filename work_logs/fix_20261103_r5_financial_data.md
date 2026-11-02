# R5 修复：financial_reports 存量脏数据清洗（W6-1 P1）+ 单测补充（W6-2a P2）

- 日期：2026-11-03
- 所有权范围：`data/loveai.db` 的 `financial_reports` 表数据、`tests/test_financial_analyzer.py`、`services/financial_analyzer.py`（R4 已修，本轮未再改代码逻辑）
- 红线：`chat_messages` 全程未动（修复前后 24489 行一致）；冻结区未碰。

## 一、勘察结论

- 表结构：`financial_reports(id PK, person_id, income_estimate, disposable_income, consumption_level TEXT DEFAULT 'mid', large_purchase_capacity, stress_index INTEGER DEFAULT 50, suggested_amount_limit REAL DEFAULT 0, raw_signals, report_json, created_at)`。person_id 无 UNIQUE，最新行 = `ORDER BY created_at DESC, id DESC LIMIT 1`。
- 规模：75 行 / 48 人。
- 下游消费点：`medal_service` / `stats_service` 仅 `COUNT(*)`，不读枚举/limit 值；唯一读值下游是 `financial_analyzer`：
  - `get_latest_report()`（:405-422）先读列、再 `report.update(json.loads(report_json))` **用 report_json 覆盖列值** —— 迁移必须同时改列与 report_json。
  - `check_demand_feasibility()`（:244-246）`limit<=0 → ratio=inf → 恒判 dangerous`。
- 脏数据盘点：
  - `suggested_amount_limit<=0`：整表 13 行（其中 4 个 person 的**最新行**为 0）。
  - `consumption_level` 非标准枚举：整表 34 行 —— '中'×18、'无'×11、'中高'×2、'unknown'×2、'低'×1。
- 枚举映射决策（勘察后定）：
  - `中→mid`、`中高→mid_high`、`低→low`、`高→high`。
  - `无→mid`、`unknown→mid`：二者均表"无信息"，与 `_estimate_from_signals([])` 无信号时产出的默认 `mid` 语义一致。
- limit=0 重算：13 个 limit=0 行的 `raw_signals` 全为空 → 调用 `_estimate_from_signals([])` 重算 = `6765.0`（代码无信号默认值，生产已有 5 行使用该值）。

## 二、修复前 TDD 证据（模拟下游，只读）

```
== 4 个原坏 person 最新行，对 500 元礼物的判定 ==
  person_4308df538e92   level='无'       limit=0.0   ratio=inf -> dangerous
  wx_Lee512769          level='无'       limit=0.0   ratio=inf -> dangerous
  wx_YONG692282836      level='low'      limit=0.0   ratio=inf -> dangerous
  wx_nimapi766492069    level='unknown'  limit=0.0   ratio=inf -> dangerous
```

## 三、备份与校验和

| 对象 | 路径 | SHA256 |
|---|---|---|
| DB 改前 | `data/loveai.db` | `C9C00CBA271D65856CA1BE7C12D6AEA67C85E543270CB71DE98D85BAEB21DF95` |
| DB 备份 | `data/loveai.db.bak_20261103_r5_financial_data` | `C9C00CBA271D65856CA1BE7C12D6AEA67C85E543270CB71DE98D85BAEB21DF95`（与改前一致） |
| 测试改前 | `tests/test_financial_analyzer.py` | `8BC010145EB346835508F8FECDFDFF926A1C7E4C56AE0B83DDC000A73004F20D` |
| 测试备份 | `tests/test_financial_analyzer.py.bak_20261103_r5` | 同上 |

## 四、迁移语句（work_logs/_r5_migrate.py，短事务 + busy_timeout=5000）

逻辑（逐行，BEGIN…COMMIT，异常 ROLLBACK）：
1. 选中 `suggested_amount_limit<=0 OR consumption_level NOT IN (low,mid,mid_high,high)` 的行。
2. `consumption_level` 按 LEVEL_MAP 映射为标准枚举；映射后若仍非法即抛错回滚。
3. `suggested_amount_limit<=0` 时，用 `_estimate_from_signals(json.loads(raw_signals or []))["suggested_amount_limit"]` 重算（空信号→6765）。
4. 重建 `report_json`（dict），写入新的 `consumption_level` 与 `suggested_amount_limit`。
5. `UPDATE financial_reports SET consumption_level=?, suggested_amount_limit=?, report_json=? WHERE id=?`。

执行结果：`MIGRATION_OK rows_touched=37 level_fixed=34 limit_fixed=13`。

## 五、修复后验证证据

```
1) limit<=0 残留: 0
2) consumption_level 分布: mid=41, low=32, mid_high=2（合计75），非标准 distinct=[]
3) report_json 内残留: level 非标准=0 行, limit<=0=0 行
4) 4 个原坏 person 最新行 + 500 元礼物:
   person_4308df538e92   level='mid'  limit=6765.0  ratio=0.074 -> low
   wx_Lee512769          level='mid'  limit=6765.0  ratio=0.074 -> low
   wx_YONG692282836      level='low'  limit=6765.0  ratio=0.074 -> low
   wx_nimapi766492069    level='mid'  limit=6765.0  ratio=0.074 -> low
5) chat_messages: 24489（与修复前一致，红线未破）
6) PRAGMA integrity_check: ok
```

| 对象 | 改后 SHA256 |
|---|---|
| DB | `52DD2006721448C7E2B068FBF7DDB968B2AD051A3434A469FAC9F0C70B2AFFD0` |
| 测试文件 | `02F53C57E6DDB4ECA81A291B4FC5CAC05F9B9A0EFFF46755F54052D5424A713E` |

## 六、W6-2a 单测补充

`tests/test_financial_analyzer.py` 新增 2 个用例：
- `test_validate_llm_report_invalid_falls_back`：unknown/0、-100、NaN、1e9、中文'中'/'低' → 均 `assertIsNone`（触发兜底）；合法 `" HIGH "` → 归一化为 `high` 放行。
- `test_generate_report_bad_llm_falls_back_with_floor`：LLM 返回 unknown/0 时 generate_report 回退兜底，`limit>0`，对 500 元礼物不再 dangerous。

运行：`python -m unittest tests.test_financial_analyzer -v` → `Ran 14 tests in 0.748s — OK`（12 原有 + 2 新增）。

## 七、约束遵守

- 仅写 `financial_reports`；`chat_messages` 等其它表零改动（24489 行前后一致）。
- 短事务 + `PRAGMA busy_timeout=5000`，异常即 ROLLBACK。
- 未跑全量 pytest（R 验证轮统一跑）；冻结区未碰。
