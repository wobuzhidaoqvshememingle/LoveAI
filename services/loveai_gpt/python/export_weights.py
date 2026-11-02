"""export_weights.py - 把 Python torch checkpoint 导出成 C 版 .bin"""
import torch, struct, sys, os
from pathlib import Path
proj = str(Path(__file__).resolve().parents[3])
ckpt = os.path.join(proj, "models/loveai_gpt/model_step4000.pt")
out  = os.path.join(proj, "models/loveai_gpt/weights_c.bin")
sd = torch.load(ckpt, map_location="cpu", weights_only=False)
if "model_state_dict" in sd: sd = sd["model_state_dict"]
elif "state_dict" in sd: sd = sd["state_dict"]
print("keys:", list(sd.keys())[:20])
with open(out, "wb") as f:
    for k in sorted(sd.keys()):
        t = sd[k].cpu().numpy().astype("float32")
        f.write(struct.pack("<I", t.size))
        f.write(t.tobytes())
        print(f"  {k}: {t.shape}")
print(f"OK -> {out} ({os.path.getsize(out)} bytes)")
