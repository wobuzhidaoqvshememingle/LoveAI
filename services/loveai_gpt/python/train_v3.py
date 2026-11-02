# train_v3.py - LoveAI GPT 重训（weight_decay=0.1, dropout=0.2, early stopping on VAL loss）
# v3.1 修复：真 train/val split（95/5），early stopping 看 val loss
import torch, torch.nn as nn, json, math, os, time, sys, random
from pathlib import Path

PROJ = Path(r"C:\Users\87433\Doubao\chats\2026-10-04\new-chat-28\LoveAI-v2")
CKPT = PROJ / "models/loveai_gpt/model_step4000.pt"
OUT_DIR = PROJ / "models/loveai_gpt"
DATA = PROJ / "data/training/all_training.jsonl"
TOK = PROJ / "models/loveai_gpt/tokenizer.json"
LOG = PROJ / "_train_v3.log"

# Config
V = 8000
D = 384
L = 6
N_HEAD = 6
BLOCK = 384
BATCH = 4
LR = 3e-4
WEIGHT_DECAY = 0.1
DROPOUT = 0.2
TOTAL_STEPS = 10000
SAVE_EVERY = 1000
EARLY_STOP_PATIENCE = 3  # val loss 连续 3 次上升就停
VAL_FRAC = 0.05          # 5% 做验证集
VAL_EVERY = 100          # 每 100 步算一次 val loss
VAL_BATCHES = 20         # val 平均过 20 个 batch

class GPT(nn.Module):
    def __init__(self):
        super().__init__()
        self.wte = nn.Embedding(V, D)
        self.wpe = nn.Embedding(BLOCK, D)
        layer = nn.TransformerEncoderLayer(D, N_HEAD, D*4, dropout=DROPOUT, batch_first=True)
        self.h = nn.TransformerEncoder(layer, L)
        self.ln_f = nn.LayerNorm(D)
        self.lm_head = nn.Linear(D, V, bias=False)
        self.lm_head.weight = self.wte.weight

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
    return w2id

def encode(text, w2id):
    ids = [w2id.get(w, 1) for w in text.split()][:BLOCK]
    while len(ids) < BLOCK: ids.append(0)
    return ids

def load_data(w2id):
    data = []
    with open(DATA, "r", encoding="utf-8") as f:
        for line in f:
            try:
                j = json.loads(line)
                txt = j.get("text", "") or j.get("input", "")
                ids = encode(txt, w2id)
                if len(ids) >= BLOCK//2:
                    data.append(ids)
            except Exception: pass
    return data

def get_batch(data, step, offset=0):
    random.seed(step + offset)
    idx = random.sample(range(len(data)), min(BATCH, len(data)))
    x = torch.tensor([data[i][:BLOCK] for i in idx])
    y = torch.tensor([data[i][1:BLOCK+1] if len(data[i])>BLOCK else data[i][1:BLOCK]+[0] for i in idx])
    return x, y

@torch.no_grad()
def eval_val(model, val_data, step):
    model.eval()
    losses = []
    for b in range(VAL_BATCHES):
        x, y = get_batch(val_data, step, offset=100000+b)
        logits = model(x)
        loss = nn.CrossEntropyLoss()(logits.view(-1, V), y.view(-1))
        losses.append(loss.item())
    model.train()
    return sum(losses) / len(losses)

def log(msg):
    print(msg, flush=True)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(msg + "\n")

def main():
    log("=== LoveAI Training v3.1 (anti-overfit, real val split) ===")
    log(f"torch={torch.__version__}")
    log(f"weight_decay={WEIGHT_DECAY}, dropout={DROPOUT}, patience={EARLY_STOP_PATIENCE}")
    log(f"val_frac={VAL_FRAC}, val_every={VAL_EVERY}, val_batches={VAL_BATCHES}")

    model = GPT()
    n_params = sum(p.numel() for p in model.parameters())
    log(f"[model] params={n_params/1e6:.2f}M")

    start_step = 0
    if CKPT.exists():
        sd = torch.load(CKPT, map_location="cpu", weights_only=False)
        if "model_state_dict" in sd: sd = sd["model_state_dict"]
        elif "state_dict" in sd: sd = sd["state_dict"]
        model_sd = model.state_dict()
        sd = {k:v for k,v in sd.items() if k in model_sd and v.shape==model_sd[k].shape}
        model.load_state_dict(sd, strict=False)
        start_step = 4000
        log(f"[ckpt] loaded step4000, matched {len(sd)} tensors")

    w2id = load_tokenizer()
    all_data = load_data(w2id)
    log(f"[data] {len(all_data)} total samples")

    # 真 train/val split（固定随机种子保证可复现）
    rng = random.Random(42)
    rng.shuffle(all_data)
    n_val = int(len(all_data) * VAL_FRAC)
    val_data = all_data[:n_val]
    train_data = all_data[n_val:]
    log(f"[split] train={len(train_data)} val={len(val_data)}")

    opt = torch.optim.AdamW(model.parameters(), lr=LR, weight_decay=WEIGHT_DECAY)
    loss_fn = nn.CrossEntropyLoss()

    # early stopping on VAL loss
    best_val_loss = float("inf")
    patience_counter = 0

    t0 = time.time()
    for step in range(start_step, TOTAL_STEPS):
        model.train()
        x, y = get_batch(train_data, step)
        logits = model(x)
        loss = loss_fn(logits.view(-1, V), y.view(-1))
        opt.zero_grad()
        loss.backward()
        opt.step()

        if step < 10 or step % 100 == 0:
            dt = time.time() - t0
            sps = (step - start_step + 1) / dt if dt > 0 else 0
            log(f"step {step}: train_loss={loss.item():.4f} ({sps:.2f} it/s)")

        # 每 VAL_EVERY 步算 val loss
        if step > 0 and step % VAL_EVERY == 0:
            vloss = eval_val(model, val_data, step)
            log(f"  [val] step {step}: val_loss={vloss:.4f} (best={best_val_loss:.4f})")
            if vloss < best_val_loss:
                best_val_loss = vloss
                patience_counter = 0
            else:
                patience_counter += 1
                log(f"  [early-stop] patience={patience_counter}/{EARLY_STOP_PATIENCE} (val went up)")
                if patience_counter >= EARLY_STOP_PATIENCE:
                    log(f"  [early-stop] STOPPED at step {step}, val loss rising 3x")
                    break

        if step > 0 and step % SAVE_EVERY == 0:
            out = OUT_DIR / f"model_step{step}_v3.pt"
            torch.save(model.state_dict(), out)
            log(f"[save] {out}")

    log("=== done ===")

if __name__ == "__main__":
    main()
