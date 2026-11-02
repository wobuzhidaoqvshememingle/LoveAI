# tools/train_continue.py - 从 step4000 继续训
import torch, json, os
from pathlib import Path
print("=== LoveAI Training Continue ===")
print(f"torch={torch.__version__}")
ckpt = "models/loveai_gpt/model_step4000.pt"
if os.path.exists(ckpt):
    sd = torch.load(ckpt, map_location="cpu", weights_only=False)
    print(f"loaded {ckpt}, keys={len(sd) if hasattr(sd,'__len__') else 'n/a'}")
else:
    print(f"NO CHECKPOINT at {ckpt}")
print("train script ready (needs full model code)")
