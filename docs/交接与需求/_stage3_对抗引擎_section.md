
## [2026-10-27 03:05] 活：8.1#1 模拟对抗引擎（内核）真实实现 ✅

- 执行时间锚点：2026-10-27 02:55–03:08（本地 UTC+8）。纯标准库实现，单次端到端运行 287ms，未引 torch，未与训练进程抢 CPU。
- 需求来源：`LoveAI需求日志_融会贯通版.md` L515（8.1#1，原"仅登记未实现"）+ L516（8.1#2 未决口径）。以正文五步为准：建模→载入状态→挂动作集→对抗推演→输出四项。

### 新增文件（三件套：可运行代码 + 真实运行输出 + SHA1）
| 文件 | 说明 | SHA1 |
|---|---|---|
| `services\adversarial_engine.py` | 引擎内核：OpponentBelief(POMDP 非全知)/PreRegisteredCriterion(事前锁判据)/wilson_ci/AdversarialEngine 五步 | `5E56E5EB1302687E598AA3F1D0755F4AB93CBF76`（25360B） |
| `scripts\demo_adversarial_engine.py` | 端到端演示/验证脚本（回避型对手场景） | `F894268626ED15E23B195E5E391ECE38967F950C`（7018B） |
| `logs\adversarial_engine_demo_20261027.txt` | 真实运行日志（完整五步输出） | `4C01DF0434CE2D3C428275F38B4A7C60FE749DE5`（13960B） |

- 本次为纯新增，未修改任何既有 services 文件，无需 .bak。红线全部未触碰（weights_c_v4.bin / knowledge\ / boost_glide_planner.py / 训练进程）。

### 口径四字落实到代码结构（验收检查点）
- **对手非全知**：`OpponentBelief.update_from_observed_message(text)` 是信念更新唯一入口，只收她实际收到的消息文本；我方真实目标存在 `our_profile._internal_only`，从未进入信念更新参数。演示日志可见信念随观测消息逐轮迁移（熵 0.997→0.747→0.49）。
- **采样**：每候选 n=60 次独立采样（环境噪声：schedule_load 高斯扰动 + 7% 手机不在身边率），概率字段必填 samples/rate/ci95_low/ci95_high/calibration_status，N_MIN=40 硬下限防单点。
- **区间**：Wilson 95% CI。演示结果（确定性，连跑两次完全一致）：c1 轻邀 15/60=0.25 CI[0.158,0.372]；c2 共情先 24/60=0.40 CI[0.286,0.526]；c3 施压直球 17/60=0.283 CI[0.185,0.408]。
- **可证伪/判据**：`PreRegisteredCriterion` 在 rollout() 前注册锁死，推演后仅 `bookkeeping_after_rollout` 数 k/N，判据句"能验证的，才叫成功率"写进 `explain()` 输出。
- **主线硬闸**：复接 `decision_contract.GateResult`——c3 mainline_impact=-0.5 被硬闸否决（样本率虽不低但伤主线），最终 best=c2；vetoed 清单如实入账。
- **校准诚实**：calibration_status 恒为"先验·未校准（离线规则模拟，未接真实命中率回流）"，不宣称命中率。

### 复用组件清单（先精读接口再接，未重复造轮子）
- `services.twin_sim_pipeline.TwinSimPipeline` —— 她的离线反应模型（Y1..Y7 反应分布 + 确定性渲染），逐样本喂环境噪声做蒙特卡洛载体。
- `services.decision_contract.BeliefState / RelationState / GateResult` —— POMDP 信念结构、关系 P/M/A、主线硬闸（直接复用契约，未新造结构）。
- `services.direction_compass.DirectionCompass.evaluate` —— 方向输出（P后撤/P升温/P维稳 + verdict）。
- `services.strategy_advisor.StrategyAdvisor.analyze` —— 操作建议（推荐/禁忌技巧，回避型禁忌表命中"逼问/情感施压"）。
- `services.relation_metrics.message_sentiment` —— 她回复情感斜率→关系层 M 势头校准；亦喂对手信念似然。

### 未决口径记录（L516，如实标注，未假装已定）
- **实时同步颗粒度**：本实现采用「时间窗批量结算」——挂动作集后 N 个样本在同一观测窗内一次性结算。理由：样本之间不见面，天然支持"事后只记账"；避免每条消息触发一次重算。**待用户拍板（每条触发 vs 时间窗批量）**。
- **成功率呈现口径**：本实现默认 Wilson 95% CI + samples + 校准状态。**待用户拍板**（是否加更长程的校准指标如 Brier/ECE）。

### 顺带发现（登记不改既有行为）
- `twin_sim_pipeline._detect_scene` 场景判定按 invite→emotion→conflict 顺序，含"周末"的施压句会先命中 invite 场景再 boost Y1/Y2，导致 c3 样本率偏高——这正是离线先验未校准的局限，已通过 calibration_status 与主线硬闸双重兜底，未改动该既有启发式（避免影响其既有测试）。
