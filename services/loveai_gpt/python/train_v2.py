# train_v2.py - LoveAI GPT 训练脚本（从 step4000 继续到 15000）
import torch, torch.nn as nn, json, math, os, time, sys
from pathlib import Path

PROJ = Path(r"C:\Users\87433\Doubao\chats\2026-10-04\new-chat-28\LoveAI-v2")
CKPT = PROJ / "models/loveai_gpt/model_step4000.pt"
OUT_DIR = PROJ / "models/loveai_gpt"
DATA = PROJ / "data/training/all_training.jsonl"
TOK = PROJ / "models/loveai_gpt/tokenizer.json"

# Config
V = 8000
D = 384
L = 6
N_HEAD = 6
BLOCK = 384
BATCH = 4
LR = 3e-4
WARMUP = 1000
TOTAL_STEPS = 15000
SAVE_EVERY = 2000

class GPT(nn.Module):
    def __init__(self):
        super().__init__()
        self.wte = nn.Embedding(V, D)
        self.wpe = nn.Embedding(BLOCK, D)
        layer = nn.TransformerEncoderLayer(D, N_HEAD, D*4, batch_first=True)
        self.h = nn.TransformerEncoder(layer, L)
        self.ln_f = nn.LayerNorm(D)
        self.lm_head = nn.Linear(D, V, bias=False)
        self.lm_head.weight = self.wte.weight  # tie

    def forward(self, x):
        B, T = x.shape
        pos = torch.arange(T, device=x.device).unsqueeze(0)
        h = self.wte(x) + self.wpe(pos)
        mask = torch.triu(torch.ones(T, T, device=x.device), diagonal=1).bool()
        h = self.h(h, mask=mask)
        h = self.ln_f(h)
        return self.lm_head(h)

def load_tokenizer():
    with open(TOK, "r", encoding="utf-8") as f:
        tok = json.load(f)
    w2id = tok.get("stoi", tok.get("word2id", {}))
    print(f"[tok] vocab={len(w2id)}", flush=True)
    return w2id

def encode(text, w2id):
    # 简化：按空格分（实际应该 BPE）
    ids = [w2id.get(w, 1) for w in text.split()][:BLOCK]
    while len(ids) < BLOCK: ids.append(0)
    return ids

def load_data(w2id, max_n=0):
    data = []
    with open(DATA, "r", encoding="utf-8") as f:
        for i, line in enumerate(f):
            if max_n > 0 and i >= max_n: break
            try:
                j = json.loads(line)
                txt = j.get("text", "") or j.get("input", "")
                ids = encode(txt, w2id)
                if len(ids) >= BLOCK//2:
                    data.append(ids)
            except Exception: pass
            if i % 5000 == 0: print(f"[data] loaded {i}...", flush=True)
    print(f"[data] total {len(data)} samples", flush=True)
    return data

def get_batch(data, step):
    import random
    random.seed(step)
    idx = random.sample(range(len(data)), min(BATCH, len(data)))
    x = torch.tensor([data[i][:BLOCK] for i in idx])
    y = torch.tensor([data[i][1:BLOCK+1] if len(data[i])>BLOCK else data[i][1:BLOCK]+[0] for i in idx])
    return x, y

def main():
    print("=== LoveAI Training v2 ===")
    print(f"torch={torch.__version__}")

    model = GPT()
    n_params = sum(p.numel() for p in model.parameters())
    print(f"[model] params={n_params/1e6:.2f}M")

    # 加载 checkpoint
    start_step = 0
    if CKPT.exists():
        sd = torch.load(CKPT, map_location="cpu", weights_only=False)
        if "model_state_dict" in sd: sd = sd["model_state_dict"]
        elif "state_dict" in sd: sd = sd["state_dict"]
        # 删多余 key
        model_sd = model.state_dict()
        sd = {k:v for k,v in sd.items() if k in model_sd and v.shape==model_sd[k].shape}
        model.load_state_dict(sd, strict=False)
        start_step = 4000
        print(f"[ckpt] loaded step4000, matched {len(sd)} tensors")
    else:
        print(f"[ckpt] {CKPT} not found, start from 0")

    w2id = load_tokenizer()
    data = load_data(w2id)
    if not data:
        print("[data] empty, exit")
        return

    opt = torch.optim.AdamW(model.parameters(), lr=LR, weight_decay=0.1)
    loss_fn = nn.CrossEntropyLoss()

    t0 = time.time()
    for step in range(start_step, TOTAL_STEPS):
        x, y = get_batch(data, step)
        logits = model(x)
        loss = loss_fn(logits.view(-1, V), y.view(-1))
        opt.zero_grad()
        loss.backward()
        opt.step()

        if step < 10 or step % 100 == 0:
            dt = time.time() - t0
            sps = (step - start_step + 1) / dt if dt > 0 else 0
            print(f"step {step}: loss={loss.item():.4f} ({sps:.2f} it/s)")

        if step > 0 and step % SAVE_EVERY == 0:
            out = OUT_DIR / f"model_step{step}.pt"
            torch.save({"model_state_dict": model.state_dict()}, out)
            print(f"[save] {out}")

    print("=== done ===")

if __name__ == "__main__":
    main()
