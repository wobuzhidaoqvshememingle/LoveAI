# infer_v3.py - LoveAI GPT 推理（完整自回归 greedy decode loop）
import torch, torch.nn as nn, json, sys
from pathlib import Path

PROJ = Path(r"C:\Users\87433\Doubao\chats\2026-10-04\new-chat-28\LoveAI-v2")
CKPT = PROJ / "models/loveai_gpt/model_step5000_v3.pt"
TOK = PROJ / "models/loveai_gpt/tokenizer.json"

V = 8000; D = 384; L = 6; N_HEAD = 6; BLOCK = 384

class GPT(nn.Module):
    def __init__(self):
        super().__init__()
        self.wte = nn.Embedding(V, D)
        self.wpe = nn.Embedding(BLOCK, D)
        layer = nn.TransformerEncoderLayer(D, N_HEAD, D*4, dropout=0.0, batch_first=True)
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
    id2w = {v: k for k, v in w2id.items()}
    return w2id, id2w

def main():
    print(f"torch={torch.__version__}")
    w2id, id2w = load_tokenizer()
    print(f"[tok] vocab={len(w2id)}")

    model = GPT()
    sd = torch.load(CKPT, map_location="cpu", weights_only=False)
    if "model_state_dict" in sd: sd = sd["model_state_dict"]
    elif "state_dict" in sd: sd = sd["state_dict"]
    model_sd = model.state_dict()
    sd = {k:v for k,v in sd.items() if k in model_sd and v.shape==model_sd[k].shape}
    model.load_state_dict(sd, strict=False)
    model.eval()
    print(f"[ckpt] loaded {CKPT.name}, matched {len(sd)} tensors")

    # 5 条测试句
    tests = [
        "你好 在吗",
        "今天好累啊",
        "你在干嘛",
        "我们周末去看电影吧",
        "我想你了",
    ]

    for prompt in tests:
        # encode
        ids = [w2id.get(w, 1) for w in prompt.split()][:BLOCK]
        while len(ids) < BLOCK: ids.append(0)
        x = torch.tensor([ids])

        # 完整自回归 greedy decode loop（跳过 pad，取 top1 非 pad）
        generated = []
        with torch.no_grad():
            for step in range(50):
                logits = model(x)
                # 把 pad(0) 和 unk(1) 的 logit 压下去，强制生成有意义的 token
                logits[0, -1, 0] = -1e9
                logits[0, -1, 1] = -1e9
                next_id = logits[0, -1].argmax().item()
                if step < 3:
                    top5 = torch.topk(logits[0, -1], 5).indices.tolist()
                    print(f"    step{step}: next_id={next_id} ('{id2w.get(next_id,'?')}'), top5={[(t, id2w.get(t,'?')) for t in top5]}")
                generated.append(next_id)
                ids = ids[1:] + [next_id]
                x = torch.tensor([ids])

        out_text = " ".join([id2w.get(i, "?") for i in generated])
        print(f"\n[输入] {prompt}")
        print(f"[输出] {out_text}")

if __name__ == "__main__":
    main()
