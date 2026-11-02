# MoneyPrinterTurbo 借鉴落地设计（2026-10-27）

> 来源：github.com/harry0703/MoneyPrinterTurbo（134.9k stars / MIT / Python）
> 判定：②借鉴框架（批量生成选最优 + reason 字段 + Provider 网关）

## 闭环流程图

```
用户 prompt
   ↓
llm_router.select() → 选健康 provider
   ↓
batch_generate_select 出 N=3 候选
   ↓
规则打分（长度/情感命中/禁忌过滤）
   ↓
选最优 → teacher_generate 生成（带 reason 字段）
   ↓
reason→answer 因果链入训练池
```

## 与现有组件的关系

| 现有组件 | 本模块 | 关系 |
|---|---|---|
| teacher_generate.py（单条生成） | batch_generate_select.py（批量选优） | 单条 vs 批量，互补 |
| free_model_router（免费池） | llm_router.py（provider 网关） | 免费池是子集，统一网关扩展 |
| emotion_labels_20261026.json | batch_generate 打分用 | 情感标签作打分维度 |
| 90 条 #14 reason 字段 | teacher_generate 输出加 reason | 波2 欠账这次补 |

## 模块1：batch_generate_select.py
- N=3 候选 → 规则打分 → 选最优
- 打分：长度 30-100 + 情感标签命中 + 禁忌词扣分

## 模块2：teacher_generate.py 升级
- prompt 改为先输出 reason: 再 answer:
- rec 加 reason 字段，训练时小模型学 reason→answer 因果链

## 模块3：providers.toml + llm_router.py
- providers.toml：OpenRouter/DeepSeek/Ollama/GGUF 统一注册
- llm_router：健康检查 + 3 次失败自动切换

## 数字人方向（修正版：预制片段库+选片调度，不是实时渲染）

**LoveAI 数字人真实架构**：预制片段库 + AI 现场选片调度（不是实时 TTS→口型→渲染）。
MPT 真正可借鉴的是"片段检索匹配"机制（LLM 写文案→提炼素材关键词→选片），不是 ffmpeg 合成。

**模块4：clip_dispatcher.py**
- 输入：当前对话情绪标签（复用波3 emotion_labels_20261026.json 的 10 标签）
- 映射：情绪标签 → 预制片段 ID
- 联动：与 Hermes honcho_user_profile 联动——用户雷区（如"撒娇雷区"）影响片段选择（生气时不播撒娇片段）
- ffmpeg 实时合成/口型同步：**不做**（误解，已删）
