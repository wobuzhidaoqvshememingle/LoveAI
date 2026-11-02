# train_v4_cont.py - 从 step3000 checkpoint 续训到 20000 步
import torch, torch.nn as nn, json, math, os, time, sys, random
from pathlib import Path

PROJ = Path(r"C:\Users\87433\Doubao\chats\2026-10-04\new-chat-28\LoveAI-v2")
OUT_DIR = PROJ / "models/loveai_gpt"
DATA = PROJ / "data/training/all_training.jsonl"
TOK = PROJ / "models/loveai_gpt/tokenizer_char.json"
LOG = PROJ / "_train_v4_cont.log"
CKPT_LOAD = OUT_DIR / "model_step3000_v4.pt"  # best checkpoint

V = 4420; D = 384; L = 6; N_HEAD = 6; BLOCK = 384
BATCH = 4; LR = 3e-4; WEIGHT_DECAY = 0.1; DROPOUT = 0.2
START_STEP = 3000; TOTAL_STEPS = 20000
SAVE_EVERY = 1000; PATIENCE = 8; VAL_EVERY = 200; VAL_BATCHES = 20
VAL_FRAC = 0.05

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
        return json.load(f)["stoi"]

def encode_char(text, w2id):
    return [w2id.get(c, 2) for c in text][:BLOCK]

def load_data(w2id):
    data = []
    with open(DATA, "r", encoding="utf-8") as f:
        for line in f:
            try:
                j = json.loads(line)
                txt = j.get("text", "") or j.get("input", "")
                if len(txt.strip()) >= 10:
                    data.append(encode_char(txt, w2id))
            except Exception: pass
    return data

def get_batch(data, step, offset=0):
    random.seed(step + offset)
    idx = random.sample(range(len(data)), min(BATCH, len(data)))
    xs, ys, masks = [], [], []
    for i in idx:
        seq = data[i][:BLOCK]
        xs.append(seq[:-1]); ys.append(seq[1:]); masks.append([1]*(len(seq)-1))
    ml = max(len(x) for x in xs)
    xs = [x+[0]*(ml-len(x)) for x in xs]
    ys = [y+[0]*(ml-len(y)) for y in ys]
    masks = [m+[0]*(ml-len(m)) for m in masks]
    return torch.tensor(xs), torch.tensor(ys), torch.tensor(masks, dtype=torch.float)

def masked_loss(logits, y, mask):
    B, T, V = logits.shape
    loss = nn.functional.cross_entropy(logits.view(-1, V), y.view(-1), reduction='none')
    loss = loss.view(B, T) * mask
    return loss.sum() / mask.sum().clamp(min=1)

@torch.no_grad()
def eval_val(model, val_data, step):
    model.eval(); losses = []
    for b in range(VAL_BATCHES):
        x, y, m = get_batch(val_data, step, offset=100000+b)
        losses.append(masked_loss(model(x), y, m).item())
    model.train()
    return sum(losses)/len(losses)

def log(msg):
    print(msg, flush=True)
    with open(LOG, "a", encoding="utf-8") as f: f.write(msg+"\n")

def main():
    log("=== train_v4_cont (resume from step3000) ===")
    log(f"torch={torch.__version__}")
    log(f"load ckpt: {CKPT_LOAD.name}")
    log(f"start={START_STEP}, target={TOTAL_STEPS}, patience={PATIENCE}")
    log(f"batch={BATCH}, lr={LR}, wd={WEIGHT_DECAY}, dropout={DROPOUT}")

    model = GPT()
    sd = torch.load(CKPT_LOAD, map_location="cpu", weights_only=False)
    model.load_state_dict(sd)
    log(f"[ckpt] loaded {CKPT_LOAD.name}")

    w2id = load_tokenizer()
    all_data = load_data(w2id)
    rng = random.Random(42); rng.shuffle(all_data)
    n_val = int(len(all_data)*VAL_FRAC)
    val_data = all_data[:n_val]; train_data = all_data[n_val:]
    log(f"[split] train={len(train_data)} val={len(val_data)}")

    opt = torch.optim.AdamW(model.parameters(), lr=LR, weight_decay=WEIGHT_DECAY)
    best_val = 4.2722  # step2800 best
    patience = 0
    t0 = time.time()
    for step in range(START_STEP, TOTAL_STEPS):
        model.train()
        x, y, m = get_batch(train_data, step)
        loss = masked_loss(model(x), y, m)
        opt.zero_grad(); loss.backward(); opt.step()
        if step % 100 == 0:
            dt = time.time()-t0; sps=(step-START_STEP+1)/dt
            log(f"step {step}: loss={loss.item():.4f} ({sps:.2f} it/s)")
        if step % VAL_EVERY == 0:
            vl = eval_val(model, val_data, step)
            log(f"  [val] step {step}: val={vl:.4f} best={best_val:.4f}")
            if vl < best_val: best_val=vl; patience=0
            else:
                patience+=1; log(f"  [patience] {patience}/{PATIENCE}")
                if patience >= PATIENCE:
                    log(f"  [early-stop] at step {step}"); break
        if step % SAVE_EVERY == 0:
            out = OUT_DIR/f"model_step{step}_v4.pt"
            torch.save(model.state_dict(), out); log(f"[save] {out.name}")
    log("=== done ===")

if __name__ == "__main__":
    if len(sys.argv)>1 and sys.argv[1]=="--dry-run":
        print("=== DRY RUN CONFIG ===")
        print(f"load: {CKPT_LOAD.name}")
        print(f"start step: {START_STEP}")
        print(f"target: {TOTAL_STEPS}")
        print(f"patience: {PATIENCE}")
        print(f"batch: {BATCH}")
        print(f"log: {LOG}")
        print(f"eta: {(TOTAL_STEPS-START_STEP)/2.1/3600:.1f} hours")
        print("=== DRY RUN DONE ===")
    else:
        main()
