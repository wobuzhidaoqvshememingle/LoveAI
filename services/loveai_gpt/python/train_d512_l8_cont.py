# -*- coding: utf-8 -*-
"""
train_d512_l8_cont.py - D512/L8 续训（step3000 → 10000）
- 从 d512_l8_step3000.pt 加载权重继续训练（原进程死于 step3700，无内存态可恢复，从最近 ckpt 恢复）
- 训练配置与 train_d512_l8.py 完全一致（V/D/L/N_HEAD/BLOCK/BATCH/LR/WD/DROPOUT/TOTAL/SAVE_EVERY/VAL_EVERY/VAL_BATCHES）
- val 划分复现原脚本（Random(42) 固定 shuffle），步进从 3001 起，独立记账 best_val
- 日志：F:\LoveAI_Portable\LoveAI-v2\_train_d512_cont.log（追加式）
"""
import torch
import torch.nn as nn
import json
import time
import random
from pathlib import Path

V = 4420; D = 512; L = 8; N_HEAD = 8; BLOCK = 384; BATCH = 4
LR = 3e-4; WD = 0.1; DROPOUT = 0.2
TOTAL = 10000; SAVE_EVERY = 1000; VAL_EVERY = 500; VAL_BATCHES = 20
RESUME_FROM = 3000
LOG = Path(r"F:\LoveAI_Portable\LoveAI-v2\_train_d512_cont.log")
PROJ = Path(r"F:\LoveAI_Portable\LoveAI-v2")
OUT_DIR = PROJ / "models/loveai_gpt"
DATA = PROJ / "data/training/all_training.jsonl"
TOK = PROJ / "models/loveai_gpt/tokenizer_char.json"
CKPT = OUT_DIR / "d512_l8_step3000.pt"


class GPT(nn.Module):
    def __init__(self):
        super().__init__()
        self.wte = nn.Embedding(V, D); self.wpe = nn.Embedding(BLOCK, D)
        layer = nn.TransformerEncoderLayer(D, N_HEAD, D * 4, dropout=DROPOUT, batch_first=True)
        self.h = nn.TransformerEncoder(layer, L); self.ln_f = nn.LayerNorm(D)
        self.lm_head = nn.Linear(D, V, bias=False); self.lm_head.weight = self.wte.weight

    def forward(self, x):
        B, T = x.shape
        pos = torch.arange(T, device=x.device).unsqueeze(0)
        h = self.wte(x) + self.wpe(pos)
        mask = torch.triu(torch.ones(T, T, device=x.device), diagonal=1).bool()
        return self.lm_head(self.ln_f(self.h(h, mask=mask)))


def log(msg):
    print(msg, flush=True)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(msg + "\n")


with open(TOK, "r", encoding="utf-8") as f:
    w2id = json.load(f)["stoi"]
data = []
with open(DATA, "r", encoding="utf-8") as f:
    for line in f:
        try:
            j = json.loads(line); txt = j.get("text", "")
            if len(txt.strip()) >= 10:
                data.append([w2id.get(c, 2) for c in txt][:BLOCK])
        except Exception:
            pass
rng = random.Random(42); idx = list(range(len(data))); rng.shuffle(idx)
n_val = int(len(data) * 0.05)
val_data = [data[i] for i in idx[:n_val]]
train_data = [data[i] for i in idx[n_val:]]
log(f"[data] train={len(train_data)} val={len(val_data)} (同 train_d512_l8.py 划分)")

model = GPT()
n_p = sum(p.numel() for p in model.parameters())
log(f"[model] {n_p / 1e6:.2f}M params")

sd = torch.load(CKPT, map_location="cpu", weights_only=False)
if "model_state_dict" in sd:
    sd = sd["model_state_dict"]
elif "state_dict" in sd:
    sd = sd["state_dict"]
missing, unexpected = model.load_state_dict(sd, strict=False)
if missing:
    log(f"[resume] FATAL missing keys: {missing[:5]}"); raise SystemExit(1)
log(f"[resume] loaded {CKPT.name} state_dict (missing={len(missing)} unexpected={len(unexpected)})")

opt = torch.optim.AdamW(model.parameters(), lr=LR, weight_decay=WD)
best_val = 99.0
t0 = time.time()
log(f"[start] resume from step {RESUME_FROM} → TOTAL {TOTAL}, LR={LR}, BATCH={BATCH}")

for step in range(RESUME_FROM + 1, TOTAL + 1):
    model.train()
    random.seed(step)
    bi = random.sample(range(len(train_data)), BATCH)
    xs = [train_data[i][:-1] for i in bi]; ys = [train_data[i][1:] for i in bi]
    ml = max(len(x) for x in xs)
    xt = torch.tensor([x + [0] * (ml - len(x)) for x in xs])
    yt = torch.tensor([y + [0] * (ml - len(y)) for y in ys])
    mt = torch.tensor([[1] * len(y) + [0] * (ml - len(y)) for y in ys], dtype=torch.float)
    logits = model(xt); B_, T_, V_ = logits.shape
    loss = nn.functional.cross_entropy(logits.view(-1, V_), yt.view(-1), reduction='none')
    loss = (loss.view(B_, T_) * mt).sum() / mt.sum().clamp(min=1)
    opt.zero_grad(); loss.backward(); opt.step()

    if step % 100 == 0:
        el = time.time() - t0
        log(f"step {step}: loss={loss.item():.4f} ({el / (step - RESUME_FROM):.2f}s/step since resume)")

    if step > 0 and step % VAL_EVERY == 0:
        model.eval(); vl = []
        for b in range(VAL_BATCHES):
            random.seed(step + b)
            vi = random.sample(range(len(val_data)), BATCH)
            xs2 = [val_data[i][:-1] for i in vi]; ys2 = [val_data[i][1:] for i in vi]
            ml2 = max(len(x) for x in xs2)
            xt2 = torch.tensor([x + [0] * (ml2 - len(x)) for x in xs2])
            yt2 = torch.tensor([y + [0] * (ml2 - len(y)) for y in ys2])
            mt2 = torch.tensor([[1] * len(y) + [0] * (ml2 - len(y)) for y in ys2], dtype=torch.float)
            with torch.no_grad():
                l = model(xt2); B2, T2, V2 = l.shape
                ll = nn.functional.cross_entropy(l.view(-1, V2), yt2.view(-1), reduction='none')
                vl.append(((ll.view(B2, T2) * mt2).sum() / mt2.sum().clamp(min=1)).item())
        v = sum(vl) / len(vl)
        log(f"  [val] step {step}: val={v:.4f} best={best_val:.4f}")
        if v < best_val:
            best_val = v
            log(f"  ** NEW BEST **")

    if step > 0 and step % SAVE_EVERY == 0:
        out = OUT_DIR / f"d512_l8_step{step}.pt"
        torch.save(model.state_dict(), out)
        log(f"[save] {out.name}")

log(f"=== done, best_val={best_val:.4f}, total_steps={TOTAL} ===")
