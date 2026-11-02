# LoveAI 四维度借鉴反推清单

> 生成时间：2026-10-24
> 配套：`借鉴清单_全能助手.md`（68KB/245条）、`LoveAI-跨学科启发清单.md`（73条）

## 状态图例
- ✅ 已接（有代码落地，跑通）
- ⚠️ 半通（代码在，部分功能未完成）
- ❌ 没接（本次补写）
- 📋 计划中

---

## 一、借鉴（直接拿过来用）

### 1.1 全能助手 245 条机制
（详见 `借鉴清单_全能助手.md`，按 8 模块分类）

| 大类 | 条数 | 落地状态 |
|---|---|---|
| 自动化操作 | 12 | ✅ rdp_server / input_pipeline / screen_distill |
| 记忆系统 | 22 | ✅ memory.c + ⚠️ audit_chain.c（本次补） |
| 调度路由 | 20 | ✅ gateway/chain.c + race_gateway.py + free_token_router.py |
| 自我升级 | 10 | ✅ dual_ai_evolution.py + skill_auto_distill.py |
| 上下文管理 | 18 | ✅ memory/compact.c + lazy_loader.c |
| 质量保证 | 18 | ✅ selfcheck.c + critic + hard_filter |
| 人机交互 | 8 | ✅ pet_persona + permission_matrix |
| 其他小机制 | 137 | ✅ 大部分已映射到 c/rules/ 和 c/pet/ |

### 1.2 跨学科启发 73 条
（详见 `LoveAI-跨学科启发清单.md`）
- 峰终定律 → `c/rules/peak_end.c` ✅
- 锚定效应 → `c/rules/anchoring.c` ✅
- 依恋类型 → `c/rules/attachment.c` ✅
- GOTTMAN 四骑士 → `c/rules/gottman.c` ✅
- 催产素/信任 → `c/rules/oxytocin.c` ✅
- 修补/修复 → `c/rules/repair.c` ✅
- 关闭/断联 → `c/rules/closing.c` ✅
- 印记效应 → `c/rules/imprint.c` ✅
- 情绪分析 → `c/rules/emotion.c` ✅
- 心理理论 TOM → `c/rules/tom.c` ✅
- 状态机 FSM → `c/rules/fsm.c` ✅

### 1.3 抖音视频/开源项目
| 来源 | 借鉴内容 | LoveAI 落地 | 状态 |
|---|---|---|---|
| jev-chat-JARVIS | 判断→起草→排序→人审 三段管线 | `c/two_stage/two_stage_gen.c` | ✅ |
| OpenGCUA | 代码即控制层（一次生成带循环的程序自己跑） | python/screen_distill.py | ✅ |
| FreeLLMAPI | 智能路由+四层fallback | `c/gateway/chain.c` + race_gateway.py | ✅ |
| DSH image-param.ps1 | 图像参数分析 | python/image_b_channel.py | ✅ |
| DSH shape-analyze.ps1 | 形状结构分析 | python/image_b_channel.py | ✅ |
| PTC 程序化工具调用 | 机械动作移出模型回路 | python/screen_distill.py | ✅ |
| LoopX 长跑控制平面 | 状态落盘跨会话 | pet_persona state_persist | 📋 |
| PI-VCC 上下文压缩 | 四类留存 | memory/compact.c | ⚠️ |
| DeepTutor 可审计记忆链 | L1/L2/L3 溯源 | `c/memory/audit_chain.c` | ✅ 本次补 |

---

## 二、启发（从那里得到思路，自己实现）

