# -*- coding: utf-8 -*-
"""
活E：38122 行训练数据全量深度清洗+统计（通宵任务包）
- 统计：总数/去重/空行/坏JSON/最短10条/最长10条/长度分布(<20,20-100,100-500,>500)/高频50词
- 清洗：坏JSON 丢弃、text 字段提取、空 text 丢弃 → all_training_cleaned.jsonl
- 报告：data/data_clean_report_20261027.md（所有数字真实，来自本次运行）
- 输出：SHA1（原始+清洗后）
"""
import hashlib
import json
import re
import sys
from pathlib import Path

PROJ = Path(r"F:\LoveAI_Portable\LoveAI-v2")
SRC = PROJ / "data" / "training" / "all_training.jsonl"
CLEAN = PROJ / "data" / "training" / "all_training_cleaned.jsonl"
REPORT = PROJ / "data" / "data_clean_report_20261027.md"

# ---- 分词：jieba 优先，无则按中英文混排 split ----
try:
    import jieba  # type: ignore
    def tokenize(t):
        return [w.strip() for w in jieba.cut(t) if w.strip()]
    TOKENIZER = "jieba"
except ImportError:
    def tokenize(t):
        return [w for w in re.split(r"[\s，。！？、；：“”‘’（）()\[\]【】\n:：,.!?;]", t) if w]
    TOKENIZER = "split"


def sha1(p: Path) -> str:
    h = hashlib.sha1()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest().upper()


def main():
    raw_lines = SRC.read_text(encoding="utf-8", errors="replace").splitlines()
    total = len(raw_lines)

    empty_lines = 0
    bad_json = 0
    bad_no_text = 0
    texts = []          # 有效 text
    seen_texts = set()  # 去重
    for ln in raw_lines:
        s = ln.strip()
        if not s:
            empty_lines += 1
            continue
        try:
            obj = json.loads(s)
        except Exception:
            bad_json += 1
            continue
        if not isinstance(obj, dict):
            bad_json += 1
            continue
        t = obj.get("text")
        if not isinstance(t, str) or not t.strip():
            bad_no_text += 1
            continue
        texts.append(t)

    # 去重（保留首现顺序）
    uniq_order = []
    seen = set()
    for t in texts:
        if t not in seen:
            seen.add(t)
            uniq_order.append(t)
    uniq = len(uniq_order)
    dup_count = len(texts) - uniq

    # 长度统计（按字符）
    def L(t): return len(t)
    lens = [L(t) for t in texts]
    dist = {"<20": 0, "20-100": 0, "100-500": 0, ">500": 0}
    for n in lens:
        if n < 20:
            dist["<20"] += 1
        elif n < 100:
            dist["20-100"] += 1
        elif n < 500:
            dist["100-500"] += 1
        else:
            dist[">500"] += 1

    by_len = sorted(range(len(texts)), key=lambda i: lens[i])
    shortest10 = [texts[i] for i in by_len[:10]]
    longest10 = [texts[i] for i in by_len[-10:]]

    # 高频 50 词（对去重后文本统计，避免重复样本放大）
    freq = {}
    for t in uniq_order:
        for w in tokenize(t):
            if len(w) < 2:
                continue
            freq[w] = freq.get(w, 0) + 1
    top50 = sorted(freq.items(), key=lambda kv: (-kv[1], kv[0]))[:50]

    # 清洗输出：有效 text 行（与输入同结构 {"text": t}）
    with open(CLEAN, "w", encoding="utf-8", newline="\n") as f:
        for t in uniq_order:
            f.write(json.dumps({"text": t}, ensure_ascii=False) + "\n")
    clean_lines = uniq

    sha_src = sha1(SRC)
    sha_clean = sha1(CLEAN)

    # 报告
    lines = []
    lines.append("# 训练数据全量清洗统计报告（活E）")
    lines.append("")
    lines.append("> 生成时间：2026-10-27（通宵第二阶段活E）")
    lines.append(f"> 数据源：`data/training/all_training.jsonl`（原始 {total} 行）")
    lines.append(f"> 清洗后：`data/training/all_training_cleaned.jsonl`（{clean_lines} 行）")
    lines.append("> 方法：逐行 json.loads 校验；text 字段提取；去重保留首现；以下数字全部来自本次运行输出。")
    lines.append("")
    lines.append("## 一、总量统计")
    lines.append("")
    lines.append("| 指标 | 数值 |")
    lines.append("|---|---|")
    lines.append(f"| 原始行数（含末行空） | {total} |")
    lines.append(f"| 空行 | {empty_lines} |")
    lines.append(f"| 坏 JSON（非 dict/解析失败） | {bad_json} |")
    lines.append(f"| 无有效 text 字段 | {bad_no_text} |")
    lines.append(f"| 有效 text 条数 | {len(texts)} |")
    lines.append(f"| 去重后条数 | {uniq} |")
    lines.append(f"| 重复条数 | {dup_count} |")
    lines.append(f"| 清洗后文件行数 | {clean_lines} |")
    lines.append("")
    lines.append("## 二、长度分布（字符数）")
    lines.append("")
    lines.append("| 区间 | 条数 | 占比 |")
    lines.append("|---|---|---|")
    for k in ("<20", "20-100", "100-500", ">500"):
        v = dist[k]
        pct = f"{v / len(texts) * 100:.2f}%" if texts else "0%"
        lines.append(f"| {k} | {v} | {pct} |")
    lines.append("")
    lines.append("## 三、最短 10 条（长度/内容）")
    lines.append("")
    for t in shortest10:
        lines.append(f"- ({L(t)}) {t[:80]}")
    lines.append("")
    lines.append("## 四、最长 10 条（长度/内容截断）")
    lines.append("")
    for t in longest10:
        lines.append(f"- ({L(t)}) {t[:80]}…")
    lines.append("")
    lines.append("## 五、高频 50 词（分词器：" + TOKENIZER + "，对去重后文本统计）")
    lines.append("")
    lines.append("| # | 词 | 频次 |")
    lines.append("|---|---|---|")
    for i, (w, c) in enumerate(top50, 1):
        lines.append(f"| {i} | {w} | {c} |")
    lines.append("")
    lines.append("## 六、SHA1")
    lines.append("")
    lines.append(f"- 原始 `all_training.jsonl`：`{sha_src}`")
    lines.append(f"- 清洗后 `all_training_cleaned.jsonl`：`{sha_clean}`")
    lines.append("")
    REPORT.write_text("\n".join(lines) + "\n", encoding="utf-8")

    print(json.dumps({
        "total": total, "empty": empty_lines, "bad_json": bad_json,
        "no_text": bad_no_text, "valid": len(texts), "uniq": uniq,
        "dup": dup_count, "clean_lines": clean_lines, "dist": dist,
        "top5": top50[:5], "tokenizer": TOKENIZER,
        "sha_src": sha_src, "sha_clean": sha_clean,
    }, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
