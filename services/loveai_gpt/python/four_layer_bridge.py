# -*- coding: utf-8 -*-
"""
four_layer_bridge.py — python 侧对接 C 侧四层记忆（第一批收尾/任务5）

通过 subprocess 调用 C 侧 CLI `c/memory/four_layer_cli.exe`（@文件 文本协议，
规避 Windows ANSI 参数编码问题）。对外提供与 C 侧一致的记忆 API：
  ingest(text, type, importance)   写入长期记忆（type 见 MemType 枚举）
  recall(query, top_k)             关键词召回，返回条目列表
  recall_prompt(query, top_k)      对话开始召回，拼成 prompt 注入片段
  decay(days)                      衰减 tick（返回沉睡迁移数）
  awaken(keyword)                  唤醒沉睡记忆
  prune()                          沉睡库瘦身

挂接点（对话主流程）：
  honcho_user_profile.HonchoProfile.on_event  →  ingest(MEM_PREF)
  skill_grown.SkillGrown.on_distill           →  ingest(MEM_SYSTEM)
  对话开始组装 prompt 时调用 recall_prompt()   →  注入历史记忆片段
"""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

# C 侧 CLI 位置（相对本文件：工程根/services/loveai_gpt/c/memory/）
ROOT = Path(__file__).resolve().parents[3]
CLI = ROOT / "services" / "loveai_gpt" / "c" / "memory" / "four_layer_cli.exe"
CLI_RUN_DIR = CLI.parent  # 数据落在 c/memory/data/

# MemType（与 four_layer.h 一致）
MEM_L1_FACT, MEM_L3_FACT, MEM_L4_REL, MEM_EVENT = 0, 1, 2, 3
MEM_PROMISE, MEM_EMOTION, MEM_PREF, MEM_SYSTEM = 4, 5, 6, 7


class FourLayerError(RuntimeError):
    """CLI 调用失败"""


def _cli_ok() -> bool:
    return CLI.exists()


def _tmp_text(text: str) -> str:
    """写 UTF-8 无 BOM 临时文件，返回路径（文本参数协议 @file）"""
    fd, path = tempfile.mkstemp(suffix=".txt", prefix="flb_", dir=str(CLI_RUN_DIR))
    with __import__("os").fdopen(fd, "wb") as f:
        f.write(text.encode("utf-8"))
    return path


def _run(args: list) -> str:
    if not _cli_ok():
        raise FourLayerError(f"four_layer_cli.exe 不存在: {CLI}（先执行 gcc 编译）")
    try:
        r = subprocess.run(
            [str(CLI)] + args,
            cwd=str(CLI_RUN_DIR),
            capture_output=True,
            timeout=30,
        )
    except subprocess.TimeoutExpired as e:
        raise FourLayerError("four_layer_cli 超时") from e
    if r.returncode != 0:
        raise FourLayerError(
            f"four_layer_cli 失败 rc={r.returncode}: "
            f"{r.stderr.decode('utf-8', 'replace').strip() or r.stdout.decode('utf-8', 'replace')[:200]}"
        )
    return r.stdout.decode("utf-8", "replace").strip()


def ingest(text: str, type_: int = MEM_EVENT, importance: float = 0.5) -> int:
    """写入一条长期记忆，返回 id"""
    if not text or not text.strip():
        return -1
    txt = _tmp_text(text)
    try:
        out = _run(["ingest", "@" + txt, str(type_), f"{importance:.3f}"])
    finally:
        Path(txt).unlink(missing_ok=True)
    try:
        return int(json.loads(out)["id"])
    except Exception:
        raise FourLayerError(f"ingest 解析失败: {out}")


def recall(query: str, top_k: int = 5) -> list:
    """关键词召回，返回 [{id,type,strength,content}, ...]"""
    txt = _tmp_text(query)
    try:
        out = _run(["recall", "@" + txt, str(top_k)])
    finally:
        Path(txt).unlink(missing_ok=True)
    try:
        return json.loads(out).get("items", [])
    except Exception:
        raise FourLayerError(f"recall 解析失败: {out}")


