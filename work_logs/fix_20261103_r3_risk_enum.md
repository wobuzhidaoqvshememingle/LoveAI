# R3 修复记录：deception_detector risk_level「未知」→「观察」枚举对齐

- 日期：2026-11-03（第 4 轮清单）
- 唯一改动文件：`services/deception_detector.py`
- 工程根：`F:\LoveAI_Portable\LoveAI-v2`
- 背景：R2 已勘察出本文件顶层 risk_level 产出 `低/中/高/极高/未知`，而
  `services/data_pool.py:42` 的 `deception_risk` 枚举为 `["低","中","高","观察"]`。
  本轮按清单只把产出值「未知」改为枚举内值「观察」（嵌套英文
  unwarranted_attention 的 low/medium/high/critical 不动；「极高」本轮不在清单内，不动）。

## 1. 改动点（仅 deception_detector.py）

| 行号 | 位置 | 改动 |
|---|---|---|
| :740 | `assess_risk` 数据不足返回 | `"risk_level": "未知"` → `"观察"` |
| :1265 | `analyze` 空消息返回 | `"risk_level": "未知"` → `"观察"` |
| :1297 | `analyze` baseline 不可用返回 | `"risk_level": "未知"` → `"观察"` |
| :1381 | `analyze` 成功返回兜底 | `risk.get("risk_level", "未知")` → `risk.get("risk_level", "观察")` |

四处均伴随 `data_sufficient=False`（或成功路径下的防御兜底），语义为「数据不足/无法评估」，
与 data_pool 枚举内的「观察」含义一致。

## 2. 下游「未知」特判排查结论（grep 全量 services/app，排除归档）

下游**没有任何 `== "未知"` 或 `in (..., "未知")` 的分支判断**；凡涉及 deception risk_level
的地方全部是 `.get("risk_level", "未知")` 的**默认值兜底**：

- `services/digital_twin.py:918-928`：先 `if not risk.get("data_sufficient", False): return "（暂无）"`
  提前返回；第 922 行 actionable 分支 `if level in ("中","高","极高")`。「观察」不在其中，
  与原「未知」一样落入 `return "（暂无）"`，行为等价。
- `services/strategy_advisor.py:1050-1071`：先 `if not risk.get("data_sufficient", False): return [],[],""`
  提前返回；其后分支 `level == "低"/"中"/"高"/"极高"`。「观察」与原「未知」一样走默认兜底，行为等价。
- `services/task_engine.py:678-698`：先按 data_sufficient 提前返回；其后按 `score_num < 60` 门控，
  不看 level 字符串。「观察」伴随 score=0 → 提前返回，行为等价。
- `services/persona_analyzer.py:843` 等：`_dr.get("risk_level","未知")` 为默认兜底；且
  :855-867 校准会把落 `deception_risk` 的值改写为 `观察/正常`，不依赖本文件产出的「未知」。
- `services/analysis_orchestrator.py:405/1252`：门控 `in ("高","极高")`，与「观察/未知」无关。

结论：改成「观察」后，data_sufficient=False 路径仍在下游提前返回；actionable 路径只认
低/中/高/极高，「观察」与原「未知」等价地走默认/不介入分支。**安全，无回归。**

## 3. 备份与 SHA256

- 代码备份：`services/deception_detector.py.bak_20261103_r3_enum`
- 修改前 SHA256（= R2 后状态）：`2DA4B3200998E19BCC856272A69E044A7720629E151E9F2B5201948006F0567E`
- 备份 SHA256（与修改前一致，校验通过）：同上
- 修改后 SHA256：`1747586CA31F9ED0FB4EA3D063DF521E6FDD2D4D1F49BA80D203DC708A286E9D`

## 4. 验证

- grep 残留：本文件 `未知` 命中 **0** 处（其余「观察」均为注释/文案，非 risk_level 产出）。
- `py_compile services/deception_detector.py` → **OK**。
- `pytest tests/test_deception_detector.py -q` → **19 passed in 1.75s**。
- 未跑全量 pytest、未跑 GUI、未写主库。

## 5. 交付清单

- 改动文件：`services/deception_detector.py`（4 处 risk_level 「未知」→「观察」）
- 代码备份：`services/deception_detector.py.bak_20261103_r3_enum`
- 本记录：`work_logs/fix_20261103_r3_risk_enum.md`
