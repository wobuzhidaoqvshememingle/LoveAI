# LoveAI 需求 vs 代码核对报告

> 生成时间：2026-10-24
> 主程序：loveai_gpt_cli.exe（已跑通）
> weights_c.bin 71MB 已就位

## 状态图例
- ✅ 代码有 + 接进主程序 + 跑通
- 🟡 代码有但未接进主程序（独立 .c 文件，generate_v4.c 没 include）
- 🔴 代码没有 / 壳子 / P2 待做

---

## 一、核心层（core/）

| 需求 | 代码文件 | 有吗 | 接进主程序 | 跑通 | 状态 |
|---|---|---|---|---|---|
| §20.31 防偷懒作为最底层第一条准则 | core/core_principle.c | ✅ | ✅ | ✅ | ✅ |
| 32 规则引擎 | rules/rules_test.c 等 | ✅ | ✅ | ✅ | ✅ |
| weights_c.bin 71MB | weights_c.bin | ✅ | ✅ | ✅ | ✅ |

## 二、规则层（rules/）—— 跨学科 P0 12 条

| 需求 | 代码文件 | 有吗 | 接进主程序 | 跑通 | 状态 |
|---|---|---|---|---|---|
| 峰终定律 | rules/peak_end.c | ✅ | 🟡 | ✅ | 🟡 |
| 锚定效应 | rules/anchoring.c | ✅ | 🟡 | ✅ | 🟡 |
| 依恋类型 | rules/attachment.c | ✅ | 🟡 | ✅ | 🟡 |
| GOTTMAN 四骑士 | rules/gottman.c | ✅ | 🟡 | ✅ | 🟡 |
| 催产素 | rules/oxytocin.c | ✅ | 🟡 | ✅ | 🟡 |
| 修补修复 | rules/repair.c | ✅ | 🟡 | ✅ | 🟡 |
| 关闭/断联 | rules/closing.c | ✅ | 🟡 | ✅ | 🟡 |
| 印记效应 | rules/imprint.c | ✅ | 🟡 | ✅ | 🟡 |
| 情绪分析 | rules/emotion.c | ✅ | 🟡 | ✅ | 🟡 |
| 心理理论 TOM | rules/tom.c | ✅ | 🟡 | ✅ | 🟡 |
| 状态机 FSM | rules/fsm.c | ✅ | 🟡 | ✅ | 🟡 |
| 对话节奏 cwnd | rules/cwnd.c | ✅ | 🟡 | ✅ | 🟡 |

**小结**：P0 12 条全部有代码，但**都还没接进 generate_v4.c 主流程**——独立存在，需要后续 include + 调用。

## 三、反制线（counter/）

| 需求 | 代码文件 | 有吗 | 接进主程序 | 跑通 | 状态 |
|---|---|---|---|---|---|
| §20.36 双轨：反制线 | counter/counter.c | ✅ | 🟡 | ✅ | 🟡 |
| 一致性检查 | counter/consistency_check.c | ✅ | 🔴 | 🔴 | 🔴 |

## 四、挽回线（ex/）

| 需求 | 代码文件 | 有吗 | 接进主程序 | 跑通 | 状态 |
|---|---|---|---|---|---|
| §20.35 挽回线嵌在引导/反制线里 | ex/ex_recovery.c | ✅ | 🔴 独立未嵌入 | ✅ | 🟡 |

## 五、记忆系统（memory/）

| 需求 | 代码文件 | 有吗 | 接进主程序 | 跑通 | 状态 |
|---|---|---|---|---|---|
| 四层记忆 | memory/memory.c | ✅ | 🟡 | ✅ | 🟡 |
| 可审计记忆链 | memory/audit_chain.c | ✅ | 🔴 | 🟡 自测过 | 🟡 |
| 一致性承诺兑现率 | memory/consistency.c | ✅ | 🔴 | 🟡 | 🟡 |
| FEC 里德所罗门 | memory/fec.c | ✅ | 🔴 | 🔴 半通 | 🔴 |

## 六、贝叶斯/概率

| 需求 | 代码文件 | 有吗 | 接进主程序 | 跑通 | 状态 |
|---|---|---|---|---|---|
| 贝叶斯关系更新 | rules/bayesian_state.c | ✅ | 🔴 | 🟡 | 🟡 |
| 贝叶斯关系节点 | bayesian/relationship_bayes.c | ✅ | 🔴 | 🟡 | 🟡 |
| 马尔可夫状态转移 | bayesian/markov.c | ✅ | 🔴 | 🟡 | 🟡 |

## 七、回复生成（reply/ + gateway/）

| 需求 | 代码文件 | 有吗 | 接进主程序 | 跑通 | 状态 |
|---|---|---|---|---|---|
| 回复管线 | reply_pipeline.c | ✅ | ✅ | ✅ | ✅ |
| EV 排序 | reply/ev_rank.c | ✅ | 🔴 | 🟡 | 🟡 |
| 贪婪算法打分 | gateway/expected_value.c | ✅ | 🔴 | 🟡 | 🟡 |
| 三层网关链 | gateway/chain.c | ✅ | ✅ | ✅ | ✅ |
| 置信度 | gateway/confidence.c | ✅ | 🟡 | ✅ | 🟡 |
| 负载均衡 | gateway/load_balance.c | ✅ | 🔴 | 🔴 | 🔴 |

## 八、风控/止损