def recall_prompt(query: str, top_k: int = 5, max_len: int = 400) -> str:
    """对话开始召回，拼成 prompt 注入片段（无命中返回空串）

    二期增强（第四批任务4）：在关键词召回之后，追加向量记忆命中片段。
    向量库不可用时 try/except 静默跳过，不破坏原链路。
    """
    items = recall(query, top_k)
    parts = []
    used = 0
    for it in items:
        content = it.get("content", "").strip()
        if not content or used >= max_len:
            continue
        parts.append(f"- [{it.get('id')}|{it.get('strength', 0):.2f}] {content[:80]}")
        used += len(content) + 12
    # 向量增强：bge-small-zh 语义召回（可选依赖，故障不影响主链路）
    vec_part = _vector_enhance(query, top_k)
    if vec_part:
        parts.append(vec_part)
    if not parts:
        return ""
    return "【历史记忆参考】\n" + "\n".join(parts) + "\n"


def _vector_enhance(query: str, top_k: int) -> str:
    """向量记忆增强：语义命中 → 注入片段；任何异常静默返回空串"""
    try:
        from vector_memory import BgeSmallZhEmbedder, VectorMemory
        emb = BgeSmallZhEmbedder()
        if not emb.ready():
            return ""
        vm = VectorMemory(embedder=emb)
        hits = vm.search(query, min(top_k, 3))
        if not hits:
            return ""
        return "\n".join(f"- [vec|{h['distance']:.2f}] {h['text'][:80]}" for h in hits)
    except Exception:
        return ""


def decay(days: int | None = None) -> int:
    """衰减 tick；days 缺省=当前天数。返回沉睡迁移数"""
    args = ["decay"] if days is None else ["decay", str(days)]
    out = _run(args)
    try:
        return int(json.loads(out)["moved_to_sleep"])
    except Exception:
        raise FourLayerError(f"decay 解析失败: {out}")


def awaken(keyword: str) -> bool:
    """唤醒沉睡记忆，返回是否命中"""
    txt = _tmp_text(keyword)
    try:
        out = _run(["awaken", "@" + txt])
    finally:
        Path(txt).unlink(missing_ok=True)
    try:
        return bool(json.loads(out)["awakened"])
    except Exception:
        raise FourLayerError(f"awaken 解析失败: {out}")


def prune() -> None:
    _run(["prune"])


def selftest() -> int:
    """端到端自测：ingest → recall → recall_prompt → awaken"""
    pass_n = fail_n = 0
    def chk(cond, name):
        nonlocal pass_n, fail_n
        if cond:
            pass_n += 1
            print(f"  PASS: {name}")
        else:
            fail_n += 1
            print(f"  FAIL: {name}")
    print("=== four_layer_bridge selftest ===")
    try:
        chk(_cli_ok(), "four_layer_cli.exe 存在")
        mem_id = ingest("她喜欢喝草莓味奶茶", MEM_PREF, 0.7)
        chk(mem_id > 0, f"ingest 返回 id={mem_id}")
        items = recall("奶茶", 3)
        chk(any("奶茶" in i.get("content", "") for i in items), "recall 命中关键词")
        pr = recall_prompt("奶茶", 3)
        chk("历史记忆参考" in pr and "奶茶" in pr, "recall_prompt 生成注入片段")
        chk(awaken("草莓") is not None, "awaken 可调用")
        chk(decay(9999) >= 0, "decay 可调用（极端天数不崩溃）")
    except FourLayerError as e:
        chk(False, f"bridge 调用异常: {e}")
    print(f"=== selftest: {pass_n} PASS, {fail_n} FAIL ===")
    return 1 if fail_n else 0


if __name__ == "__main__":
    sys.exit(selftest())
