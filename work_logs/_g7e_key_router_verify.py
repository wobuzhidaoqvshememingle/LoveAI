# -*- coding: utf-8 -*-
"""G7e-1：验证 nvidia_key 走 _resolve_key_ref 三形态（@file/env:/字面量）。"""
import sys, os
sys.path.insert(0, os.path.abspath("."))
from services.free_model_router import FreeModelRouter as F

R = F._resolve_key_ref

# 1) @file
path = os.path.abspath("work_logs/_g7e_tmp_nvidia.key")
open(path, "w", encoding="utf-8").write("nvapi-SUPERSECRETNVIDIA1111")
rel = os.path.relpath(path, os.path.abspath(".")).replace("\\", "/")
v1 = R(f"@{rel}")
print("[1] @file  -> resolved tail4:", v1[-4:], "期望 1111")

# 2) env:
os.environ["G7E_NV_TEST"] = "nvapi-envvarKEY2222"
v2 = R("env:G7E_NV_TEST")
print("[2] env:   -> resolved tail4:", v2[-4:], "期望 2222")

# 3) 裸字面量（向后兼容）
v3 = R("nvapi-literal3333")
print("[3] 字面量 -> resolved tail4:", v3[-4:], "期望 3333")

# 4) 坏@file -> 空（fail-soft）
v4 = R("@no_such_dir_xyz/no.key")
print("[4] 坏@file -> resolved:", repr(v4), "期望 ''")

# 5) 真实构造 router：nvidia_key=@file，关自动目录/白名单，确认 nvidia 候选带解析后 key
r = F({"llm.free.auto_catalog": False,
       "llm.free.include_ollama": False,
       "llm.free.nvidia_key": f"@{rel}",
       "llm.free.nvidia_models": "foo-model",
       "llm.free.trusted_models": "nvidia:foo-model"})
nv = [c for c in r.candidates() if c.provider == "nvidia"]
print("[5] router nvidia 候选数:", len(nv), "key tail4:",
      sorted({c.api_key[-4:] for c in nv}), "期望 1111")
os.remove(path)
print("DONE")
