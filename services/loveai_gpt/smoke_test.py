# -*- coding: utf-8 -*-
"""LoveAI-GPT 冒烟测试：加载模型，对 5 句测试输入生成回复。"""
import os, sys, time, json
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import torch
torch.set_num_threads(1)

from services.loveai_gpt.model import LoveAIGPT, GPTConfig
from services.loveai_gpt.tokenizer import CharBPE
from services.loveai_gpt.generate import generate

_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_MODEL_DIR = os.path.join(_PROJECT_ROOT, "models", "loveai_gpt")

def main():
    with open(os.path.join(_MODEL_DIR, "config.json"), "r", encoding="utf-8") as f:
        cfg = GPTConfig(**json.load(f))
    model = LoveAIGPT(cfg)
    sd = torch.load(os.path.join(_MODEL_DIR, "model.pt"), map_location="cpu", weights_only=False)
    model.load_state_dict(sd)
    model.eval()
    n_params = sum(p.numel() for p in model.parameters())
    print(f"模型参数量: {n_params/1e6:.2f} M")

    tok = CharBPE.load(os.path.join(_MODEL_DIR, "tokenizer.json"))
    print(f"Tokenizer 词表: {tok.vocab_size}")
    print()

    prompts = [
        "用户: 你在干嘛\n蛋卷: ",
        "用户: 今天好累\n蛋卷: ",
        "用户: 周末去哪玩\n蛋卷: ",
        "用户: 她回消息越来越慢\n蛋卷: ",
        "用户: 我们什么关系\n蛋卷: ",
    ]
    for p in prompts:
        t0 = time.time()
        reply = generate(p, model=model, tokenizer=tok, max_new_tokens=50,
                         temperature=0.9, top_k=30, top_p=0.9, stop_on_newline=False)
        dt = time.time() - t0
        q = p.replace("\n", " / ")
        print(f"Q: {q}")
        print(f"A: [{reply}]  ({dt:.1f}s)")
        print()

if __name__ == "__main__":
    main()
