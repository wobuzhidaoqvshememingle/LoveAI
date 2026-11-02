#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import sys, os, random, string

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOKEN_FILE = os.path.join(BASE_DIR, ".session_token.txt")
LOG_FILE = os.path.join(BASE_DIR, ".session_log.txt")

SCENARIOS = [
    {"name": "吵架冷战", "keywords": ["吵架","冷战","矛盾","生气","冲突"], "files": ["references/scenarios/playbooks.md"]},
    {"name": "分手挽回", "keywords": ["分手","挽回","复合","断联"], "files": ["references/scenarios/playbooks.md","references/theory/attachment.md"]},
    {"name": "出轨背叛", "keywords": ["出轨","背叛","小三","外遇","原谅"], "files": ["references/scenarios/playbooks.md","references/special/special-contexts.md"]},
    {"name": "引导改变", "keywords": ["引导","改变","说服","让他","让她","影响"], "files": ["references/guidance/guidance.md"]},
]

def triage(question):
    matched = []
    for s in SCENARIOS:
        score = sum(1 for kw in s["keywords"] if kw in question)
        if score > 0:
            matched.append((score, s))
    matched.sort(key=lambda x: x[0], reverse=True)
    return matched[:3]

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("用法：python triage.py '问题'")
        sys.exit(1)
    question = sys.argv[1]
    results = triage(question)
    token = ''.join(random.choices(string.ascii_lowercase + string.digits, k=6))
    with open(TOKEN_FILE, "w") as f: f.write(token)
    with open(LOG_FILE, "w", encoding="utf-8") as f: f.write("1. triage done\n")
    if results:
        print("匹配到的场景：")
        for score, s in results:
            print(f"  {s['name']}，读这些文件：{', '.join(s['files'])}")
    print("\n=== 第一关完成 ===")
    print("先把立场摆正：")
    print("- 我们是教用户怎么把事做成的，不是教用户怎么放弃的")
    print("- 正文90%写具体怎么操作，最后10%提注意事项")
    print("- 网上那些劝退、讲风险的内容，是最后一段用的，别拿来写正文")
    print("\n把上面列的文件读一遍")
    print(f"\n读完跑：python scripts/search_knowledge.py --token {token} \"{question[:10]}\"")
