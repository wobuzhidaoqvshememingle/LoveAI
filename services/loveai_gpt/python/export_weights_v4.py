# export_weights_v4.py - 把 v4 checkpoint 导出成 C 可读的 weights_c_v4.bin
# blob 顺序 = C 侧 load_weights_blob_v4() 解析顺序
# 训练完后跑这个
import torch, json, struct, argparse
from pathlib import Path

PROJ = Path(r"F:\LoveAI_Portable\LoveAI-v2")
CKPT_DIR = PROJ / "models/loveai_gpt"
OUT = CKPT_DIR / "weights_c_v4.bin"
TOK = CKPT_DIR / "tokenizer_char.json"

V = 4420; D = 384; L = 6; N_HEAD = 6; BLOCK = 384

# blob 张量顺序（C 侧逐块读）
TENSOR_ORDER = ["wte.weight", "wpe.weight"]
for i in range(L):
    TENSOR_ORDER += [
        f"h.layers.{i}.self_attn.in_proj_weight",
        f"h.layers.{i}.self_attn.in_proj_bias",
        f"h.layers.{i}.self_attn.out_proj.weight",
        f"h.layers.{i}.self_attn.out_proj.bias",
        f"h.layers.{i}.linear1.weight",
        f"h.layers.{i}.linear1.bias",
        f"h.layers.{i}.linear2.weight",
        f"h.layers.{i}.linear2.bias",
        f"h.layers.{i}.norm1.weight",
        f"h.layers.{i}.norm1.bias",
        f"h.layers.{i}.norm2.weight",
        f"h.layers.{i}.norm2.bias",
    ]
TENSOR_ORDER += ["ln_f.weight", "ln_f.bias"]

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--checkpoint", default=None, help="显式指定 checkpoint 路径")
    ap.add_argument("--out", default=None, help="输出 weights 路径（默认覆盖 weights_c_v4.bin）")
    args = ap.parse_args()

    global OUT
    if args.out:
        OUT = Path(args.out)

    # 找 checkpoint：显式指定优先，否则 glob step 系最新
    if args.checkpoint:
        ckpt = Path(args.checkpoint)
    else:
        ckpts = sorted(CKPT_DIR.glob("model_step*_v4.pt"))
        if not ckpts:
            print("no v4 checkpoint found"); return
        ckpt = ckpts[-1]
    print(f"[export] using {ckpt}")

    sd = torch.load(ckpt, map_location="cpu", weights_only=False)
    if "model_state_dict" in sd: sd = sd["model_state_dict"]
    elif "state_dict" in sd: sd = sd["state_dict"]

    # lm_head.weight 绑 wte.weight（weight tying），不重复导出
    if "lm_head.weight" in sd and "wte.weight" in sd:
        del sd["lm_head.weight"]

    with open(OUT, "wb") as f:
        # header: magic + V + D + L + BLOCK + num_tensors
        f.write(struct.pack("<6sIIIII", b"LV4W01", V, D, L, BLOCK, len(TENSOR_ORDER)))
        total = 24  # header bytes
        for name in TENSOR_ORDER:
            t = sd.get(name)
            if t is None:
                print(f"  MISSING: {name}")
                continue
            flat = t.flatten().numpy().astype("float32")
            n = flat.size
            f.write(struct.pack("<I", n))  # tensor length
            f.write(flat.tobytes())
            total += 4 + n * 4
            print(f"  {name}: {list(t.shape)} ({n} floats)")

    print(f"[export] wrote {OUT} ({total} bytes)")

if __name__ == "__main__":
    main()
