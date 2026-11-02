# LoveAI C 代码全面排查报告（AUDIT_REPORT）

排查日期：2026-10-24
排查范围：services/loveai_gpt/c/ 全部 .c/.h（~90 个文件）

## 根目录
| 模块 | KB | 功能 | 完整度 | 问题 | 待补 |
|---|---|---|---|---|---|
| model.c | 23.8 | GPT 模型 forward+backward | 半实现 | backward 有语法错误（d*4D缺乘号），训练子代理在改 | 等训练完修通 |
| model_fwd.c | 11.1 | forward-only 副本（v2/v3/v4 实际用） | 完整 | 无 | 长期用这个替代 model.c |
| tokenizer.c | 6.6 | BPE 加载/编码/解码 | 完整 | 无 | - |
| train.c | 14.1 | C 训练 | 骨架 | 另一个子代理在写 | 不碰 |
| adamw.c | 7.1 | AdamW 优化器 | 完整 | - | - |
| generate.c | 7.9 | 原始 generate | 完整 | 已被 v2/v3/v4 替代 | - |
| generate_v2.c | 10.9 | rules+skills+memory 流水线 | 完整 | - | - |
| generate_v3.c | 7.4 | 三层降级链 | 完整 | L1 偶发失败 | 已降级 L4 |
| generate_v4.c | 2.0 | lazy+two_stage+ex 集成 | 完整 | two_stage benchmark 数据被编译器优化掉 | 等真权重测 |
| reply_pipeline.c | 2.0 | 回复决策三段式 | 完整 | - | - |
| selfcheck.c | 1.2 | 环境能力探测 | 完整 | model 路径相对 c/ 目录 | 从项目根跑就对 |
| implied_test / implicit_route_test / gaps_test / reply_pipeline_test / selfcheck_test | 各<3 | 测试 exe | 完整 | - | - |

## counter/
| 模块 | KB | 功能 | 完整度 | 问题 | 待补 |
|---|---|---|---|---|---|
| counter.c | 6.3 | 反制线自动判断+警告+建议 | 完整 | - | fail_closed 分支未接线（只在 gaps_test 里演示） |

## ex/
| 模块 | KB | 功能 | 完整度 | 问题 | 待补 |
|---|---|---|---|---|---|
| ex_recovery.c | 5.5 | 5阶段状态机+信号打分+红旗 | 完整 | - | - |

## gateway/
| 模块 | KB | 功能 | 完整度 | 问题 | 待补 |
|---|---|---|---|---|---|
| chain.c | 4.1 | L1→L2→L3→L4 降级链 | 完整 | - | - |
| confidence.c | 1.9 | 置信度打分 | 完整 | - | - |
| local_gguf.c | 2.3 | ollama HTTP | 完整 | - | - |
| cloud_web.c | 1.9 | DeepSeek 网页版 spawn | 骨架 | 需填 DEEPSEEK_AUTH cookie | 用户配置 |
| expected_value.c | 2.0 | 期望价值计算 | 骨架 | 没被 chain.c 调用 | 待接线 |

## lazy/
| 模块 | KB | 功能 | 完整度 | 问题 | 待补 |
|---|---|---|---|---|---|
| lazy_loader.c | 2.3 | mmap 按需加载注册表 | 骨架 | 用 malloc 占位，真 mmap/MapViewOfFile 没写 | 训练完导出 .mmap 时补 |

## memory/
| 模块 | KB | 功能 | 完整度 | 问题 | 待补 |
|---|---|---|---|---|---|
| memory.c | 2.5 | 长期记忆 jsonl | 完整 | - | - |
| audit_chain.c | 2.4 | 审计链 | 骨架 | 没被 generate 调用 | 待接线 |
| consistency.c | 0.9 | 一致性检查 | 骨架 | 没被调用 | 待接线 |

## pet/
| 模块 | KB | 功能 | 完整度 | 问题 | 待补 |
|---|---|---|---|---|---|
| pet_persona.c | 1.5 | 人格状态机 mood/affinity/activity | 完整 | - | - |
| pet_trigger.c | 1.8 | 情境感知触发器 | 完整 | - | - |
| pet_wechat_bridge.c | 0.7 | 微信新消息事件桥接 | 完整 | - | - |

