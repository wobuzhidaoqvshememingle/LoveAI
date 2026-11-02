# -*- coding: utf-8 -*-
"""
export_weights_v4_cfg.py - 通宵活F 收尾：把 D512/L8 checkpoint 导出为 C 可读 weights bin
- 维度从 models/loveai_gpt/config_d512_l8.json 读取（不再硬编码 D384/L6）
- blob 顺序与 C 侧 test_gpt_c_cfg.c load_weights() 解析顺序一致（76/100 tensors）
- 用法：python export_weights_v4_cfg.py --checkpoint d512_l8_step3000.pt [--out weights_c_d512_l8.bin]
"""
import argparse
import json
import struct
from pathlib import Path

import torch

PROJ = Path(r"F:\LoveAI_Portable\LoveAI-v2")
CKPT_DIR = PROJ / "models" / "loveai_gpt"
CONFIG = CKPT_DIR / "config_d512_l8.json"


def load_cfg(path: Path) -> dict:
    with open(path, "r", encoding="utf-8") as f:
        cfg = json.load(f)
    return cfg


def build_tensor_order(L: int) -> list:
    order = ["wte.weight", "wpe.weight"]
    for i in range(L):
        order += [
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
    order += ["ln_f.weight", "ln_f.bias"]
    return order


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--checkpoint", default=None, help="checkpoint 路径（默认 d512_l8 最新 step）")
    ap.add_argument("--out", default=None, help="输出 weights 路径（默认 weights_c_d512_l8.bin）")
    ap.add_argument("--config", default=str(CONFIG), help="config json 路径")
    args = ap.parse_args()

    cfg = load_cfg(Path(args.config))
    V, D, L, N_HEAD, BLOCK = (cfg["V"], cfg["D"], cfg["L"],
                              cfg["N_HEAD"], cfg["BLOCK"])
    print(f"[cfg] {args.config}: V={V} D={D} L={L} N_HEAD={N_HEAD} BLOCK={BLOCK}")

    if args.checkpoint:
        ckpt = Path(args.checkpoint)
    else:
        ckpts = sorted(CKPT_DIR.glob("d512_l8_step*.pt"))
        if not ckpts:
            print("no d512_l8 checkpoint found")
            return 1
        ckpt = ckpts[-1]
    print(f"[export] using {ckpt}")

    out = Path(args.out) if args.out else CKPT_DIR / "weights_c_d512_l8.bin"

    sd_raw = torch.load(ckpt, map_location="cpu", weights_only=False)
    if "model_state_dict" in sd_raw:
        sd = sd_raw["model_state_dict"]
    elif "state_dict" in sd_raw:
        sd = sd_raw["state_dict"]
    else:
        sd = sd_raw
    if "lm_head.weight" in sd and "wte.weight" in sd:
        del sd["lm_head.weight"]

    order = build_tensor_order(L)
    missing = [n for n in order if n not in sd]
    if missing:
        print(f"FATAL: {len(missing)} 个张量缺失（不导出残缺文件）: {missing[:5]}")
        return 1

    with open(out, "wb") as f:
        f.write(struct.pack("<6sIIIII", b"LV4W01", V, D, L, BLOCK, len(order)))
        total = 24
        for name in order:
            t = sd[name]
            flat = t.flatten().numpy().astype("float32")
            n = flat.size
            f.write(struct.pack("<I", n))
            f.write(flat.tobytes())
            total += 4 + n * 4
            print(f"  {name}: {list(t.shape)} ({n} floats)")
    print(f"[export] wrote {out} ({total} bytes, {len(order)} tensors)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
