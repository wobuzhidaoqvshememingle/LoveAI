# -*- coding: utf-8 -*-
"""
smoke_five_modules.py — 通宵活4：五模块接真实数据 smoke
从 data/training/all_training_cleaned.jsonl 抽真实对话喂五个模块，跑通不报错。
模块：skill_grown / honcho_user_profile / batch_generate_select / llm_router / clip_dispatcher
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "services" / "loveai_gpt" / "python"))

from skill_grown import SkillGrown
from honcho_user_profile import HonchoProfile
from batch_generate_select import BatchGenerator
from llm_router import LLMRouter
from clip_dispatcher import ClipDispatcher, ClipPick

DATA = Path(r"F:\LoveAI_Portable\LoveAI-v2\data\training\all_training_cleaned.jsonl")
SMOKE_DIR = Path(r"F:\LoveAI_Portable\LoveAI-v2\data")
results = []


def load_real_samples(n=4):
    """抽 n 条真实对话（尽量含 蛋卷: 回复）"""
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


def main():
    samples = load_real_samples(4)
    print(f"[data] 抽到 {len(samples)} 条真实对话")
    for i, (u, a) in enumerate(samples):
        print(f"  sample{i}: user={u[:20]!r}... assistant={a[:20]!r}...")

    # 1. skill_grown：真实对话 → extract/append/recall
    try:
        d = SkillGrown(path=SMOKE_DIR / "skills_grown_smoke.jsonl")
        ok = 0
        for u, a in samples:
            e = d.extract(u, a)
            if e:
                d.append(e)
                ok += 1
        rec = d.recall(samples[0][0], top_k=3) if samples else []
        print(f"[1] skill_grown: extract+append={ok}, recall={len(rec)} 条")
        results.append(("skill_grown", True, f"extract={ok} recall={len(rec)}"))
    except Exception as ex:
        print(f"[1] skill_grown: FAIL {ex}")
        results.append(("skill_grown", False, str(ex)))

    # 2. honcho_user_profile：真实对话 → on_event/recall_prompt
    try:
        h = HonchoProfile(
            profile_path=SMOKE_DIR / "honcho_profile_smoke.json",
            index_path=SMOKE_DIR / "honcho_memory_smoke.jsonl",
        )
        for u, a in samples:
            h.on_event("吵架", u)
        h.on_event("表白", "我喜欢你")
        prompt = h.recall_prompt()
        print(f"[2] honcho: {prompt}")
        results.append(("honcho_user_profile", True, prompt))
    except Exception as ex:
        print(f"[2] honcho: FAIL {ex}")
        results.append(("honcho_user_profile", False, str(ex)))

    # 3. batch_generate_select：真实 user 句 → 生成候选 → 打分选优
    try:
        b = BatchGenerator(n=3)
        for u, a in samples[:2]:
            cands = b.generate(u)
            best = b.select_best(cands)
            print(f"[3] batch: input={u[:15]!r} cands={len(cands)} best={best.answer[:20]!r} score={best.score:.2f}")
        results.append(("batch_generate_select", True, f"cands ok, best={best.score:.2f}"))
    except Exception as ex:
        print(f"[3] batch_generate_select: FAIL {ex}")
        results.append(("batch_generate_select", False, str(ex)))

    # 4. llm_router：真实解析 providers.toml → select
    try:
        r = LLMRouter()
        names = [p.name for p in r.providers]
        sel = r.select()
        print(f"[4] llm_router: providers={names}, selected={sel.name if sel else None}")
        results.append(("llm_router", True, f"providers={len(names)} selected={sel.name if sel else 'None'}"))
    except Exception as ex:
        print(f"[4] llm_router: FAIL {ex}")
        results.append(("llm_router", False, str(ex)))

    # 5. clip_dispatcher：接 honcho 画像联动
    try:
        c = ClipDispatcher()
        c.set_profile(h)  # 复用 honcho（含雷区）
        for emo in ["开心", "生气", "撒娇"]:
            p = c.pick(emo)
            print(f"[5] clip: {emo} -> {p.clip_id} {p.reason}")
        results.append(("clip_dispatcher", True, "pick ok"))
    except Exception as ex:
        print(f"[5] clip_dispatcher: FAIL {ex}")
        results.append(("clip_dispatcher", False, str(ex)))

    # 汇总
    print("\n=== SMOKE SUMMARY ===")
    all_ok = True
    for name, ok, msg in results:
        print(f"  [{'PASS' if ok else 'FAIL'}] {name}: {msg}")
        all_ok = all_ok and ok
    print(f"RESULT: {'ALL PASS' if all_ok else 'HAS FAIL'}")
    sys.exit(0 if all_ok else 1)


if __name__ == "__main__":
    main()
