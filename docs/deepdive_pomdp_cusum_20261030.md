# POMDP 规划器 / CUSUM 欺骗检测 深度优化记录

- 日期：2026-10-30
- 范围（只动这两个文件）：
  - `services/boost_glide_planner.py`（POMDP 规划器）
  - `services/deception_detector.py`（欺骗检测 / CUSUM 变点）
- 备份：同目录 `.bak_20261030` 后缀（改前已备份，大小校验一致）
- 兼容性承诺：公开类名 / 方法签名 / 返回 dict 的 key 结构全部保持不变；
  所有改进项均通过**追加 config / 可选 kwarg（带安全默认值）**开启，
  缺省行为 = 旧行为，并行接线子代理不受影响。

---

## 一、boost_glide_planner.py — POMDP 深挖

### 1. 通读后定位的实际问题

| # | 问题 | 源码位置 |
|---|------|---------|
| 1 | 动作选择纯 argmax：所有候选静态 Q 相等时稳定 tie-break 到第一个候选，无任何探索，永远学不到谁最优 | `recommend()` 按 `q` 降序、无 UCB/信息增益权重 |
| 2 | `assign_credit()` 对同一 relevance 的早期/近期动作**均匀摊派**，没有按距结果的步数做时间衰减 | `assign_credit` 旧逻辑 |
| 3 | Q 值/期望价值**不随延迟证据更新**：延迟奖励回灌后没有任何内部状态承接，下一轮 Q 仍等于模型先验 | `_score_all` 旧逻辑 |
| 4 | `_credit_trace` 只增不减，长跑无限膨胀 | `__init__` 旧逻辑 |
| 5 | belief 归一化：实际已在 `_update_belief` 内归一化（`tot=sum; v/tot`），贝叶斯 likelihood 几何收敛正确，**不是问题** | `_update_belief` |

### 2. 改进点清单（均由 config 开启，默认值 = 旧行为）

1. **动作选择加 UCB 不确定性权重**：`ucb_c`（默认 0.0 = 旧纯 argmax）。
   Q 上叠加 `ucb_c * sqrt(ln(decide_t) / n_a)`，极少被试的动作探索奖金更高。
2. **延迟奖励 EWMA 回灌**：`learn_eta`（默认 0.0 = 不学习）。
   `assign_credit` 按归一化信用把延迟 delta 回灌进内部 `_arm_mean`（干净 EWMA：
   `arm_mean[a] <- (1-eta*c)*old + eta*c*delta`），`_score_all` 再把
   `eta * (arm_mean - 先验标量化奖励)` blend 进 Q——高置信/被反复验证的动作权重更大。
3. **assign_credit 时间衰减**：`credit_decay`（默认 1.0 = 不衰减 = 旧均匀摊派）。
   每早一步权重乘 `credit_decay ^ age`，近期动作拿更大信用。
4. **trace 截顶**：`trace_cap`（默认 0 = 不截 = 旧无限增长）。

### 3. Benchmark（scripts/bench_boost_glide_20261030.py，5 种子均值）

环境：240 步 episode，3 个候选臂真实期望 0.75/0.45/0.20（arm_a 最优），
收益延迟 10 步回灌，噪声 σ=0.15；候选顺序故意把最优臂放最后。

| 指标 | BEFORE（旧行为） | AFTER（learn_eta=0.35, ucb_c=0.8, credit_decay=0.92, trace_cap=400） |
|------|-----------------|----------------|
| 累计 regret | 132.00 ± 0.00 | **34.43 ± 2.22**（↓73.9%） |
| 最优动作被选中频率 | 0.0% | **63.1% ± 2.6%** |
| belief 收敛到真值(>0.95)步数 | 2 | 2（新旧共用同一贝叶斯更新器，已正确） |

---

## 二、deception_detector.py — CUSUM 深挖

### 1. 通读后定位的实际问题

| # | 问题 | 源码位置 |
|---|------|---------|
| 1 | CUSUM 漂移 drift=0.5、报警阈值 ±5.0 **全部写死在原始量纲**，不随 baseline 方差缩放 | 模块常量 `CUSUM_DRIFT/CUSUM_UPPER/CUSUM_LOWER` |
| 2 | baseline 是一次性静态均值/标准差，**不随时间漂移**——作息/工作周期引起的正常慢漂移会被固定 target 当成异常（假阳） | `build_baseline` 一次性统计 |
| 3 | 新基线/冷启动阶段没有最小样本门槛，早期噪声直接参与报警 | 原 CUSUM 调用链无 warmup |
| 4 | `limit_posterior_step` 只有限幅没有死区，基线附近的微小噪声让后验来回震荡 | 旧函数 |
| 5 | `evidence_independence_gate` 只数方向数，没有最小样本数门槛，"每个方向各凑 1 条"也能放行 | 旧函数 |

注：CUSUM 正负双侧数学对称（s_hi / s_lo 幅度一致），**不是问题**；
`cusum_update` 数学本身保持不动（自测断言依赖）。

### 2. 改进点清单

1. **新增 `AdaptiveBaseline` 类**（模块级，纯增量）：EWMA 均值 + Delta 法在线 EWMA 方差，
   `warmup` 预热门槛，`standardized(x)` 输出 z 值。
2. **`cusum_alarm` 加可选 `std` 参数**（默认 None = 旧固定阈值）：std>0 时阈值按
   `upper*std / lower*std` 标准化。
3. **`limit_posterior_step` 加可选 `deadband` 参数**（默认 0.0 = 旧仅限幅）：
   微调小于 deadband*std 时不移动，防震荡；返回 key 不变。
4. **`evidence_independence_gate` 加可选 `min_total` 参数**（默认 0 = 旧只看方向数）：
   原始信号总数不足时不放行；返回 key 不变。

### 3. Benchmark（scripts/bench_deception_cusum_20261030.py，5 种子均值）

环境：1000 步特征流；0..599 为正常段（N(0,1) + 步长 0.02 的慢随机游走漂移）；
第 600 步注入均值上移 +2.5σ 的欺骗变点。

| 指标 | BEFORE（固定 target=0 / drift=0.5 / 阈值±5.0 / 无预热） | AFTER（AdaptiveBaseline α=0.05, warmup=30, 标准化 z, k=0.5, h=5.0） |
|------|------|------|
| 正常段假阳次数 FP | 3.00 ± 1.67 | **0.00 ± 0.00** |
| 检出延迟（变点→报警，步数） | 1.8 ± 0.7 | 3.6 ± 1.4 |

说明：检出延迟略增（多约 2 步）是 warmup + EWMA 收敛的正常代价，换来的是
正常慢漂移下假阳从 3 次/种子降到 0。

---

## 三、自测结果

```
python services/loveai_gpt/python/_selftest_deception_detector_20261028.py
==== SELFTEST RESULT: PASS=5 FAIL=0 ====
```

5 项全过：analyze() 不再 NameError、data_sufficient=True、z-score 除零保护、
z 值数学正确、持续正漂移触发 up 报警（说明 CUSUM 原数学未被破坏）。

公开兼容性校验：`BoostGlidePlanner.recent_trace/assign_credit/decide/recommend`、
`DeceptionDetector` 全部公开方法、`cusum_update/cusum_alarm/individual_zscore/
HypothesisPool/limit_posterior_step/evidence_independence_gate` 等均导入可用；
新增参数全部带默认值，返回 dict key 结构零变化。
