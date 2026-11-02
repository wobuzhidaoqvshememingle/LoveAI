# -*- coding: utf-8 -*-
"""
LoveAI-GPT 训练脚本（自研训练循环，纯 PyTorch CPU）。

流程：
  1. 读取全量训练文本 -> 训练 BPE tokenizer（目标词表 ~6000）
  2. 编码数据 -> 构建 DialogDataset
  3. 实例化 LoveAIGPT 模型（~15M 参数）
  4. 自研训练循环：forward -> loss -> backward -> optimizer.step()
  5. 保存 tokenizer.json / config.json / model.pt 到 models/loveai_gpt/

用法：
  python -m services.loveai_gpt.train
"""

from __future__ import annotations

import json
import os
import sys
import time

import torch
from torch.utils.data import DataLoader

# 确保项目根在 sys.path 中
_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

from services.loveai_gpt.tokenizer import CharBPE
from services.loveai_gpt.model import LoveAIGPT, GPTConfig
from services.loveai_gpt.dataset import DialogDataset, load_corpus_text


# ---------------------------------------------------------------------------
# 超参数配置（CPU 友好）
# ---------------------------------------------------------------------------
MODEL_DIR = os.path.join(_PROJECT_ROOT, "models", "loveai_gpt")
TRAINING_DIR = os.path.join(_PROJECT_ROOT, "data", "training")


def _find_all_jsonl(training_dir: str) -> list:
    """扫描 training_dir 下所有 .jsonl 文件，返回路径列表。"""
    import glob
    paths = sorted(glob.glob(os.path.join(training_dir, "*.jsonl")))
    print(f"[Data] 扫描到 {len(paths)} 个 jsonl 文件:")
    for p in paths:
        print(f"  - {os.path.basename(p)}")
    return paths

# BPE
TARGET_VOCAB_SIZE = 8000       # 目标词表大小（从 6000 扩到 8000）

# 模型（升级到 ~12M 参数）
BLOCK_SIZE = 384               # 上下文长度
D_MODEL = 384                  # 隐藏维度
N_LAYER = 6                    # Transformer 层数
N_HEAD = 6                     # 注意力头数
DROPOUT = 0.1

# 训练
BATCH_SIZE = 4                  # CPU 防崩，保持 4
MAX_STEPS = 15000               # 数据多了，步数也多
LR = 3e-4
WARMUP_STEPS = 500
LOG_INTERVAL = 100
SAVE_INTERVAL = 2000           # 每 2000 步存 checkpoint
GRAD_CLIP = 1.0
WEIGHT_DECAY = 0.1


def get_lr(step: int, max_lr: float = LR, warmup: int = WARMUP_STEPS,
           max_steps: int = MAX_STEPS) -> float:
    """带 warmup 的余弦学习率衰减。"""
    if step < warmup:
        return max_lr * step / warmup
    # 余弦衰减到 max_lr * 0.1
    progress = (step - warmup) / (max_steps - warmup)
    return max_lr * (0.1 + 0.9 * 0.5 * (1.0 + torch.cos(torch.tensor(progress * 3.14159)).item()))


