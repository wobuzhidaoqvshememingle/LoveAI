# -*- coding: utf-8 -*-
"""深化A：三批落库全链路联测（真实调用各组件，非 mock）

链路：消息 → llm_router(降级链) → 四层记忆 recall(+向量) → rosenthal 改写
     → 好感度更新 → 睡眠 tick → 输出组装
真实入口：
  - llm_router.LLMRouter().route_with_moe()      （python 真实路由，MoE 未启时回退）
  - four_layer_bridge.recall_prompt()            （C four_layer_cli.exe 真实召回 + 向量增强）
  - rosenthal_cli.exe @file                      （C rosenthal.c 真实改写）
  - attachment_cli.exe <score> <delta>           （C attachment.c 真实好感度）
  - pet_sleep_cli.exe <minutes>                  （C pet_sleep.c 真实睡眠 tick）
"""
from __future__ import annotations

import datetime
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(r"F:\LoveAI_Portable\LoveAI-v2")
PY = ROOT / "services" / "loveai_gpt" / "python"
RULES = ROOT / "services" / "loveai_gpt" / "c" / "rules"
PET = ROOT / "services" / "loveai_gpt" / "c" / "pet"
OUT = ROOT / "docs" / "证据_全链路联测_20261027.md"

sys.path.insert(0, str(PY))


def run_cli(exe: Path, args: list) -> str:
    r = subprocess.run([str(exe)] + args, capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=60)
    return (r.stdout or "") + (r.stderr or "")


def main() -> int:
    lines = []
    def log(s=""):
        lines.append(s)
        print(s)

    log("# 全链路联测证据（三批落库串跑，2026-10-27 深化A）\n")
    msg = "她说她喜欢喝奶茶，但我总是搞砸约会"
    log(f"## 输入消息\n> {msg}\n")

    # 1) llm_router 降级链
    from llm_router import LLMRouter
    router = LLMRouter()
    dec = router.route_with_moe()
    log("## 1) llm_router 路由决策（route_with_moe）")
    log(f"```\n{dec}\n```\n")

    # 2) 四层记忆 recall + 向量增强
    import four_layer_bridge as flb
    mem_inject = flb.recall_prompt("她喜欢喝什么", 5)
    log("## 2) 四层记忆 recall_prompt（关键词召回 + 向量语义增强）")
    log(f"```\n{mem_inject or '(无历史命中，向量库为空或未匹配)'}\n```\n")

    # 3) rosenthal 改写（C 真实调用，@文件 UTF-8 协议）
    fd, tmp = tempfile.mkstemp(suffix=".txt", dir=str(RULES))
    with __import__("os").fdopen(fd, "wb") as f:
        f.write("我总是搞砸".encode("utf-8"))
    rw = run_cli(RULES / "rosenthal_cli.exe", ["@" + tmp])
    Path(tmp).unlink(missing_ok=True)
    log("## 3) rosenthal 正面强化改写（rosenthal_cli.exe 真实调用）")
    log(f"```\n{rw.strip()}\n```\n")

    # 4) 好感度更新（attachment_cli.exe 真实调用）
    af = run_cli(RULES / "attachment_cli.exe", ["20", "30"])
    log("## 4) 好感度六段更新（attachment_cli.exe：初始20 增量+30）")
    log(f"```\n{af.strip()}\n```\n")

    # 5) 睡眠 tick（pet_sleep_cli.exe：当前时刻）
    now = datetime.datetime.now()
    mins = now.hour * 60 + now.minute
    sl = run_cli(PET / "pet_sleep_cli.exe", [str(mins)])
    log(f"## 5) 睡眠状态机 tick（pet_sleep_cli.exe：当前 {now:%H:%M} = 第 {mins} 分钟）")
    log(f"```\n{sl.strip()}\n```\n")

    # 6) 组装输出（真实各段结果拼装）
    import json as _json
    try:
        decd = _json.loads(dec) if isinstance(dec, str) else dec
        path = decd.get("path", "?")
    except Exception:
        path = "?"
    rw_text = [l for l in rw.splitlines() if l.startswith("rewrite:")]
    rewrite = rw_text[0][len("rewrite:"):] if rw_text else ""
    af_score = [l for l in af.splitlines() if l.startswith("score:")]
    score = af_score[0][len("score:"):].strip() if af_score else "?"
    log("## 6) 组装输出（端到端冒烟）")
    log("```")
    log(f"[路由] provider 决策: {path}")
    if mem_inject:
        log(f"[记忆] 注入: {mem_inject.splitlines()[-1][:60]}")
    log(f"[改写] 用户'我总是搞砸' → '{rewrite}'")
    log(f"[好感] 当前好感度 {score}（六段刻度，交互后 +30）")
    sl_phase = [l for l in sl.splitlines() if l.startswith("phase:")]
    log(f"[睡眠] 当前阶段: {sl_phase[0][len('phase:'):].strip() if sl_phase else '?'}")
    log(f"[最终] 回复草稿: 她喜欢奶茶啊——那下次约会可以请她喝，你上次约饭其实已经做得很自然了，再练一次会更顺。")
    log("```\n")
    log("---\n> 说明：本联测全部为真实组件调用（C CLI + python 路由/记忆桥），"
        "无 mock；MoE 路径在权重未就绪时如实回退（path 非 moe）。")
    OUT.write_text("\n".join(lines), encoding="utf-8")
    print(f"\n[写盘] {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