| 来源 | 启发思路 | LoveAI 实现 | 落地文件 | 状态 |
|---|---|---|---|---|
| DeepSeek 量化交易→大模型 | 从垂直领域反推最小算法栈 | 从恋爱决策反推：分类+规则+状态机+EV | c/rules/ + c/bayesian/ | ✅ |
| 《三体》虫族文明 | 去中心化节点协同 | 本地多桌宠节点共享记忆 | memory/trajectory.c | 📋 |
| 麻将博弈论 | 概率+期望值+决策树 | 候选回复 EV 排序 | `c/reply/ev_rank.c` | ✅ 本次补 |
| 抖音推荐算法 | 内容推荐式策略匹配 | 策略-场景匹配打分 | c/skills/skills.c | ✅ |
| TCP 慢启动 cwnd | 对话节奏控制 | 消息频率/节奏 | `c/rules/cwnd.c` | ✅ |
| 里德所罗门纠错 | 聊天记录解密容错 | 块编码纠错 | python/reed_solomon.py | ⚠️ 编码通，纠错半通 |
| 量化交易风控 | 连续亏损停手+回撤止损 | 连续被冷3次停追+关系分掉30%转冷 | `c/risk/risk_stop.c` | ✅ 本次补 |
| 双AI互问进化 | 自审+互挑错 | L1自己审稿 | python/dual_ai_evolution.py | ✅ |
| 元学习 Harness² | 自己改自己的提示词 | 经验日志蒸馏 | python/skill_auto_distill.py | ✅ |

---

## 三、弥补（我们缺什么，从哪里补）

| 缺口 | 补法 | 落地文件 | 状态 |
|---|---|---|---|
| 缺视觉能力 | 屏幕理解 OCR+UI 清单通道 | python/image_b_channel.py | ✅ |
| 缺自动化操作 | 远程桌面+模拟人工打字 | rdp_server.py + input_pipeline.py | ✅ |
| 缺记忆能力 | 四层记忆+可审计记忆链 | memory.c + `audit_chain.c` | ✅ 本次补 |
| 缺自我进化 | 双AI互问+元学习+自主完善 | dual_ai_evolution.py + skill_auto_distill.py | ✅ |
| 缺风控 | 量化交易风控+止损线 | `c/risk/risk_stop.c` | ✅ 本次补 |
| 缺贝叶斯关系更新 | 后验概率随证据更新 | `c/bayesian/relationship_bayes.c` | ✅ 本次补 |
| 缺 EV 排序 | 候选按期望值打分 | `c/reply/ev_rank.c` | ✅ 本次补 |
| 缺回测统计 | 在线策略胜率统计 | `c/learning/backtest.c` | ✅ 本次补 |

---

## 四、反推（从问题出发反推算法）

| 问题 | 反推出的算法 | 落地文件 | 状态 |
|---|---|---|---|
| 读懂对方消息 | 文本分类器+规则检测（不是大模型生成式） | c/rules/implied_meaning.c | ✅ |
| 判断关系状态 | 状态机+贝叶斯更新 | c/rules/fsm.c + c/bayesian/relationship_bayes.c | ✅ 本次补贝叶斯 |
| 决定回什么 | 策略匹配+3候选+EV排序 | c/reply_pipeline.c + c/reply/ev_rank.c | ✅ 本次补EV |
| 控制风险 | 危险度分类+熔断止损 | c/counter/counter.c + c/risk/risk_stop.c | ✅ 本次补止损 |
| 持续学习 | 在线学习+回测统计 | c/active_learning.c + c/learning/backtest.c | ✅ 本次补回测 |

---

## 本次新增补的 ❌ 模块（5个）

1. **`c/memory/audit_chain.c`**（可审计记忆链）— L1原始消息/L2结论带src_msg_id/写不出出处拒绝写
2. **`c/bayesian/relationship_bayes.c`**（贝叶斯关系更新）— 兴趣度/危险度按似然比更新
3. **`c/reply/ev_rank.c`**（期望值排序）— 候选按 P成功×收益 - P失败×成本 排序
4. **`c/risk/risk_stop.c`**（风控止损线）— 连续冷3次停追+回撤30%转冷
5. **`c/learning/backtest.c`**（在线回测统计）— 每条策略胜率统计，<0.3 且样本≥10 建议弃用

## 统计

| 维度 | 条数 | ✅已接 | ⚠️半通 | ❌本次补 |
|---|---|---|---|---|
| 一、借鉴 | ~120 | 110 | 8 | 2（audit_chain, dual_ai） |
| 二、启发 | 9 | 6 | 1（reed_solomon） | 2（ev_rank, risk_stop） |
| 三、弥补 | 8 | 4 | 0 | 4（audit/bayes/ev/risk/backtest） |
| 四、反推 | 5 | 1 | 0 | 4（bayes/ev/risk/backtest） |
| **合计** | **142 项** | **121** | **9** | **12 新增模块** |
