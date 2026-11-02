# -*- coding: utf-8 -*-
"""
auto_compare.py — C 侧多权重自动对比脚本（通宵活5）

用法：
  python auto_compare.py                                   # 对比默认权重（weights_c_v4.bin）
  python auto_compare.py --weights a.bin b.bin             # 对比多个权重（相对/绝对路径）
  python auto_compare.py --exe test_gpt_c_arg.exe          # 指定 C 推理可执行文件
  python auto_compare.py --inputs input.txt                # 自定义输入（每行一条）

说明：
- 依赖 services\\loveai_gpt\\c\\test_gpt_c_arg.exe（支持 argv[1] 指定权重路径）
- 固定输入为通宵任务包 5 条真实聊天场景（可用 --inputs 覆盖）
- 输出：data\\auto_compare_result_<时间戳>.md（每个权重的 5 条输出 + 长度统计）
- 只读权重文件，不修改任何 weights
"""
import argparse
import re
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

# 由本文件位置推导项目根（LoveAI-v2）：c -> loveai_gpt -> services -> LoveAI-v2
PROJECT_ROOT = Path(__file__).resolve().parents[3]
C_DIR = Path(__file__).resolve().parent
DATA_DIR = PROJECT_ROOT / "data"
DEFAULT_EXE = C_DIR / "test_gpt_c_arg.exe"
DEFAULT_WEIGHTS = [PROJECT_ROOT / "models" / "loveai_gpt" / "weights_c_v4.bin"]

DEFAULT_INPUTS = [
    "她半天没回消息，我该发什么",
    "她生气了说没事，我怎么回",
    "想她了但她好像不想我，怎么办",
    "我们吵架了，我想道歉但拉不下脸",
    "她说我最近不太关心她，怎么回",
]


def run_one(exe: Path, weights: Path, inputs: list[str]) -> dict:
    """调用 C 推理 exe，解析每个输入的输出（bytes 捕获 + 正则解析，兼容 UTF-8/GBK）"""
    out = subprocess.run(
        [str(exe), str(weights)],
        capture_output=True, timeout=1200,
        cwd=str(C_DIR),  # C 程序 load_vocab 用相对路径，必须从 c 目录起算
    )
    raw = out.stdout or b""
    text = raw.decode("utf-8", errors="replace")
    # 按 [输入] / [C输出] 块解析（正则，逐行）
    pairs = []
    cur = None
    for line in text.splitlines():
        m_in = re.match(r"^\[输入\]\s*(.*)$", line)
        m_out = re.match(r"^\[C输出\]\s*(.*)$", line)
        if m_in:
            if cur: pairs.append(cur)
            cur = {"input": m_in.group(1).strip(), "output": ""}
        elif m_out and cur is not None:
            cur["output"] = m_out.group(1).strip()
            pairs.append(cur)
            cur = None
    if cur: pairs.append(cur)
    return {"weights": str(weights), "ok": out.returncode == 0, "pairs": pairs}


def main():
    ap = argparse.ArgumentParser(description="C 侧多权重自动对比")
    ap.add_argument("--exe", default=str(DEFAULT_EXE))
    ap.add_argument("--weights", nargs="+", default=DEFAULT_WEIGHTS)
    ap.add_argument("--inputs", default=None, help="输入文件，每行一条；缺省用内置 5 条")
    args = ap.parse_args()

    exe = Path(args.exe)
    if not exe.exists():
        print(f"[FATAL] exe 不存在: {exe}"); sys.exit(1)

    if args.inputs:
        with open(args.inputs, "r", encoding="utf-8") as f:
            inputs = [l.strip() for l in f if l.strip()]
    else:
        inputs = DEFAULT_INPUTS

    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    report = DATA_DIR / f"auto_compare_result_{ts}.md"

    lines = ["# C 侧多权重自动对比报告", ""]
    lines.append(f"> 时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    lines.append(f"> 可执行：`{exe}`")
    lines.append(f"> 输入条数：{len(inputs)}（每行一条）")
    lines.append("")
    summary = []
    for w in args.weights:
        wp = Path(w)
        print(f"[run] {wp.name} ...")
        t0 = time.time()
        res = run_one(exe, wp, inputs)
        dt = time.time() - t0
        print(f"  done in {dt:.0f}s, ok={res['ok']}, pairs={len(res['pairs'])}")
        lines.append(f"## 权重：`{wp.name}`（{wp.stat().st_size if wp.exists() else 'N/A'}B，耗时{dt:.0f}s）")
        lines.append("")
        lens = []
        for i, p in enumerate(res["pairs"]):
            lines.append(f"### 输入{i+1}：{p['input']}")
            lines.append(f"> {p['output'] or '（无输出）'}")
            lines.append("")
            lens.append(len(p.get("output", "")))
        if lens:
            lines.append(f"输出长度：min={min(lens)} max={max(lens)} avg={sum(lens)/len(lens):.0f}")
            summary.append(f"{wp.name}: ok={res['ok']} avg_len={sum(lens)/len(lens):.0f}")
        else:
            summary.append(f"{wp.name}: ok={res['ok']} 无解析输出（检查 C 侧输出格式或权重格式兼容）")
        lines.append("")
    lines.append("## 汇总")
    for s in summary:
        lines.append(f"- {s}")
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    with open(report, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print(f"[done] {report}")


if __name__ == "__main__":
    main()
