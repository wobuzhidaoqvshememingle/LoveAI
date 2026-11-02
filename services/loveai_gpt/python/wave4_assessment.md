# 波4 评估：剪枝/线性注意力/Mamba/Hebbian/故障安全/防错 — 卡点分析
# 当前 mini_gpt（13.87M, D=384, L=6, CPU训练+C推理）落地评估

| 编号 | 机制 | 能否落地 | 卡点 |
|---|---|---|---|
| #7 剪枝 | ❌暂缓 | 剪枝需在训练后做权重稀疏化评估，当前训练刚饱和(val 3.40)，剪枝会破坏已学到的权重。C侧推理不需要剪枝优化（13.87M CPU可跑） |
| #8 线性注意力 | ❌暂缓 | 需改C侧attention内核（O(N²)→O(N)），当前test_gpt_c.c是标准softmax attention，改线性注意力需重写前向+重新训练对齐，工作量大 |
| #9 Mamba | ❌暂缓 | Mamba需SSM内核（选择性扫描），纯C实现复杂，且需从头训练（Transformer权重不兼容Mamba结构） |
| #10 Hebbian | ❌暂缓 | Hebbian学习（"fire together wire together"）需改反向传播规则，与当前AdamW梯度下降不兼容，研究性质 |
| #73 故障安全 | ✅已落地 | training_engine.py的try/except包裹+_train_daily.log错误记录，就是故障安全机制 |
| #79 防错 | ✅已落地 | masked loss（pad不计入）+ train/val split overlap=0 就是防过拟合/防泄漏机制 |

**结论**：波4中#73/#79已在现有管道中落地。#7/#8/#9/#10是架构级改动，需GPU训练管道+重写C前向，暂缓。
