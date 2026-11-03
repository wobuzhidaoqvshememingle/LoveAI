# R6 修复：financial_reports 残留（#4 stress_index 列/JSON 不一致 P2、#7 summary 类型不统一 P3）

- 日期：2026-11-03
- 范围：仅 `data/loveai.db` 的 `financial_reports.report_json`；聊天行不动；短事务 + busy_timeout。

## 一、勘察

- id=63（wx_m380546542）/ id=65（wx_a332412901）：列 `stress_index=88`(int) vs report_json 内嵌 `88.53`(float)。
  - 口径：`_save_report()`（financial_analyzer.py:760）写列用 `int(stress_index)`，故列存 int 是设计口径；prompt 约定 stress_index 为「0-100 整数」。R5 迁移未触碰 stress_index。
  - 下游 `get_latest_report()` 用 report_json 覆盖列，故原本实际读到 88.53。
  - 最小修（列与 JSON 一致）：把 report_json 的 stress_index 对齐列值 88（int）。
- id=6（prod_demo）/ id=61（wx_Lee512769）：report_json `summary=0`(int)，其余 73 行均为字符串。按任务要求统一为字符串 `"0"`。
- 注：financial_reports 表无 summary 列，summary 仅存于 report_json。

## 二、备份与校验和

- 备份：`data/loveai.db.bak_20261103_r6_financial_residual`
- DB 改前 SHA256：`52DD2006721448C7E2B068FBF7DDB968B2AD051A3434A469FAC9F0C70B2AFFD0`（= R5 改后值）
- 备份 SHA256：`52DD2006721448C7E2B068FBF7DDB968B2AD051A3434A469FAC9F0C70B2AFFD0`（与改前一致）

## 三、迁移（work_logs/_r6_migrate.py，BEGIN…COMMIT，异常 ROLLBACK）

仅 UPDATE report_json，逐行解析 JSON、改键、回写：

```
id=63 stress_index json 88.53 -> 88
id=65 stress_index json 88.53 -> 88
id=61 summary 0(int) -> '0'
id=6  summary 0(int) -> '0'
```

## 四、验证证据

```
1) id=63/65 列 vs JSON stress_index:
   id=63 col=88 json=88 match=True
   id=65 col=88 json=88 match=True
2) summary 非字符串行数: 0
3) financial limit<=0 残留: 0
4) chat_messages: 24489（红线未破）
5) PRAGMA integrity_check: ok
```

- DB 改后 SHA256：`CA3BC3D7C3F8B161A95D32AFC1105FA28FC304DE3D97C606176C2B6D632B4917`

## 五、约束遵守

- 只动 financial_reports.report_json；列值与其它表零改动；chat_messages 24489 行前后一致。
- 短事务 + busy_timeout=5000，异常即 ROLLBACK。
