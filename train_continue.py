import torch, torch.nn as nn, json, time, random
from pathlib import Path

V=4420; D=512; L=8; N_HEAD=8; BLOCK=384; BATCH=4
LR=1e-4; WD=0.1; DROPOUT=0.2
TOTAL=2000; SAVE_EVERY=500; VAL_EVERY=250; VAL_BATCHES=20

PROJ = Path(r"F:\LoveAI_Portable\LoveAI-v2")
OUT_DIR = PROJ / "models/loveai_gpt"
DATA = PROJ / "data/training/all_training.jsonl"
TOK = PROJ / "models/loveai_gpt/tokenizer_char.json"
LOG = PROJ / "_train_d512_continue.log"
CKPT = OUT_DIR / "d512_l8_step10000.pt"  # 从这里继续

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

# 加载分词器
with open(TOK, "r", encoding="utf-8") as f: w2id = json.load(f)["stoi"]

# 加载训练数据
data = []
with open(DATA, "r", encoding="utf-8") as f:
    for line in f:
        try:
            j = json.loads(line); txt = j.get("text","")
            if len(txt.strip()) >= 10: data.append([w2id.get(c,2) for c in txt][:BLOCK])
        except: pass
rng = random.Random(42); idx = list(range(len(data))); rng.shuffle(idx)
n_val = int(len(data)*0.05)
val_data = [data[i] for i in idx[:n_val]]
train_data = [data[i] for i in idx[n_val:]]
log(f"[data] train={len(train_data)} val={len(val_data)}")

# 加载模型
model = GPT()
if CKPT.exists():
    model.load_state_dict(torch.load(CKPT, map_location='cpu'))
    log(f"[load] 从 checkpoint 继续：{CKPT.name}")
else:
    log(f"[warn] checkpoint 不存在，从头训练")

n_p = sum(p.numel() for p in model.parameters())
log(f"[model] {n_p/1e6:.2f}M params")
opt = torch.optim.AdamW(model.parameters(), lr=LR, weight_decay=WD)

best_val = 99.0; t0 = time.time()
start_step = 10000  # 从10000步开始

for step in range(TOTAL):
    global_step = start_step + step
    model.train()
    random.seed(global_step); bi = random.sample(range(len(train_data)), BATCH)
    xs = [train_data[i][:-1] for i in bi]; ys = [train_data[i][1:] for i in bi]
    ml = max(len(x) for x in xs)
    xt = torch.tensor([x+[0]*(ml-len(x)) for x in xs])
    yt = torch.tensor([y+[0]*(ml-len(y)) for y in ys])
    mt = torch.tensor([[1]*len(y)+[0]*(ml-len(y)) for y in ys], dtype=torch.float)
    logits = model(xt); B,T,V = logits.shape
    loss = nn.functional.cross_entropy(logits.view(-1,V), yt.view(-1), reduction='none')
    loss = (loss.view(B,T)*mt).sum()/mt.sum().clamp(min=1)
    opt.zero_grad(); loss.backward(); opt.step()

    if step % 100 == 0:
        el = time.time()-t0
        log(f"step {global_step}: loss={loss.item():.4f} ({el/(step+1):.2f}s/step)")

    if step > 0 and step % VAL_EVERY == 0:
        model.eval(); vl=[]
        for b in range(VAL_BATCHES):
            random.seed(global_step+b); vi = random.sample(range(len(val_data)), BATCH)
            xs2 = [val_data[i][:-1] for i in vi]; ys2 = [val_data[i][1:] for i in vi]
            ml2 = max(len(x) for x in xs2)
            xt2 = torch.tensor([x+[0]*(ml2-len(x)) for x in xs2])
            yt2 = torch.tensor([y+[0]*(ml2-len(y)) for y in ys2])
            mt2 = torch.tensor([[1]*len(y)+[0]*(ml2-len(y)) for y in ys2], dtype=torch.float)
            with torch.no_grad():
                l = model(xt2); B2,T2,V2 = l.shape
                ll = nn.functional.cross_entropy(l.view(-1,V2), yt2.view(-1), reduction='none')
                vl.append(((ll.view(B2,T2)*mt2).sum()/mt2.sum().clamp(min=1)).item())
        v = sum(vl)/len(vl)
        log(f"  [val] step {global_step}: val={v:.4f} best={best_val:.4f}")
        if v < best_val: best_val = v; log(f"  ** NEW BEST **")

    if step > 0 and step % SAVE_EVERY == 0:
        out = OUT_DIR/f"d512_l8_step{global_step}.pt"
        torch.save(model.state_dict(), out); log(f"[save] {out.name}")

log(f"=== done at step {start_step+TOTAL}, best_val={best_val:.4f} ===")
