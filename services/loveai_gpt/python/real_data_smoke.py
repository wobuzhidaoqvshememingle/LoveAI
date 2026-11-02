# -*- coding: utf-8 -*-
"""
real_data_smoke.py — 通宵活D：五模块真实数据 smoke（第二阶段）
数据源：data/training/all_training.jsonl（原始 38122 行，抽真实对话样本）
模块：skill_grown / honcho_user_profile / batch_generate_select / llm_router / clip_dispatcher
输出：每模块一行 PASS/FAIL + 运行日志 logs/real_data_smoke_out.txt
"""
import json
import sys
import traceback
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "services" / "loveai_gpt" / "python"))

from skill_grown import SkillGrown
from honcho_user_profile import HonchoProfile
from batch_generate_select import BatchGenerator
from llm_router import LLMRouter
from clip_dispatcher import ClipDispatcher

PROJ = Path(r"F:\LoveAI_Portable\LoveAI-v2")
DATA = PROJ / "data" / "training" / "all_training.jsonl"
SMOKE_DIR = PROJ / "data"
LOG = PROJ / "logs" / "real_data_smoke_out.txt"

results = []  # (name, ok, msg)


def load_real_samples(n=5):
    """从原始 all_training.jsonl 抽 n 条真实对话（含 蛋卷: 回复）"""
    samples = []
    with open(DATA, "r", encoding="utf-8") as f:
        for line in f:
            try:
                obj = json.loads(line)
                text = obj.get("text", "")
                if "蛋卷:" in text:
                    u = text.split("蛋卷:")[0].replace("用户:", "").strip()
                    a = text.split("蛋卷:")[-1].strip()
                    if len(u) >= 4 and len(a) >= 6:
                        samples.append((u, a))
                        if len(samples) >= n:
                            break
            except Exception:
                continue
    return samples


def run(name, fn):
    try:
        msg = fn()
        results.append((name, True, msg))
        print(f"[PASS] {name}: {msg}")
    except Exception as ex:
        traceback.print_exc()
        results.append((name, False, str(ex)))
        print(f"[FAIL] {name}: {ex}")


def main():
    samples = load_real_samples(5)
    print(f"[data] 原始 all_training.jsonl 抽到 {len(samples)} 条真实对话")
    for i, (u, a) in enumerate(samples):
        print(f"  sample{i}: user={u[:20]!r} assistant={a[:20]!r}")

    # 1. skill_grown
    def m1():
        d = SkillGrown(path=SMOKE_DIR / "skills_grown_smoke.jsonl")
        ok = 0
        for u, a in samples:
            e = d.extract(u, a)
            if e:
                d.append(e)
                ok += 1
        rec = d.recall(samples[0][0], top_k=3) if samples else []
        return f"extract+append={ok}, recall={len(rec)} 条"
    run("skill_grown", m1)

    # 2. honcho_user_profile
    def m2():
        h = HonchoProfile(
            profile_path=SMOKE_DIR / "honcho_profile_smoke.json",
            index_path=SMOKE_DIR / "honcho_memory_smoke.jsonl",
        )
        for u, a in samples:
            h.on_event("吵架", u)
        h.on_event("表白", "我喜欢你")
        prompt = h.recall_prompt()
        return f"recall_prompt ok ({len(prompt)} 字符)"
    run("honcho_user_profile", m2)

    # 3. batch_generate_select
    def m3():
        b = BatchGenerator(n=3)
        n_ok = 0
        for u, a in samples[:2]:
            cands = b.generate(u)
            if cands:
                best = b.select_best(cands)
                if best:
                    n_ok += 1
        return f"generate+select ok={n_ok}/2"
    run("batch_generate_select", m3)

    # 4. llm_router
    def m4():
        r = LLMRouter()
        names = [p.name for p in r.providers]
        sel = r.select()
        return f"providers={len(names)} ({','.join(names[:5])}) selected={sel.name if sel else 'None'}"
    run("llm_router", m4)

    # 5. clip_dispatcher（复用 honcho 画像）
    def m5():
        c = ClipDispatcher()
        h = HonchoProfile(
            profile_path=SMOKE_DIR / "honcho_profile_smoke.json",
            index_path=SMOKE_DIR / "honcho_memory_smoke.jsonl",
        )
        c.set_profile(h)
        picks = [c.pick(emo).clip_id for emo in ["开心", "生气", "撒娇"]]
        return f"pick 3 情绪 ok: {picks}"
    run("clip_dispatcher", m5)

    print("\n=== REAL DATA SMOKE SUMMARY ===")
    all_ok = True
    for name, ok, msg in results:
        line = f"[{'PASS' if ok else 'FAIL'}] {name}: {msg}"
        print(line)
        all_ok = all_ok and ok
    print(f"RESULT: {'ALL PASS' if all_ok else 'HAS FAIL'}")

    LOG.parent.mkdir(parents=True, exist_ok=True)
    with open(LOG, "w", encoding="utf-8") as f:
        f.write("real_data_smoke.py 运行输出（活D）\n")
        for name, ok, msg in results:
            f.write(f"[{'PASS' if ok else 'FAIL'}] {name}: {msg}\n")
        f.write(f"RESULT: {'ALL PASS' if all_ok else 'HAS FAIL'}\n")
    print(f"log: {LOG}")
    sys.exit(0 if all_ok else 1)


if __name__ == "__main__":
    main()
