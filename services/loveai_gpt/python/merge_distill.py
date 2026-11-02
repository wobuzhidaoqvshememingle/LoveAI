# -*- coding: utf-8 -*-
"""
merge_distill.py — 增量合并 distill 蒸馏数据到训练池

用法：
  python merge_distill.py \\
    --src F:\\LoveAI_Portable\\LoveAI-v2\\data\\distill_20261026.jsonl \\
    --dst F:\\LoveAI_Portable\\LoveAI-v2\\data\\train_v4.jsonl

规则：
  - 按行追加，不重写已有数据
  - 按 (user, assistant) 去重，跳过已存在的
  - 清洗：跳过 <6 字 assistant / 空 user
"""
import argparse
import json
from pathlib import Path


def load_existing_pairs(path: str) -> set:
    pairs = set()
    if not Path(path).exists():
        return pairs
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            try:
                obj = json.loads(line)
                text = obj.get("text", "")
                if "用户:" in text and "蛋卷:" in text:
                    u = text.split("用户:")[-1].split("蛋卷:")[0].strip()
                    a = text.split("蛋卷:")[-1].strip()
                    pairs.add((u, a))
            except Exception:
                pass
    return pairs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True)
    ap.add_argument("--dst", required=True)
    args = ap.parse_args()

    existing = load_existing_pairs(args.dst)
    print(f"[已有] {len(existing)} 对")

    added = 0
    skipped = 0
    Path(args.dst).parent.mkdir(parents=True, exist_ok=True)
    with open(args.src, "r", encoding="utf-8") as fin, open(args.dst, "a", encoding="utf-8") as fout:
        for line in fin:
            try:
                obj = json.loads(line)
                u = obj.get("user", "").strip()
                a = obj.get("assistant", "").strip()
                if len(u) < 3 or len(a) < 6:
                    skipped += 1
                    continue
                if (u, a) in existing:
                    skipped += 1
                    continue
                rec = {"text": f"用户: {u}\n蛋卷: {a}"}
                fout.write(json.dumps(rec, ensure_ascii=False) + "\n")
                existing.add((u, a))
                added += 1
            except Exception:
                skipped += 1
    print(f"[追加] {added} 条 / 跳过 {skipped} 条 → {args.dst}")


if __name__ == "__main__":
    main()
