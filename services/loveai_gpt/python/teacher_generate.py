# -*- coding: utf-8 -*-
"""
teacher_generate.py — 用 Qwen2.5-0.5B-Instruct 当 teacher，批量生成恋爱对话对

输出：F:\\LoveAI_Portable\\LoveAI-v2\\data\\distill_20261026.jsonl
格式：{"user": "用户句", "assistant": "蛋卷的回复", "teacher": "qwen2.5-0.5b-q4km"}

使用：等线一续训 PID 17104 结束后再跑
  .workbuddy python teacher_generate.py --target 10000 --batch 100
"""
import argparse
import json
import os
import time
from pathlib import Path

_PROJECT_ROOT = Path(__file__).resolve().parents[3]
GGUF = str(_PROJECT_ROOT / "models_local" / "qwen2.5-0.5b-instruct-q4_k_m.gguf")
SEED_FILE = str(_PROJECT_ROOT / "data" / "train_v4.jsonl")  # 从现有数据抽 seed
OUT_FILE = str(_PROJECT_ROOT / "data" / "distill_20261026.jsonl")
PROMPT_TPL = """你是蛋卷，一个温柔体贴的恋爱陪伴 AI。用口语化、自然、关心人的语气回复用户。

先写一句"reason:"说明你为什么这么回（用户情绪是什么、你想达到什么效果），然后写"answer:"给出回复。

用户说：{user}
reason:"""


def load_seed_user_texts(path: str, n: int = 500) -> list[str]:
    """从现有训练集抽用户句当 seed"""
    users = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            try:
                obj = json.loads(line)
                text = obj.get("text", "")
                if "用户:" in text:
                    u = text.split("用户:")[-1].split("\n")[0].strip()
                    if len(u) >= 4:
                        users.append(u)
            except Exception:
                pass
            if len(users) >= n:
                break
    return users


def generate_one(llm, user: str) -> dict:
    """调 Qwen 生成一条回复（带 reason 字段，对应 90 条 #14）"""
    prompt = PROMPT_TPL.format(user=user)
    out = llm(prompt, max_tokens=150, temperature=0.8, stop=["用户:", "\n\n"])
    text = out["choices"][0]["text"].strip()
    # 解析 reason/answer
    reason = ""
    answer = text
    if "answer:" in text:
        parts = text.split("answer:")
        reason = parts[0].replace("reason:", "").strip()
        answer = parts[1].strip()
    return {"reason": reason, "answer": answer}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", type=int, default=10000)
    ap.add_argument("--batch", type=int, default=100)
    ap.add_argument("--seed-n", type=int, default=500)
    args = ap.parse_args()

    # 延迟 import，避免没装 llama_cpp 时崩
    try:
        from llama_cpp import Llama
    except ImportError:
        print("[FATAL] 未装 llama_cpp，pip install llama-cpp-python")
        return

    print(f"[加载] {GGUF}")
    llm = Llama(model_path=GGUF, n_ctx=512, n_threads=4, verbose=False)

    seeds = load_seed_user_texts(SEED_FILE, args.seed_n)
    print(f"[seed] 抽到 {len(seeds)} 条用户句")

    Path(OUT_FILE).parent.mkdir(parents=True, exist_ok=True)
    n_done = 0
    t0 = time.time()
    with open(OUT_FILE, "a", encoding="utf-8") as fout:
        while n_done < args.target:
            for seed in seeds:
                if n_done >= args.target:
                    break
                g = generate_one(llm, seed)
                reply = g["answer"]
                reason = g["reason"]
                if len(reply) < 6:
                    continue
                rec = {
                    "user": seed,
                    "assistant": reply,
                    "reason": reason,
                    "teacher": "qwen2.5-0.5b-q4km",
                }
                fout.write(json.dumps(rec, ensure_ascii=False) + "\n")
                fout.flush()
                n_done += 1
                if n_done % 50 == 0:
                    el = time.time() - t0
                    print(f"[{n_done}/{args.target}] {el:.0f}s, {n_done/el:.2f} it/s")

    print(f"[完成] {n_done} 条 → {OUT_FILE}")


if __name__ == "__main__":
    main()
