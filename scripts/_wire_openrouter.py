# -*- coding: utf-8 -*-
"""把 openrouter 现有凭据（env OPENROUTER_API_KEY）与已验证免费模型钉进 config.json 的
llm.free 段；同时把 pollinations 钉到实测可用模型（openai-fast/openai），丢弃过时的
llama(404)/mistral(402)。key 从 env 读，绝不打印明文。"""
import json, os, shutil, hashlib
from pathlib import Path

CFG = str(Path(__file__).resolve().parents[1] / "config.json")
KEY = os.environ.get("OPENROUTER_API_KEY", "")
assert KEY, "OPENROUTER_API_KEY env missing"

with open(CFG, "r", encoding="utf-8") as f:
    data = json.load(f)

llm = data.setdefault("llm", {})
free = llm.setdefault("free", {})

before_free = dict(free)
free["openrouter_key"] = KEY
free["openrouter_models"] = (
    "cohere/north-mini-code:free,"
    "liquid/lfm-2.5-2.6b:free,"
    "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free"
)
free["pollinations_models"] = "openai-fast,openai"

with open(CFG, "w", encoding="utf-8") as f:
    json.dump(data, f, ensure_ascii=False, indent=4)  # 项目用 4 空格缩进（原文件 indent=4 风格）

# 回读校验
with open(CFG, "r", encoding="utf-8") as f:
    chk = json.load(f)
got = chk["llm"]["free"]
print("OPENROUTER key written: present=%s tail4=%s" % (bool(got["openrouter_key"]), got["openrouter_key"][-4:]))
print("openrouter_models =", got["openrouter_models"])
print("pollinations_models =", got["pollinations_models"])
print("previous llm.free keys =", list(before_free.keys()) or "(空)")
print("new llm.free keys     =", list(got.keys()))
h = hashlib.sha1(open(CFG, "rb").read()).hexdigest().upper()
print("config.json new SHA1 =", h)
