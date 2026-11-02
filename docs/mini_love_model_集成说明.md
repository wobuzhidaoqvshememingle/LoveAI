# mini_love_model —— LoveAI 自研轻量恋爱小模型集成说明

> 交付日期：2026-10-23
> 版本：v0.1.0
> 位置：`services/mini_love_model/`

## 1. 这是什么

LoveAI 从零自研的一个**轻量、CPU 毫秒级、零外部依赖**的恋爱对话小模型，专门用来做：

1. **情感分类**：她发一条消息 → 6 类情感（热情/开心/中性/冷淡/生气/焦虑）+ 置信度
2. **人格画像**：她的历史聊天 → 依恋类型（安全/回避/焦虑/恐惧）+ 沟通风格 + 行为统计
3. **回复预测**：我刚发的消息 + 她的画像 → 她大概率怎么回、多久回
4. **动作推荐**：当前对话状态 → 我该说什么/做什么/保持沉默（带 EV 和风险）
5. **学习闭环**：每次动作的结果反哺 Q 表，策略越用越好

**硬约束（已遵守）**：
- ✅ 不调用任何外部 LLM API（DeepSeek/Kimi/OpenAI 全部不走）
- ✅ 不下载任何开源大模型权重
- ✅ 纯 Python + 已有的 numpy，无 torch/transformers
- ✅ 不 import 任何 LoveAI 旧模块（emotion_analyzer / persona_analyzer / task_engine 全部零引用）
- ✅ 旧代码一行未改，本包是**旁路新增**，随时可删

## 2. 文件清单

```
services/mini_love_model/
├── __init__.py              # 统一门面 MiniLoveModel（lazy 加载5个模块）
├── types.py                 # 公共数据契约（EmotionResult/Persona/ReplyPrediction/ActionRec/OutcomeRecord）
├── lexicon.py               # 手写中文情感/依恋信号词典（种子）
├── io_utils.py              # 原子 JSON 落盘
├── emotion_clf.py          # 模块1：手写 Multinomial Naive Bayes + unigram/bigram
├── persona_clf.py           # 模块2：规则信号词 + 行为统计 → 依恋画像
├── reply_predictor.py       # 模块3：规则+概率 → 回复类型/概率/延迟
├── task_recommender.py      # 模块4：EV + 决策树 → 动作推荐
├── learner.py               # 模块5：tabular Q-learning + epsilon-greedy
└── seed_data/
    └── emotion_corpus.json  # 168 条手写中文情感标注（6类×28条）

data/mini_love_model/         # 运行时产物（自动生成）
├── emotion_model.json        # NB 训练好的先验+似然（35KB）
└── policy.json               # Q 表（随用随长）

scripts/
└── demo_mini_love_model.py   # 端到端 demo

tests/
└── test_mini_love_model.py   # 6 个冒烟测试（pytest）
```

## 3. 怎么用（5 行起步）

```python
from services.mini_love_model import MiniLoveModel, Message, OutcomeRecord

m = MiniLoveModel()   # 首次自动训练 NB、加载 Q 表；之后毫秒级

# 模块1：情感
r = m.analyze_emotion("哇好想你！")
print(r.label, r.confidence)   # enthusiastic 0.99

# 模块2：画像
history = [Message("in", "你在吗", created_at=...), Message("out", "在的", ...), ...]
persona = m.build_persona("她", history)
print(persona.attachment)       # secure / avoidant / anxious / fearful

# 模块3：预测她怎么回
pred = m.predict_reply("周末去喝咖啡？", persona, context={"hour": 20})
print(pred.reply_type, pred.expected_delay_sec)

# 模块4：推荐我做什么
rec = m.recommend_action({"last_msg_age_sec": 300}, persona, pred)
print(rec.action, rec.text_suggestion, rec.reason)

# 模块5：事后告诉模型"刚才那招效果怎么样"
m.record_outcome(OutcomeRecord(
    state_key=f"attach={persona.attachment}|hour=20|reply={pred.reply_type}",
    action=rec.action, reward=0.7,   # -1 ~ +1
))
```

