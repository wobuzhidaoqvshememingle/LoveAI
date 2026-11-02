# export_tokenizer_char.py - 把 tokenizer_char.json 导出成 vocab_char.txt（C 侧读）
import json
from pathlib import Path

PROJ = Path(__file__).resolve().parents[3]
TOK_IN = PROJ / "models/loveai_gpt/tokenizer_char.json"
TOK_OUT = PROJ / "models/loveai_gpt/vocab_char.txt"

with open(TOK_IN, "r", encoding="utf-8") as f:
    tok = json.load(f)

w2id = tok["stoi"]
with open(TOK_OUT, "w", encoding="utf-8") as f:
    for ch, id_ in sorted(w2id.items(), key=lambda x: x[1]):
        f.write(f"{ch}\t{id_}\n")

print(f"exported {len(w2id)} tokens to {TOK_OUT}")
