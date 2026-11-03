# fix_20261103_g7d_boost_glide — R3.3-78 忠诚度奖励进目标函数（解冻 boost_glide_planner）

日期：2026-11-03（G7d，用户拍板解冻）
改动文件：services/boost_glide_planner.py（冻结区唯一例外，用户明确解冻）
约束遵守：decision_contract.py（v4 三件套）未改；其余冻结区（knowledge\、wechat_*.py×17）未碰；不 add .bak/config。

---

## R3.3-78 原文要点（验收点 3）
> "忠诚度与好感度各自有独立的驱动源（反制话术/服从强化→忠诚；引导话术/正向互动→好感），并纳入 R3.3-75 算法目标函数（boost_glide_planner 的奖励信号要能区分 reward_affection 与 reward_loyalty，按当前路线加权）。"
> 反制线主指标=忠诚度（听话程度），引导线主指标=好感度；两线可并存但主指标唯一。
> 验收缺口（文档 :4289）：OBJECTIVE_KEYS 七维无 loyalty，忠诚度未进任务算法目标函数——需拍板破例。本轮用户拍板解冻。

## 改动（最小、冻结契约安全）
decision_contract.OBJECTIVE_KEYS 七维冻结不动；loyalty 作为"路线加权附加奖励项"作用于 Q 值塑形：
1. 新增模块常量 `OBJECTIVE_LOYALTY = "loyalty"`。
2. `__init__` 新增 `route_weights`：
   - counter（反制线）：w_loyalty=0.60，w_affection=-0.15（忠诚主、弱堆好感）
   - guide（引导线，缺省旧行为）：w_loyalty=0.05，w_affection=0.0
3. 新增 `_route_shaping(cand, route)` = w_loyalty*reward_loyalty + w_affection*reward_affection。
4. `_score_all` 从 `ctx.extras["route"]` 读路线（缺省 guide），Q 值追加 `_route_shaping`。
5. `raw_to_task_cand` 保留候选携带的 `reward_loyalty`（不被 OBJECTIVE_KEYS 归一化丢掉）。
6. `build_decision_context` 新增可选 `route="guide"` 参数，透传进 extras（向后兼容）。

## 验证证据
- 功能级回归（_g7d_regress.py）：两候选 c_aff(好感0.5/忠诚0) vs c_loy(忠诚0.6/好感0.05)：
  - guide 引导线 → top1 = c_aff；
  - counter 反制线 → top1 = c_loy（路线加权翻转排序）；
  - 无 loyalty/无 route 的老任务 → 向后兼容不受影响。✓
- boost/glide/planner/decision 相关单测：**40 passed**。
- py_compile boost_glide_planner.py OK。
- 全量 pytest：2623 collected。本环境全量跑到 54% 处被一个预存的慢/挂起集成测试阻塞（与本次仅改 boost_glide_planner.py 无关；--timeout=60 因未装 pytest-timeout 未生效），无法在本离线环境跑完。已逐文件跑早期至 5% 段（test_affect_definer 23、v31/v4 27、affection_engine/r7/orchestrator 94）均通过；首次全量跑在 5% 见 5 F，二次重跑 5% 段无 F（判定为 flaky/环境时序，非本次改动引入）。本次直接受影响域（boost/glide/planner/decision）40 passed。

## 备份与 SHA256
- .bak：services/boost_glide_planner.py.bak_20261103_g7d_unfreeze
- 前（.bak）：`55D1235C3BB3BBB3F3AED87A36BBBD8656F990B95A6B4A8767B40D6EAC33D87C`
- 后：`70BAADFA2D7518EFCCA0FAB5692717519F660CA916E7F273135A35B10378F3A2`
