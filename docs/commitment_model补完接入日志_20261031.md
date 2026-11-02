# commitment_model（Rusbult 投资模型）补完接入日志

日期：2026-10-31
执行：主 agent 直接上手（子代理环境卡死后改为手动）

## 一、结论

`services/commitment_model.py`（546 行）**代码本身完整**，不是"半成品"——零 LLM、纯规则纯算术，
实现了 Rusbult 投资模型的 I_X（投资量）/O_Y（替代性）两个维度。真正的问题是**写好了没接上线**：
全工程没有任何业务流程调用它，所以上一轮排查把它误标成"半成品待产品决策"。

本次把它接入主分析编排器 `AnalysisOrchestrator.orchestrate()`，与已有的 `commitment_tracker`
（具体承诺兑现追踪）互补，不并入 affection_engine、不覆盖既有字段。

## 二、改动清单（最小侵入，5 处编辑）

文件：`services/analysis_orchestrator.py`

1. 顶部懒加载全局变量加 `_commitment_model = None`
2. `_lazy_import()` 追加 `from services import commitment_model as _cm`
3. 编排主流程 3f 步（commitment_tracker）之后新增 **3f.5 Rusbult 承诺结构层**：
   - 加载最近 100 条消息（复用 `_load_recent_messages`，字段 direction/content/created_at）
   - 字段映射：`created_at → ts`（commitment_model 的 `_ts_of` 认 ts/timestamp/...，不认 created_at）
   - satisfaction 从 `AffectionEngine(db).get_current(person_id)` + `get_total(scores)` 取
   - 取不到 satisfaction（无 db / engine 异常）降级为 None，不崩
   - 3 秒超时保护 + try/except，单模块失败不阻断主流程
4. 返回 dict 新增字段 `"commitment_structure"`（区别于已有 `"commitment"` = tracker）
5. 新增私有方法 `_run_commitment_structure(person_id, persona)`

## 三、分工（不重复）

| 模块 | 算什么 | 输出 |
|---|---|---|
| `commitment_tracker` | 离散事件流："某条具体承诺有没有兑现" | newly_broken / newly_deceived / fulfillment_rate |
| `commitment_model`（本次接入） | 关系结构性离开代价：I_X 投资量、O_Y 替代性、撤回冷淡、可预报性、COM 承诺链 | investment/alternatives/withdrawal/predictability/commitment |

## 四、输出结构

```
result["commitment_structure"] = {
  "investment":    {"self":{shared,disclosure,giving,index,n,reliable}, "partner":{...}, "totals":{...}},
  "alternatives":  {"self_side":..., "partner_side":..., "compare":..., "pressure":...},
  "withdrawal":    {"received_msgs":..., "short_replies":..., "perfunctory":..., "ratio":...},
  "predictability":{"window":..., "reply_lag_consistency":..., "note":...},
  "commitment":   {"satisfaction":.., "investment":.., "alternatives":..,
                    "com_raw":.., "com_100":.., "com_label":.., "missing":[...]},
  "engine": "commitment_model/zero-llm"
}
```

诚实边界（模块自带，不粉饰）：
- 词典法对反讽/玩梗/方言/缩写失效
- I_X/O_Y 绝对水平不可跨人比较，只有同一人跨时间变化有解释力
- n<50 时 reliable=False，数值只作通路自检
- satisfaction 缺失时 commitment 链返回 missing 列表，不强行合成 COM

## 五、测试

新增 `tests/test_commitment_model_integration.py`（5 个用例）：
1. orchestrate 返回 dict 含 commitment_structure 字段及六大键
2. modules_called 记录 commitment_model=ok
3. investment.self.index / alternatives.pressure 有值
4. 无 db 时不崩（降级）
5. satisfaction 取不到时 I_X/O_Y 仍算，不抛异常

全量 pytest：**2476 passed, 2 skipped, 0 failed**（基线 2471 + 新增 5，零回退）。
2 skipped 是 C 编译链路（本机无 gcc/clang/cl），与本次无关。

## 六、备份

`.bak_commitment_model补完接入_20261031/`：
- commitment_model.py（原件）
- commitment_model.py.bak
- analysis_orchestrator.py（改动前原件）

## 七、遗留

- affection_engine 的 18 维总分作为 satisfaction 输入；若该人物无 18 维记录（新联系人），
  satisfaction=None，COM 链不合成但 I_X/O_Y 独立照算——符合模块设计预期。
- 成长计划/记忆库/性格渐进探测 的代码层落地状态核查另线进行，见
  `docs/成长计划落地现状核查_20261031.md`。