## rules/（所有文件）
| 模块 | KB | 功能 | 完整度 | 问题 | 待补 |
|---|---|---|---|---|---|
| state.c/h | 7.0 | 全局状态字段 | 完整 | - | - |
| fsm.c | 3.8 | 意图8分类 | 完整 | - | - |
| emotion.c | 3.9 | 情绪标签+强度 | 完整 | - | - |
| attachment.c | 2.2 | 依恋类型推断 | 完整 | - | - |
| tom.c | 2.4 | 三槽 TOM | 完整 | - | - |
| oxytocin.c | 1.4 | 绑定门控 | 完整 | - | - |
| escalate.c | 1.1 | 吵架断路器 | 完整 | - | - |
| cwnd.c | 0.8 | TCP慢启动 | 完整 | - | - |
| gottman.c | 0.9 | 四骑士禁词 | 完整 | - | - |
| repair.c | 1.0 | 台阶检测 | 完整 | - | - |
| closing.c | 0.7 | 结尾器 | 完整 | - | - |
| misc.c | 4.2 | 杂项规则 | 完整 | - | - |
| implied_meaning.c | 2.1 | 弦外之音三层分析 | 完整 | - | 接到 chat_analysis 后面 |
| implicit_route.c | 1.3 | 隐式路线预判 | 完整 | - | 接到 reply_pipeline 前面 |
| peak_end.c | 1.0 | 峰终定律 | 完整 | - | - |
| imprint.c | 0.8 | 印刻效应 | 完整 | - | - |
| anchoring.c | 0.6 | 锚定效应 | 完整 | - | - |
| bayesian_state.c | 2.0 | 贝叶斯状态 | 骨架 | 没被 generate 调用 | 待接线 |
| detour.c | 1.9 | detour | 骨架 | 没被调用 | 待接线 |
| global_optimum.c | 2.1 | 全局最优 | 骨架 | 没被调用 | 待接线 |
| meetup_push.c | 1.0 | 见面推送 | 骨架 | 没被调用 | 待接线 |
| reopen_tone.c | 1.0 | 重开口吻 | 骨架 | 没被调用 | 待接线 |
| repair_channel.c | 0.8 | 修复通道 | 骨架 | 没被调用 | 待接线 |
| risk_control.c | 1.7 | 风险控制 | 骨架 | 没被调用 | 待接线 |
| silence_mode.c | 1.3 | 安静模式 | 骨架 | 没被调用 | 待接线 |

## chat_analysis/
| 模块 | KB | 功能 | 完整度 | 问题 | 待补 |
|---|---|---|---|---|---|
| chat_analysis.c | 10.7 | 聊天分析诊断 | 完整 | - | 接 implied_meaning |
| chat_cli.c | 2.3 | 命令行入口 | 完整 | - | - |

## two_stage/
| 模块 | KB | 功能 | 完整度 | 问题 | 待补 |
|---|---|---|---|---|---|
| two_stage_gen.c | 1.8 | bigram粗筛+top30精排 | 骨架 | bigram_index.bin 没生成，benchmark 被优化掉 | 训练完生成索引 |

## skills/
| 模块 | KB | 功能 | 完整度 | 问题 | 待补 |
|---|---|---|---|---|---|
| skills.c | 3.7 | 4 个技能库+lookup | 完整 | - | - |
| skills_gates.c | 1.5 | 三道闸 | 完整 | - | 包到 skills_lookup 前后 |

## 占位/未实现（孤儿代码）
| 模块 | KB | 状态 |
|---|---|---|
| critic/critic.h | 0.2 | 占位空文件 |
| emotion/emotion.h | 0.3 | 预留未实现（rules/emotion.c 已实现） |
| persona/persona.h | 0.3 | 预留未实现 |
| router/router.h | 0.6 | 预留未实现 |
| bayesian/markov.c | 2.0 | 骨架未接线 |
| bayesian/relationship_bayes.c | 1.9 | 骨架未接线 |
| learning/backtest.c | 2.4 | 骨架未接线 |
| reply/ev_rank.c | 1.5 | 骨架未接线 |
| risk/risk_stop.c | 1.9 | 骨架未接线 |
| psychology/exposure_effect.c | 1.1 | 骨架未接线 |
| psychology/loss_aversion.c | 1.2 | 骨架未接线 |
| test_min.c | 0.2 | 早期测试残留 |

## 统计
- **完整模块**：~35 个（rules/ 核心 + counter/ex/gateway/l1/memory/pet/skills/chat_analysis）
- **半实现/骨架**：~15 个（lazy_loader、two_stage、gateway/cloud_web、rules/ 下 8 个骨架规则）
- **孤儿占位**：~12 个（critic/emotion/persona/router 空头文件 + bayesian/psychology/learning 骨架）
- **有 bug**：1 个（model.c backward 语法错误，训练子代理在改）
- **没接线的函数**：expected_value.c / audit_chain.c / consistency.c / rules/ 下 8 个骨架规则

## 最该优先补的 5 个缺口
1. **model.c backward 修通** — 训练 15000 步依赖它（另一个子代理在做）
2. **two_stage bigram_index.bin 生成** — 两阶段生成是性能关键，训练完从语料统计
3. **rules/ 下 8 个骨架规则接线** — bayesian_state/detour/global_optimum/meetup_push/reopen_tone/repair_channel/risk_control/silence_mode 定义了但没被 generate 调用
4. **cloud_web DEEPSEEK_AUTH 配置** — L3 云端兜底需要用户填 cookie
5. **lazy_loader 真 mmap 实现** — 现在用 malloc 占位，训练完导出 .mmap 后接 MapViewOfFile