## 4. 接进 LoveAIApplication（最小改动）

本包**不会自己启动**，由现有 `app/application.py` 按需持有一个实例：

```python
# app/application.py（举例，不一定要现在加）
from services.mini_love_model import MiniLoveModel

class LoveAIApplication:
    def __init__(self, config_path):
        ...
        self.mini_model = MiniLoveModel()   # 懒初始化也行
```

调用时机建议：
- 微信消息进来（`services/wechat_*` 那一路）→ 调 `analyze_emotion`，把结果写到消息元数据
- 每次"她"有 ≥5 条新消息 → 调 `build_persona` 刷新画像
- UI 上"军师建议"按钮 → 调 `predict_reply` + `recommend_action` 出建议
- 用户点了"有效/无效"按钮（现有 `feedback_service.py` 那路）→ 调 `record_outcome(reward=±1)`

**不接也能跑**：现在就 `python scripts/demo_mini_love_model.py` 看效果。

## 5. 模型文件怎么备份

`data/mini_love_model/` 整个目录就是全部"模型"——复制走就是完整备份；删掉就回到出厂种子状态（下次启动自动重训 NB、Q 表清零）。

```powershell
# 备份
Copy-Item -Recurse F:\LoveAI_Portable\LoveAI-v2\data\mini_love_model `
                    F:\LoveAI_Portable\LoveAI-v2\backups\mini_love_model_$(Get-Date -Format yyyyMMdd)

# 恢复
Remove-Item -Recurse -Force F:\LoveAI_Portable\LoveAI-v2\data\mini_love_model
Copy-Item -Recurse <备份目录> F:\LoveAI_Portable\LoveAI-v2\data\mini_love_model
```

## 6. 跟旧引擎的关系

| 维度 | 旧引擎（emotion_analyzer / persona_analyzer / task_engine） | mini_love_model |
|---|---|---|
| 代码规模 | 33KB + 257KB + 136KB | ~40KB（全5模块） |
| 算法 | 规则+统计+LLM 兜底 | 纯 NB + 规则 + Q-table |
| 可解释性 | 散落多处 | 每个输出都带 reasons |
| 学习能力 | 弱（写死规则为主） | 在线 Q-learning，越用越准 |
| 依赖 | 多（LLM 网关/DB） | 零（纯 Python） |

**短期并存**：旧引擎继续跑主链路，mini_love_model 作为旁路实验/对照。
**中期可替换**：当 Q 表积累到 ≥几百条 outcome 后，可在配置里把 emotion/persona/predict/recommend 切到本包。

## 7. 自检结果（2026-10-23 实跑）

```
pytest tests/test_mini_love_model.py -v
 6 passed in 1.12s

scripts/demo_mini_love_model.py
 模块1 5 条样本：enthusiastic/happy/cold/angry/anxious 全部判对
 模块2 行为统计：reply_delay / question_rate / stability 全算
 模块3 预测：question p=0.27, 预期 14s
 模块4 推荐：send_message EV=0.85, 带话术草稿
 模块5 Q 表：send_message 0.212 > wait -0.060, best=send_message
```

## 8. 已知边界（诚实声明）

- 情感 NB 只在 168 条种子上训练，**冷启动期精度有限**；上线后需要从真实对话补标注（往 `seed_data/emotion_corpus.json` 追加后删 `emotion_model.json` 重训即可）
- 依恋画像需要 ≥5 条她的消息才有意义；样本太少时会给中性默认 secure/conf=0.25
- Q 表是 tabular 的，状态空间爆炸后会稀疏；建议 state_key 只用 3-4 个维度（attachment × hour × reply_type），别把每条消息都当一个 state
- 本模型输出**仅作倾向提示**，不替代人的判断；任何"她是不是不爱我了"这类结论都要结合真实语境
