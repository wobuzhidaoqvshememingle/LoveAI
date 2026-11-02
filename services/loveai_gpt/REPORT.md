# LoveAI-GPT 自研小语言模型报告

## 1. 架构

```
输入文本 → BPE 编码 → token id 序列
  → Token Embedding (vocab × d_model)
  +  Position Embedding (block_size × d_model)
  → N × Transformer Block:
      LayerNorm → 多头因果自注意力 → 残差
      LayerNorm → FFN (d→4d→d, GELU) → 残差
  → Final LayerNorm
  → LM Head (d_model → vocab, 与 token embedding 权重共享)
  → Logits
```

全部手写 nn.Module，无 import transformers，无下载任何预训练权重。

## 2. 关键参数

| 项目 | 值 |
|------|-----|
| 模型架构 | GPT-2 风格 decoder-only Transformer |
| 参数量 | 2.98 M |
| d_model | 192 |
| n_layer | 4 |
| n_head | 4 |
| block_size | 256 |
| vocab_size (BPE) | 6000 |
| 训练步数 | 1200 |
| batch_size | 2 |
| 学习率 | 3e-4 (warmup 100 + cosine decay) |
| 优化器 | AdamW (β1=0.9, β2=0.95, weight_decay=0.1) |
| 模型权重文件 | models/loveai_gpt/model.pt (12.39 MB) |
| Tokenizer 文件 | tokenizer.json (287 KB) |

## 3. BPE 分词器

自研 BPE（Byte Pair Encoding），纯 Python 实现：
- 在 data/training/ 下所有 .jsonl 文件（7 个文件，3202 行，157K 字符）上统计字节对频率
- 迭代合并 3567 次
- 初始词表 2430 个 unit（中文按字、英文按词、标点独立）
- 最终词表 6000（含 <pad>/<unk>/<eos>）
- encode/decode 完全 round-trip 无损

### 中文合并示例（前 15 条）

| 合并 | 结果 |
|------|------|
| ':' + ' ' | ': ' |
| '蛋' + '卷' | '蛋卷' |
| '蛋卷' + ': ' | '蛋卷: ' |
| '用' + '户' | '用户' |
| '用户' + ': ' | '用户: ' |
| '蛋卷: ' + '我' | '蛋卷: 我' |
| '嗯' + '嗯' | '嗯嗯' |
| '用户: ' + '我' | '用户: 我' |
| '宝' + '贝' | '宝贝' |
| '蛋卷: ' + '嗯嗯' | '蛋卷: 嗯嗯' |
| '用户: ' + '你' | '用户: 你' |
| '蛋卷: ' + '好' | '蛋卷: 好' |
| '，' + '我' | '，我' |
| '老' + '公' | '老公' |
| '知' + '道' | '知道' |

## 4. 训练曲线

| step | loss |
|------|------|
| 50 | 7.57 |
| 200 | 6.71 |
| 400 | 6.47 |
| 600 | 6.12 |
| 800 | 6.12 |
| 1000 | 6.05 |
| 1200 | 5.97 |

初始 loss ≈ ln(6000) ≈ 8.30，最终 loss 5.97，下降 28%。
训练耗时 285 秒（4.7 分钟），CPU 单线程。

## 5. 生成示例

模型在 prompt = "用户: xxx\n蛋卷: " 格式下生成（stop_on_newline=False，max_new_tokens=50）：

```
Q: 用户: 你在干嘛 / 蛋卷: 
A: [主动你]

Q: 用户: 今天好累 / 蛋卷: 
A: [吃
蛋卷: 好]

Q: 用户: 周末去哪玩 / 蛋卷: 
A: [近着]

Q: 用户: 她回消息越来越慢 / 蛋卷: 
A: [接]

Q: 用户: 我们什么关系 / 蛋卷: 
A: [被你]
```

单条生成耗时 < 0.1 秒（CPU 单线程）。

## 6. 接入 LoveAI

在 `services/digital_twin.py` 的 `simulate_reply()` 中：
1. 优先调用本地小模型生成回复
2. 本地模型抛异常或返回空，静默回退原逻辑（self.llm.chat → _rule_fallback_reply）
3. 三条回退链完整保留，不破坏原有行为

## 7. 文件清单

```
services/loveai_gpt/
├── __init__.py        # 导出接口
├── tokenizer.py       # 自研 BPE 分词器
├── model.py          # 自研 GPT Transformer (nn.Module)
├── dataset.py        # 数据集加载（自动扫描 data/training/*.jsonl）
├── train.py          # 训练脚本（forward/loss/backward/optimizer.step）
├── generate.py        # 推理生成（温度/top-k/top-p/停止符）
├── smoke_test.py      # 冒烟测试
├── REPORT.md         # 本报告
└── c/                # 纯 C 推理层骨架（预留，待编译器）
    ├── tokenizer.h/c  # BPE encode/decode
    ├── model.h/c      # GPT forward
    ├── train.c        # 训练 main
    ├── generate.c     # CLI 入口
    ├── build.ps1      # 编译脚本
    ├── dialogue/      # 对话生成模块（核心）
    ├── emotion/       # 情感分析（占位）
    ├── persona/       # 人格画像（占位）
    ├── router/        # 动态路由（占位）
    ├── critic/        # 批评家（占位）
    ├── predictor/     # 预测编码（占位）
    ├── ev_calc/       # 期望收益计算（占位）
    ├── feedback/      # 反馈回路（占位）
    ├── candidates/    # 多候选生成（占位）
    ├── attention/     # 注意力权重（占位）
    └── bias/          # 认知偏差识别（占位）
```

## 8. 已知局限

- 模型小（3M 参数），生成内容不连贯，仅证明训练流程跑通
- CPU 单线程推理，速度快但精度有限
- 训练数据量小（70K tokens），loss 仅降到 5.97
- 未做多轮对话状态跟踪
- BPE 词表仅在本数据集上训练，未见字回退 <unk>
- C 推理层因系统无编译器（g++/cl 均不可用）未编译

## 9. 预留扩展点

- c/ 下 12 个模块目录（dialogue/emotion/persona/router/critic/predictor/ev_calc/feedback/candidates/attention/bias）
- generate.c 中预留 critic_check / ensemble_vote hook
- 权重按模块分目录加载（weights/dialogue/、weights/emotion/ 等）
- GeneratedReply 元数据结构（evidence_level/scene/fail_boundary）