def main() -> None:
    print("=" * 60)
    print("LoveAI-GPT 训练启动")
    print("=" * 60)
    os.makedirs(MODEL_DIR, exist_ok=True)

    device = "cpu"
    torch.manual_seed(42)
    torch.set_num_threads(1)  # 单线程防 0xC0000005 崩溃

    # --------------------------------------------------------------- #
    # Step 1: 训练 BPE tokenizer
    # --------------------------------------------------------------- #
    print("\n[Step 1] 训练 BPE tokenizer...")
    jsonl_paths = _find_all_jsonl(TRAINING_DIR)
    corpus = load_corpus_text(jsonl_paths)
    tokenizer = CharBPE()
    t0 = time.time()
    tokenizer.train(corpus, vocab_size=TARGET_VOCAB_SIZE, verbose=True)
    print(f"[BPE] 训练耗时: {time.time()-t0:.1f}s")
    print(f"[BPE] 词表大小: {tokenizer.vocab_size}")
    # 保存 tokenizer
    tokenizer.save(os.path.join(MODEL_DIR, "tokenizer.json"))
    print(f"[BPE] tokenizer 已保存到 {MODEL_DIR}/tokenizer.json")

    # 打印几个合并示例（用于 REPORT）
    print("\n[BPE] 合并示例（前 15 条）:")
    for i, (a, b) in enumerate(tokenizer.merges[:15]):
        print(f"  {i}: '{a}' + '{b}' -> '{a+b}'")

    # --------------------------------------------------------------- #
    # Step 2: 构建数据集
    # --------------------------------------------------------------- #
    print("\n[Step 2] 构建数据集...")
    dataset = DialogDataset(jsonl_paths, tokenizer, block_size=BLOCK_SIZE)
    dataloader = DataLoader(dataset, batch_size=BATCH_SIZE, shuffle=True,
                            drop_last=True, num_workers=0)

    # --------------------------------------------------------------- #
    # Step 3: 实例化模型
    # --------------------------------------------------------------- #
    print("\n[Step 3] 实例化模型...")
    config = GPTConfig(
        vocab_size=tokenizer.vocab_size,
        block_size=BLOCK_SIZE,
        d_model=D_MODEL,
        n_layer=N_LAYER,
        n_head=N_HEAD,
        dropout=DROPOUT,
    )
    model = LoveAIGPT(config)
    model.to(device)
    n_params = model.num_parameters()
    print(f"模型参数量: {n_params/1e6:.2f} M")

    # 保存 config
    with open(os.path.join(MODEL_DIR, "config.json"), "w", encoding="utf-8") as f:
        json.dump(config.to_dict(), f, ensure_ascii=False, indent=2)

    # --------------------------------------------------------------- #
    # Step 4: 训练循环（自研 forward/loss/backward）
    # --------------------------------------------------------------- #
    print("\n[Step 4] 开始训练...")
    optimizer = model.configure_optimizers(
        weight_decay=WEIGHT_DECAY, learning_rate=LR,
    )

    model.train()
    step = 0
    total_loss = 0.0
    log_losses = []  # 记录所有 log 的 loss
    t_start = time.time()

    # 无限 epoch 循环，按 max_steps 控制
    data_iter = iter(dataloader)
    while step < MAX_STEPS:
        try:
            x, y = next(data_iter)
        except StopIteration:
            data_iter = iter(dataloader)
            x, y = next(data_iter)

        x = x.to(device)
        y = y.to(device)

        # 学习率调度
        lr = get_lr(step)
        for pg in optimizer.param_groups:
            pg["lr"] = lr

        # forward
        logits, loss = model(x, targets=y)

        # backward
        optimizer.zero_grad()
        loss.backward()
        # 梯度裁剪
        if GRAD_CLIP > 0:
            torch.nn.utils.clip_grad_norm_(model.parameters(), GRAD_CLIP)
        optimizer.step()

        total_loss += loss.item()
        step += 1

        # 日志
        if step % LOG_INTERVAL == 0:
            avg_loss = total_loss / LOG_INTERVAL
            total_loss = 0.0
            elapsed = time.time() - t_start
            tokens_processed = step * BATCH_SIZE * BLOCK_SIZE
            tps = tokens_processed / elapsed
            print(f"step {step:5d}/{MAX_STEPS} | loss {avg_loss:.4f} | "
                  f"lr {lr:.6f} | {elapsed:.0f}s | {tps:.0f} tok/s")
            log_losses.append((step, avg_loss))

        # 定期存 checkpoint
        if step % SAVE_INTERVAL == 0 and step < MAX_STEPS:
            ckpt_path = os.path.join(MODEL_DIR, f"model_step{step}.pt")
            torch.save(model.state_dict(), ckpt_path)
            print(f"  [checkpoint] 保存到 {ckpt_path}")

    # --------------------------------------------------------------- #
    # Step 5: 保存最终模型
    # --------------------------------------------------------------- #
    print("\n[Step 5] 训练完成，保存最终模型...")
    final_path = os.path.join(MODEL_DIR, "model.pt")
    torch.save(model.state_dict(), final_path)
    file_size_mb = os.path.getsize(final_path) / 1e6
    print(f"模型已保存: {final_path} ({file_size_mb:.2f} MB)")

    # --------------------------------------------------------------- #
    # Step 6: 导出 C++ 推理用权重（raw float32 .bin）
    # --------------------------------------------------------------- #
    print("\n[Step 6] 导出 C++ 权重...")
    weights_dir = os.path.join(MODEL_DIR, "weights_v2")
    os.makedirs(weights_dir, exist_ok=True)
    sd = model.state_dict()
    weight_meta = {}
    for name, tensor in sd.items():
        # 把参数名中的 . 替换为 _，作为文件名
        fname = name.replace(".", "_") + ".bin"
        fpath = os.path.join(weights_dir, fname)
        arr = tensor.detach().cpu().to(torch.float32).contiguous().numpy()
        arr.tofile(fpath)
        weight_meta[name] = {
            "file": fname,
            "shape": list(tensor.shape),
            "numel": int(tensor.numel()),
        }
        print(f"  导出 {name}: shape={list(tensor.shape)} -> {fname}")

    # 保存权重元信息
    meta_path = os.path.join(MODEL_DIR, "weights_meta.json")
    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump(weight_meta, f, ensure_ascii=False, indent=2)
    print(f"权重元信息已保存: {meta_path}")

    # 导出 C 端用的简单文本词表（vocab.txt / merges.txt）
    vocab_txt = os.path.join(MODEL_DIR, "vocab.txt")
    with open(vocab_txt, "w", encoding="utf-8") as f:
        for tid in range(tokenizer.vocab_size):
            tok = tokenizer.itos.get(tid, "")
            f.write(f"{tid}\t{tok}\n")
    merges_txt = os.path.join(MODEL_DIR, "merges.txt")
    with open(merges_txt, "w", encoding="utf-8") as f:
        for a, b in tokenizer.merges:
            f.write(f"{a}\t{b}\n")
    print(f"C 端词表已导出: {vocab_txt}, {merges_txt}")

    # 打印训练 loss 曲线关键点
    print("\n=== 训练 loss 曲线 ===")
    for s, l in log_losses:
        print(f"  step {s:5d}: loss = {l:.4f}")
    if log_losses:
        first_loss = log_losses[0][1]
        last_loss = log_losses[-1][1]
        print(f"\n初始 loss: {first_loss:.4f} -> 最终 loss: {last_loss:.4f} "
              f"(下降 {(first_loss-last_loss)/first_loss*100:.1f}%)")

    total_time = time.time() - t_start
    print(f"\n总训练耗时: {total_time:.0f}s ({total_time/60:.1f} min)")
    print(f"模型参数量: {n_params/1e6:.2f} M")
    print(f"词表大小: {tokenizer.vocab_size}")
    print(f"BPE 合并次数: {len(tokenizer.merges)}")


if __name__ == "__main__":
    main()
