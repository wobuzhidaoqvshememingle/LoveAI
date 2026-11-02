# train_v4_rpe.py - 用 RPE sampler + ZPD 课程 + 超量恢复节奏的续训脚本
import torch, torch.nn as nn, json, time, sys, os
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from sampler_rpe import RPEIntervalSampler, OverrecoverySchedule

PROJ = Path(r"F:\LoveAI_Portable\LoveAI-v2")
OUT_DIR = PROJ / "models/loveai_gpt"
DATA = PROJ / "data/training/all_training.jsonl"
TOK = PROJ / "models/loveai_gpt/tokenizer_char.json"
LOG = PROJ / "_train_rpe.log"
CKPT_LOAD = OUT_DIR / "model_step10000_v4.pt"

V=4420; D=384; L=6; N_HEAD=6; BLOCK=384; BATCH=4
LR=3e-4; WEIGHT_DECAY=0.1; DROPOUT=0.2
TOTAL=2000; SAVE_EVERY=500; VAL_EVERY=100; VAL_BATCHES=20; VAL_FRAC=0.05

class GPT(nn.Module):
    def __init__(self):
        super().__init__()
        self.wte = nn.Embedding(V, D); self.wpe = nn.Embedding(BLOCK, D)
        layer = nn.TransformerEncoderLayer(D, N_HEAD, D*4, dropout=DROPOUT, batch_first=True)
        self.h = nn.TransformerEncoder(layer, L); self.ln_f = nn.LayerNorm(D)
        self.lm_head = nn.Linear(D, V, bias=False); self.lm_head.weight = self.wte.weight
    def forward(self, x):
        B,T = x.shape
        pos = torch.arange(T, device=x.device).unsqueeze(0)
        h = self.wte(x) + self.wpe(pos)
        mask = torch.triu(torch.ones(T,T,device=x.device), diagonal=1).bool()
        return self.lm_head(self.ln_f(self.h(h, mask=mask)))

def log(msg):
    print(msg, flush=True)
    with open(LOG, "a", encoding="utf-8") as f: f.write(msg+"\n")

def main():
    log("=== train_v4_rpe (RPE+ZPD+overrecovery) ===")
    model = GPT()
    model.load_state_dict(torch.load(CKPT_LOAD, map_location="cpu", weights_only=False))
    log(f"[ckpt] {CKPT_LOAD.name}")

    with open(TOK, "r", encoding="utf-8") as f: w2id = json.load(f)["stoi"]
    data, texts = [], []
    with open(DATA, "r", encoding="utf-8") as f:
        for line in f:
            try:
                j = json.loads(line); txt = j.get("text","") or j.get("input","")
                if len(txt.strip()) >= 10:
                    data.append([w2id.get(c,2) for c in txt][:BLOCK])
                    texts.append(txt)
            except Exception: pass

    # split
    import random
    rng = random.Random(42); idx = list(range(len(data))); rng.shuffle(idx)
    n_val = int(len(data)*VAL_FRAC)
    val_idx = idx[:n_val]; train_idx = idx[n_val:]
    train_data = [data[i] for i in train_idx]
    train_texts = [texts[i] for i in train_idx]
    val_data = [data[i] for i in val_idx]
    log(f"[split] train={len(train_data)} val={len(val_data)}")

    # RPE sampler
    sampler = RPEIntervalSampler(train_data, seed=42, texts=train_texts)
    schedule = OverrecoverySchedule(train_days=5, rest_days=1)
    opt = torch.optim.AdamW(model.parameters(), lr=LR, weight_decay=WEIGHT_DECAY)

    best_val = 3.3907  # 短训破 best
    t0 = time.time()
    for step in range(TOTAL):
        epoch = step // 100  # 100步=1 epoch
        # RPE采样
        batch = sampler.sample_batch(BATCH, epoch=epoch)
        xs, ys, ms = [], [], []
        for s in batch:
            xs.append(s[:-1]); ys.append(s[1:]); ms.append([1]*(len(s)-1))
        ml = max(len(x) for x in xs)
        xs = torch.tensor([x+[0]*(ml-len(x)) for x in xs])
        ys = torch.tensor([y+[0]*(ml-len(y)) for y in ys])
        ms = torch.tensor([m+[0]*(ml-len(m)) for m in ms], dtype=torch.float)

        # LR schedule (超量恢复)
        lr = LR * schedule.lr_multiplier(epoch)
        for g in opt.param_groups: g['lr'] = lr

        model.train()
        logits = model(xs)
        B,T,V = logits.shape
        loss = nn.functional.cross_entropy(logits.view(-1,V), ys.view(-1), reduction='none')
        loss = (loss.view(B,T)*ms).sum()/ms.sum().clamp(min=1)
        opt.zero_grad(); loss.backward(); opt.step()

        if step % 50 == 0:
            log(f"step {step}: loss={loss.item():.4f} lr={lr:.2e} rest={schedule.is_rest_day(epoch)}")

        if step > 0 and step % VAL_EVERY == 0:
            model.eval(); vl=[]
            for b in range(VAL_BATCHES):
                random.seed(step+b)
                vi = random.sample(range(len(val_data)), BATCH)
                xs2 = [val_data[i][:-1] for i in vi]
                ys2 = [val_data[i][1:] for i in vi]
                ml2 = max(len(x) for x in xs2)
                xt = torch.tensor([x+[0]*(ml2-len(x)) for x in xs2])
                yt = torch.tensor([y+[0]*(ml2-len(y)) for y in ys2])
                mt = torch.tensor([[1]*len(y)+[0]*(ml2-len(y)) for y in ys2], dtype=torch.float)
                with torch.no_grad():
                    l = model(xt); B2,T2,V2 = l.shape
                    ll = nn.functional.cross_entropy(l.view(-1,V2), yt.view(-1), reduction='none')
                    vl.append(((ll.view(B2,T2)*mt).sum()/mt.sum().clamp(min=1)).item())
            v = sum(vl)/len(vl)
            log(f"  [val] step {step}: val={v:.4f} best={best_val:.4f}")
            if v < best_val: best_val = v; log(f"  ** NEW BEST **")

        if step > 0 and step % SAVE_EVERY == 0:
            out = OUT_DIR/f"model_step{step}_rpe.pt"
            torch.save(model.state_dict(), out); log(f"[save] {out.name}")

    log(f"=== done, best_val={best_val:.4f} ===")

if __name__ == "__main__":
    main()
