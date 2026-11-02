# inspect_data.py - 字符级 tokenizer 数据自检
import json
from pathlib import Path
from collections import Counter

# 2026-10-27 修复：原硬编码 C 盘旧会话路径（2026-10-04 new-chat-28，已迁移 F 盘）。
# 改为从脚本位置自动推导项目根（services\loveai_gpt\python\ → 上 4 级 = 项目根），
# 并支持 LOVEAI_PROJ 环境变量覆盖。
import os
_hint = os.environ.get("LOVEAI_PROJ", "")
PROJ = Path(_hint) if _hint else Path(__file__).resolve().parent.parent.parent.parent
DATA = PROJ / "data/training/all_training.jsonl"
TOK_OUT = PROJ / "models/loveai_gpt/tokenizer_char.json"


def main():
    # 1. 读数据
    raw = []
    with open(DATA, "r", encoding="utf-8") as f:
        for line in f:
            try:
                j = json.loads(line)
                txt = j.get("text", "") or j.get("input", "")
                if len(txt) >= 10:  # 真实字符长度 >= 10
                    raw.append(txt)
            except (json.JSONDecodeError, AttributeError): pass

    print(f"=== 数据自检 ===")
    print(f"有效数据（len>=10字符）: {len(raw)} 条")

    # 2. 字符长度统计
    lens = [len(t) for t in raw]
    lens.sort()
    n = len(lens)
    print(f"长度: min={lens[0]}, median={lens[n//2]}, max={lens[-1]}, mean={sum(lens)/n:.0f}")

    # 3. 字符级词表
    char_count = Counter()
    for t in raw:
        for c in t:
            char_count[c] += 1

    # 特殊token: pad=0, eos=1, unk=2
    # 常用字符 top N
    vocab = {"<pad>": 0, "<eos>": 1, "<unk>": 2}
    for ch, cnt in char_count.most_common(7997):  # 8000-3=7997
        vocab[ch] = len(vocab)

    print(f"词表大小: {len(vocab)}")
    print(f"  最高频字符: {char_count.most_common(10)}")

    # 4. 打印3条样本的字符级切分
    print(f"\n=== 3条样本（字符级）===")
    for i in [0, len(raw)//2, len(raw)-1]:
        t = raw[i]
        chars = list(t)[:30]
        print(f"  [{i}] len={len(t)} chars: {''.join(chars)}...")

    # 5. 保存字符级 tokenizer
    with open(TOK_OUT, "w", encoding="utf-8") as f:
        json.dump({"stoi": vocab, "itos": {v: k for k, v in vocab.items()}}, f, ensure_ascii=False, indent=1)
    print(f"\n[tok] saved {TOK_OUT} ({len(vocab)} tokens)")


if __name__ == "__main__":
    main()
