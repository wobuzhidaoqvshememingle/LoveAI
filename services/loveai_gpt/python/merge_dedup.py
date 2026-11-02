# -*- coding: utf-8 -*-
"""
合并去重：data/training/ 下 13 个 jsonl + external/external_all_dedup.jsonl
输出 all_training.jsonl，按 input+output 哈希去重，过滤短样本。
"""
import json, os, hashlib, glob

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
TRAIN_DIR = os.path.join(ROOT, "data", "training")
OUT_PATH = os.path.join(TRAIN_DIR, "all_training.jsonl")

def parse_text(text):
    """从 '用户: xxx\n蛋卷: yyy' 提取 input/output"""
    parts = text.split("蛋卷:")
    if len(parts) < 2:
        return None, None
    user_part = parts[0]
    # 去掉 "用户:" 前缀
    if "用户:" in user_part:
        user_part = user_part.split("用户:")[-1]
    output = parts[1].split("\n")[0].strip()
    inp = user_part.strip()
    return inp, output

def load_jsonl(path):
    items = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
                text = obj.get("text", "")
                if text:
                    items.append(text)
            except (json.JSONDecodeError, AttributeError):
                pass
    return items

# 1. 收集所有数据
all_texts = []

# 原有 13 个 jsonl（不包括 external 子目录和 all_training.jsonl 本身）
for p in sorted(glob.glob(os.path.join(TRAIN_DIR, "*.jsonl"))):
    name = os.path.basename(p)
    if name == "all_training.jsonl":
        continue
    items = load_jsonl(p)
    print(f"  {name}: {len(items)} 条")
    all_texts.extend(items)

# 外部数据
ext_path = os.path.join(TRAIN_DIR, "external", "external_all_dedup.jsonl")
if os.path.exists(ext_path):
    items = load_jsonl(ext_path)
    print(f"  external_all_dedup.jsonl: {len(items)} 条")
    all_texts.extend(items)

print(f"\n合并前总数: {len(all_texts)} 条")

# 2. 去重 + 过滤
seen = set()
kept = []
dup_count = 0
short_count = 0

for text in all_texts:
    inp, out = parse_text(text)
    if not inp or not out:
        short_count += 1
        continue
    if len(inp) < 4 or len(out) < 4:
        short_count += 1
        continue
    h = hashlib.md5((inp + "||" + out).encode("utf-8")).hexdigest()
    if h in seen:
        dup_count += 1
        continue
    seen.add(h)
    kept.append({"text": f"用户: {inp}\n蛋卷: {out}"})

print(f"去重掉: {dup_count} 条")
print(f"过滤掉(短样本): {short_count} 条")
print(f"最终保留: {len(kept)} 条")

# 3. 写出
with open(OUT_PATH, "w", encoding="utf-8") as f:
    for item in kept:
        f.write(json.dumps(item, ensure_ascii=False) + "\n")

print(f"\n已写出: {OUT_PATH}")
