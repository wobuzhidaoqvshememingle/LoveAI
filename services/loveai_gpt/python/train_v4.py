# train_v4.py - LoveAI GPT 从头训（字符级 tokenizer，masked loss）
import torch, torch.nn as nn, json, math, os, time, sys, random
from pathlib import Path

PROJ = Path(r"C:\Users\87433\Doubao\chats\2026-10-04\new-chat-28\LoveAI-v2")
OUT_DIR = PROJ / "models/loveai_gpt"
DATA = PROJ / "data/training/all_training.jsonl"
TOK = PROJ / "models/loveai_gpt/tokenizer_char.json"  # 字符级词表
LOG = PROJ / "_train_v4.log"

# Config
V = 4420  # 字符级词表大小
D = 384
L = 6
N_HEAD = 6
BLOCK = 384
BATCH = 4
LR = 3e-4
WEIGHT_DECAY = 0.1
DROPOUT = 0.2
TOTAL_STEPS = 20000
SAVE_EVERY = 1000
EARLY_STOP_PATIENCE = 3
VAL_FRAC = 0.05
VAL_EVERY = 100
VAL_BATCHES = 20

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
    w2id = tok.get("stoi", {})
    return w2id

def encode_char(text, w2id):
    """字符级编码：每个字符一个 token，不用 split"""
    return [w2id.get(c, 2) for c in text][:BLOCK]  # unk=2

def load_data(w2id):
    data = []
    with open(DATA, "r", encoding="utf-8") as f:
        for line in f:
            try:
                j = json.loads(line)
                txt = j.get("text", "") or j.get("input", "")
                if len(txt.strip()) >= 10:  # 按原始字符长度过滤
                    ids = encode_char(txt, w2id)
                    data.append(ids)
            except Exception: pass
    return data

def get_batch(data, step, offset=0):
    random.seed(step + offset)
    idx = random.sample(range(len(data)), min(BATCH, len(data)))
    xs, ys, masks = [], [], []
    for i in idx:
        seq = data[i][:BLOCK]
        x = seq[:-1]
        y = seq[1:]
        m = [1] * len(y)
        xs.append(x); ys.append(y); masks.append(m)
    max_len = max(len(x) for x in xs)
    xs = [x + [0]*(max_len-len(x)) for x in xs]
    ys = [y + [0]*(max_len-len(y)) for y in ys]
    masks = [m + [0]*(max_len-len(m)) for m in masks]
    return torch.tensor(xs), torch.tensor(ys), torch.tensor(masks, dtype=torch.float)

def masked_loss(logits, y, mask):
    B, T, V = logits.shape
    loss = nn.functional.cross_entropy(logits.view(-1, V), y.view(-1), reduction='none')
    loss = loss.view(B, T) * mask
    return loss.sum() / mask.sum().clamp(min=1)

@torch.no_grad()
def eval_val(model, val_data, step):
    model.eval()
    losses = []
    for b in range(VAL_BATCHES):
        x, y, m = get_batch(val_data, step, offset=100000+b)
        logits = model(x)
        losses.append(masked_loss(logits, y, m).item())
    model.train()
    return sum(losses) / len(losses)

def log(msg):
    print(msg, flush=True)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(msg + "\n")

def dry_run():
    """只加载数据+split+自检，不训练"""
    print("=== DRY RUN ===")
    w2id = load_tokenizer()
    print(f"[tok] loaded {len(w2id)} tokens from {TOK.name}")

    all_data = load_data(w2id)
    print(f"[data] {len(all_data)} samples")

    rng = random.Random(42)
    rng.shuffle(all_data)
    n_val = int(len(all_data) * VAL_FRAC)
    val_data = all_data[:n_val]
    train_data = all_data[n_val:]
    print(f"[split] train={len(train_data)} val={len(val_data)}")

    # leakage 自检
    train_set = set(tuple(x) for x in train_data)
    overlap = sum(1 for x in val_data if tuple(x) in train_set)
    print(f"[split-check] overlap={overlap}")

    # 前3条样例 token 数
    for i in range(3):
        print(f"  sample[{i}]: {len(train_data[i])} tokens, first 10 ids={train_data[i][:10]}")

    print("=== DRY RUN DONE ===")

def main():
    log("=== LoveAI Training v4 (char-level tokenizer, masked loss) ===")
    log(f"torch={torch.__version__}")
    log(f"weight_decay={WEIGHT_DECAY}, dropout={DROPOUT}, patience={EARLY_STOP_PATIENCE}")
    log(f"vocab={V}, tokenizer={TOK.name}")

    model = GPT()
    n_params = sum(p.numel() for p in model.parameters())
    log(f"[model] params={n_params/1e6:.2f}M (random init)")

    w2id = load_tokenizer()
    all_data = load_data(w2id)
    log(f"[data] {len(all_data)} samples")

    rng = random.Random(42)
    rng.shuffle(all_data)
    n_val = int(len(all_data) * VAL_FRAC)
    val_data = all_data[:n_val]
    train_data = all_data[n_val:]
    log(f"[split] train={len(train_data)} val={len(val_data)}")
    train_set = set(tuple(x) for x in train_data)
    overlap = sum(1 for x in val_data if tuple(x) in train_set)
    log(f"[split-check] overlap={overlap}")

    opt = torch.optim.AdamW(model.parameters(), lr=LR, weight_decay=WEIGHT_DECAY)
    best_val_loss = float("inf")
    patience_counter = 0

    t0 = time.time()
    for step in range(TOTAL_STEPS):
        model.train()
        x, y, m = get_batch(train_data, step)
        logits = model(x)
        loss = masked_loss(logits, y, m)
        opt.zero_grad()
        loss.backward()
        opt.step()

        if step < 10 or step % 100 == 0:
            dt = time.time() - t0
            sps = (step + 1) / dt if dt > 0 else 0
            log(f"step {step}: train_loss={loss.item():.4f} ({sps:.2f} it/s)")

        if step > 0 and step % VAL_EVERY == 0:
            vloss = eval_val(model, val_data, step)
            log(f"  [val] step {step}: val_loss={vloss:.4f} (best={best_val_loss:.4f})")
            if vloss < best_val_loss:
                best_val_loss = vloss
                patience_counter = 0
            else:
                patience_counter += 1
                if patience_counter >= EARLY_STOP_PATIENCE:
                    log(f"  [early-stop] STOPPED at step {step}")
                    break

        if step > 0 and step % SAVE_EVERY == 0:
            out = OUT_DIR / f"model_step{step}_v4.pt"
            torch.save(model.state_dict(), out)
            log(f"[save] {out}")

    log("=== done ===")

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--dry-run":
        dry_run()
    else:
        main()
