# 三核心算法深度优化报告：方向罗盘 / 对抗引擎 / 策略推荐器 v3

日期：2026-10-30
范围（只动这 3 个文件，已备份为 `*.bak_20261030`）：
- `services/direction_compass.py`
- `services/adversarial_engine.py`
- `services/strategy_recommender.py`

公开签名与返回 dict 结构全部保持兼容（`evaluate/diagnose_stuck_point`、`PreRegisteredCriterion(judge/explain)`、`OpponentBelief(update_*/snapshot/wilson_ci)`、`AdversarialEngine(model/load_state/attach_actions/register_criterion/rollout/report)`、`StrategyRecommender(diagnose_intent/recommend)`、`get_strategy_recommender()`）。

---

## 一、各模块改进点清单

### 1. direction_compass.py（3 项）
| # | 旧问题 | 改法 |
|---|---|---|
| D1 | 缺失维度直接剔除，`alignment_score = Σpresent/n`，证据少时均值方差大、单维扰动拽走 1/n | 经验贝叶斯收缩：`shrunk = (Σw·x + 0.5·K)/(Σw + K)`，K=2；证据越少越向中性先验 0.5 收缩 |
| D2 | 低置信证据与高置信证据平权 | 读 `snapshot.metric_confidence`（可缺省），权重 `w = 0.5+0.5·conf`，低置信维度权重减半；缺省 = 1，行为不变 |
| D3 | `_backward_gaps` 凡 v<0.5 全列，0.49 微差也进名单 | 加最小显著性门槛 0.08（v≤0.42 才上榜），新增 `gap_size` 键（附加键，原有键不动） |

注：`diagnose_stuck_point` 本体委托 `services/aita_diagnosis.py`（不在本次允许改动的 3 文件内），其分类阈值属该模块，本次未动。

### 2. adversarial_engine.py（4 项）
| # | 旧问题 | 改法 |
|---|---|---|
| A1 | rollout 60 样本全随机，3D 环境空间（load×device×elapsed）扎堆留空 | 拉丁超立方(LHS)分层采样：load 按 n 个分位等分位、elapsed 5 桶每桶 n/5 个、device 固定 7% 离群档；确定性可复现；结果新增 `env_points`（全量环境点）与 `sampling_scheme="lhs_stratified"` 附加键 |
| A2 | `OpponentBelief` 只进不退，旧消息后验与新消息同权 | 每次更新前先向均匀先验收缩 `forgetting=0.10`，旧证据自然褪色 |
| A3 | 判据只防"过度进攻/跳脱"，不防"过度后撤" | `PreRegisteredCriterion` 新增 `forbid_over_retreat` 字段（silent/delay 判失败）；新增 2 条模块级预设 `CRITERION_WARM_NO_RETREAT`、`CRITERION_RECIPROCAL_ENGAGEMENT` |
| A4 | `wilson_ci` 小样本点估计仍被噪声拽偏 | 附加 Beta(2,2) 收缩点 `rate_shrunk=(k+2)/(n+4)` 与 `small_sample` 标记；既有 rate/ci95_low/ci95_high 键不动 |

### 3. strategy_recommender.py（5 项）
| # | 旧问题 | 改法 |
|---|---|---|
| R1 | `diagnose_intent` 关键词 if-return 链，"我好想你"被判普通聊天 | 多特征打分：情绪词/依恋词/陪伴词/分享词/问号/回复长度/感叹号强度累计，argmax 胜出；新增"求关注"意图（想念/依恋）；返回键不变 |
| R2 | 方向概率平局时 `≥` 永远落 warm 分支，中性方向也硬推 push | 要领先幅度 >0.03 才算"明确方向"，平局不加权 |
| R3 | `current_state.emotion` 只透传不打分 | 真消费：sad→镜像/真诚加分、欲擒故纵减分；happy→推进/推拉加分；cold→稳妥加分 |
| R4 | `personality_type` 只过闸不导分；`deception_risk` 完全被忽略 | avoidant→稳妥/镜像加分、推拉减分；anxious→稳妥/真诚加分、推拉减分；高欺骗→神秘/推拉/欲擒故纵减分、真诚/镜像加分 |
| R5 | 闸门阈值写死 north_star<0.2；top3 可能全是同类招 | 高欺骗时冒进阈值收紧到 0.4、且禁神秘/欲擒故纵；top3 按能量类（warm/comfort/stable）去重，每类先取最高分 |

---

## 二、Benchmark 前后数字（30 合成场景，真实跑出来的）

脚本：`scripts/bench_compass_adv_rec_20261030.py`
结果 JSON：`docs/bench_compass_adv_rec_20261030_result.json`（before 快照：`docs/bench_before_20261030.json`）

| 指标 | Before | After | 变化 |
|---|---|---|---|
| 推荐器 top1 方向一致率（30 场景） | **0.5333**（16/30） | **0.7333**（22/30） | **+0.20（+6 个场景，相对 +37.5%）** |
| 对抗 rollout 环境空间覆盖率（60 格 3D 网格） | 0.30（纯随机） | **0.3833（LHS 分层）** | **+0.083（相对 +28%）**，scheme=`lhs_stratified` |
| 罗盘对齐分对单维 ±0.05 扰动斜率 | 0.16 | **0.13** | **-0.03（-19%，更稳）** |
| 小扰动下 aligned 翻转次数 | 0/6 | 0/6 | 持平（都不翻转） |

说明：
- 一致率提升的主要来源：① "我好想你"从"普通聊天"修正为"求关注"→推进；② "好累/好难过"从误导向后撤改为镜像共情；③ 高欺骗不再推神秘/欲擒故纵；④ 方向平局不再硬推。
- 覆盖率提升来自 LHS：elapsed 每桶固定 12 个、load 全分位铺开，纯随机 60 样本只有 18/60 格命中，LHS 达 23/60 格。
- 剩余 8 个未命中场景多为 legacy gap 块（north_star 0.5→intimacy）的旧有倾向与"真诚型"在评测映射里归 warm 的边界，非本次回归。

---

## 三、真跑测试结果

| 命令 | 结果 |
|---|---|
| `python test_strategy_recommender_v3.py` | EXIT=0，打印"全部通过 ✅" |
| `python services\loveai_gpt\python\_selftest_direction_compass_20261028.py` | EXIT=0，**PASS=4 FAIL=0** |
| `python scripts\bench_compass_adv_rec_20261030.py` | EXIT=0，数字见上表 |

Python：`F:\LoveAI_Portable\LoveAI-v2\.venv\Scripts\python.exe`（3.14.7），纯标准库，无新增依赖。