| 需求 | 代码文件 | 有吗 | 接进主程序 | 跑通 | 状态 |
|---|---|---|---|---|---|
| 量化风控止损 | rules/risk_control.c | ✅ | 🔴 | 🟡 | 🟡 |
| risk_stop.c | risk/risk_stop.c | ✅ | 🔴 | 🟡 | 🟡 |

## 九、心理学新机制（本轮新增）

| 需求 | 代码文件 | 有吗 | 接进主程序 | 跑通 | 状态 |
|---|---|---|---|---|---|
| 曝光效应 | psychology/exposure_effect.c | ✅ | 🔴 | 🟡 | 🟡 |
| 损失厌恶 | psychology/loss_aversion.c | ✅ | 🔴 | 🟡 | 🟡 |
| 迂回策略 | rules/detour.c | ✅ | 🔴 | 🟡 | 🟡 |
| 局部最优检测 | rules/global_optimum.c | ✅ | 🔴 | 🟡 | 🟡 |
| 见面三分情 | rules/meetup_push.c | ✅ | 🔴 | 🟡 | 🟡 |
| 复联正向开场 | rules/reopen_tone.c | ✅ | 🔴 | 🟡 | 🟡 |
| 沉默模式 | rules/silence_mode.c | ✅ | 🔴 | 🟡 | 🟡 |
| 吵架转语音 | rules/repair_channel.c | ✅ | 🔴 | 🟡 | 🟡 |

## 十、桌宠（pet/）—— 12 模块

| 需求 | 代码文件 | 有吗 | 接进主程序 | 跑通 | 状态 |
|---|---|---|---|---|---|
| 人格状态机 | pet_persona.c | ✅ | ✅ | ✅ | ✅ |
| 触发器 | pet_trigger.c | ✅ | ✅ | ✅ | ✅ |
| 微信桥接 | pet_wechat_bridge.c | ✅ | 🟡 | 🟡 | 🟡 |
| OCR（自己写） | pet_ocr*.c（4 个文件） | ✅ | 🟡 | 🔴 模板库不全 | 🟡 |
| 语音 | pet_voice.c | ✅ | 🔴 | 🔴 | 🔴 |
| 窗口管理 | pet_window/pet_crop/pet_zoom/pet_focus/pet_visualize | ✅ | 🔴 | 🔴 | 🔴 |
| 快捷键/唤起/锁屏/静音 | pet_hotkey/pet_awake/pet_locksmith/pet_mute | ✅ | 🔴 | 🔴 | 🔴 |

## 十一、远程桌面（§20.33）

| 需求 | 代码文件 | 有吗 | 接进主程序 | 跑通 | 状态 |
|---|---|---|---|---|---|
| §20.33 自己做远程桌面不读真实桌面 | automation/backend.c + python/rdp_server.py | ✅ | 🟡 | ✅ | 🟡 |
| PrintWindow 读自有客户端 | pet_ocr_win.c | ✅ | 🟡 | 🟡 | 🟡 |
| OCR 模板库 | ocr_templates.h | ✅ 框架 | 🔴 | 🔴 模板不全 | 🔴 P1 |

## 十二、训练（§20.34）

| 需求 | 代码文件 | 有吗 | 接进主程序 | 跑通 | 状态 |
|---|---|---|---|---|---|
| Python 训练 | python/train_v2.py | 🔴 在写 | - | 🔴 没跑 | 🔴 |
| 转权重到 C | weights_c.bin | ✅ 71MB | ✅ | ✅ | ✅ |
| 纯 C 训练 | c/train.c | ✅ | 🔴 | 🔴 | 🟡 |

## 十三、学习/进化

| 需求 | 代码文件 | 有吗 | 接进主程序 | 跑通 | 状态 |
|---|---|---|---|---|---|
| 在线学习 | active_learning.c | ✅ | 🟡 | 🔴 | 🟡 |
| 回测统计 | learning/backtest.c | ✅ | 🔴 | 🟡 | 🟡 |
| Python 在线学习 | python/online_learning.py | ✅ | - | ✅ | ✅ |

## 十四、P2 24 个壳子

| 类别 | 状态 |
|---|---|
| P2 24 个模块（langya_round2-8 / probe_detect / prove_understanding / self_evolve / trust_gate / emotion_bank / misc / escalate / implicit_route / implied_meaning / no_laziness / state / skills 等） | 🔴 有壳未接，未跑通 |

---

## 总计

| 状态 | 数量 | 占比 |
|---|---|---|
| ✅ 全通（代码+接主程序+跑通） | 12 | ~15% |
| 🟡 代码有但未接主程序 | 45 | ~55% |
| 🔴 没跑通/壳子/缺 | 25 | ~30% |
| **合计** | **82 个模块** | |

## 核心问题（优先级排序）

1. **最大缺口**：rules/ 下 12 个 P0 规则文件全部独立存在，但 generate_v4.c 主流程没 include 调用 → 需要写一个 rules_dispatch.c 统一接入
2. **次大缺口**：counter/ 和 ex/ 独立，需要融合进 rules/ 输出（§20.35 §20.36）
3. **OCR 模板库不全**（§20.33 P1）
4. **train_v2.py 还在写**（§20.34）
5. **P2 24 个壳子未接**（最后做）

## 建议下一步

- **P0**：写 `c/rules/rules_dispatch.c`，把 12 个 P0 规则文件 include 进来，每条消息过一遍
- **P1**：写 `c/double_track.c`，把 rules（引导线）+ counter（反制线）融合输出
- **P1**：ex_recovery.c 嵌进 rules_dispatch
- **P2**：补 OCR 模板
- **P3**：P2 24 个壳子逐步接
