# Hermes Agent 借鉴落地设计（2026-10-27）

> 来源：抖音 Hermes Agent（PAIPAIH/Nous Research）
> 判定：②借鉴框架（不抄代码，借闭环机制）

## 闭环流程图

```
用户消息
   ↓
[主推理] mini_gpt 生成回复
   ↓
对话结束
   ↓
┌─────────────────┐
│ 模块1 skill_grown│  ← 判断是否产生可复用新打法
│ 提取→append→召回 │
└─────────────────┘
   ↓
┌─────────────────┐
│ 模块2 honcho     │  ← 重要互动后更新画像
│ 吵架/表白/冲突   │
│ → 更新 profile   │
└─────────────────┘
   ↓
下次对话开始：recall_prompt() 注入画像 + recall() 召回历史技能
```

## 与现有组件的关系（不重复造轮子）

| 现有组件 | 本模块 | 关系 |
|---|---|---|
| CHARACTER FILE（静态人设） | honcho_profile.json（动态画像） | 静态人设不动，动态画像叠加 |
| skill_auto_distill.py（离线周蒸馏） | skill_grown.py（运行时即时沉淀） | 离线蒸馏规则 vs 运行时增量沉淀，互补 |
| affection_engine.py（好感度） | honcho 雷区/偏好 | 好感度是数值，画像标签是文本，互补 |

## 模块1：skill_grown.py

- **触发点**：对话结束，回复长度>30 且含策略词（应该/建议/最好/下次）
- **数据结构**：SkillEntry（trigger/input_pattern/response/taboo/score）
- **召回逻辑**：新用户句匹配 trigger 前 6 字命中，top-k=3
- **产物**：`data/skills_grown.jsonl`

## 模块2：honcho_user_profile.py

- **触发点**：检测到吵架/表白/约会/冲突事件
- **数据结构**：UserProfile（mood_baseline/avoidant_score/anxious_score/landmines/preferred_style/interact_count）
- **召回逻辑**：新对话开始时 recall_prompt() 注入画像摘要
- **产物**：`data/honcho_profile.json` + `data/honcho_memory_index.jsonl`

## 验收标准
- smoke：mock 对话能提取 entry 并 append
- smoke：honcho on_event 后 recall_prompt 输出正确
- 不跑真实数据（等线一/线二训练完再接）
