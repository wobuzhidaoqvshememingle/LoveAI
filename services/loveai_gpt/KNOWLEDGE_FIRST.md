# 知识 > 参数（KNOWLEDGE_FIRST）

LoveAI 设计哲学：不堆大模型参数，堆知识库。

## 已有知识库模块
- rules/ — P0 21 条跨学科规则
- skills/ — 4 个话术库（搭讪/暧昧/修复/道歉）
- counter/ — 反制线 6 类建议
- ex/ — 挽回 5 阶段（已退役，合并到 repair/counter）
- gateway/ — L1-L4 降级链
- memory/ — 长期记忆 jsonl
- pet/ — 桌宠人格+触发器+TTS

## 原则
- 小模型（2.98M 参数）+ 大知识库 = 好效果
- 不靠 GPT-4 靠 rules+skills
- 每层降级都有兜底，不依赖单一模型
