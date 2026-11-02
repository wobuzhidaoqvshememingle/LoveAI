# -*- coding: utf-8 -*-
"""
P0-1 人物说话方式模拟 —— 真数据实测脚本。

运行方式（工程根目录）：
    .venv\\Scripts\\python.exe test_persona_simulator_real.py

实测内容：
  1. 从 data/loveai.db（微信真实导入记录，person_id=0d3d74cd）抽取对方/用户真实消息样本
  2. 打印真实统计出的风格指纹（口癖/句长/emoji/标点/开头结尾）+ 样本来源
  3. 加载 data/persons/0d3d74cd/persona_profile.json（PersonaAnalyzer.analyze 真实产物）
     并用 personality_strategy 计算人格倾向（复用，不重写）
  4. simulate_other：模拟对方在两个场景下会怎么说
  5. simulate_user：模拟用户本人在两个场景下会怎么说
  6. 每条示例标注生成路径（llm:实际层 / local_feature_fallback）
"""
import json
import os
import sqlite3
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
os.chdir(ROOT)
sys.path.insert(0, ROOT)

from services.persona_simulator import (
    PersonaSimulator, extract_style_fingerprint, persona_brief,
)
from services import personality_strategy as ps

DB = os.path.join("data", "loveai.db")
PERSON_ID = "0d3d74cd"
PROFILE_JSON = os.path.join("data", "persons", PERSON_ID, "persona_profile.json")


def load_real_samples() -> tuple[list[str], list[str]]:
    """从 loveai.db 真实读取：对方(received) / 用户(sent) 的干净文本消息。"""
    conn = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    cur = conn.cursor()
    samples = {}
    for direction, key in (("received", "other"), ("sent", "user")):
        cur.execute(
            """SELECT content FROM chat_messages
                WHERE person_id=? AND direction=? AND msg_type='1'
                  AND (is_withdrawn IS NULL OR is_withdrawn=0)
                  AND content IS NOT NULL AND LENGTH(content)>=2""",
            (PERSON_ID, direction),
        )
        samples[key] = [r[0] for r in cur.fetchall()]
    conn.close()
    return samples["other"], samples["user"]


def show_fingerprint(title: str, fp: dict) -> None:
    print(f"\n{'='*70}\n【{title}】风格指纹（真实统计）\n{'='*70}")
    print(f"  样本量：清洗后 {fp['sample_count']} 条 / 原始 {fp['raw_count']} 条")
    print(f"  平均句长：{fp['avg_msg_len']} 字（中位 {fp['median_msg_len']} 字）")
    print(f"  疑问句占比：{fp['question_ratio']:.0%}，感叹句占比：{fp['exclaim_ratio']:.0%}")
    print(f"  口癖三字组 top8：{fp['top_trigrams'][:8]}")
    print(f"  口癖二字词 top10：{fp['top_bigrams'][:10]}")
    print(f"  开头常用语 top6：{fp['top_openings'][:6]}")
    print(f"  结尾常用语 top6：{fp['top_endings'][:6]}")
    print(f"  语气词：{fp['particles']}")
    print(f"  emoji：共 {fp['emoji_count']} 次，top：{fp['top_emojis'][:6]}")
    print(f"  标点习惯：{fp['punct']}")


def main() -> None:
    print("#" * 70)
    print("# P0-1 人物说话方式模拟器 —— 真数据实测")
    print(f"# 数据源：{DB}（微信真实导入） person_id={PERSON_ID}")
    print("#" * 70)

    # ---- 1. 真实样本 ----
    other_msgs, user_msgs = load_real_samples()
    print(f"\n[样本来源] data/loveai.db chat_messages 表")
    print(f"  对方(received) 原始消息 {len(other_msgs)} 条；用户(sent) 原始消息 {len(user_msgs)} 条")

    # ---- 2. 真实风格指纹 ----
    fp_other = extract_style_fingerprint(other_msgs)
    fp_user = extract_style_fingerprint(user_msgs)
    show_fingerprint("对方", fp_other)
    show_fingerprint("用户本人", fp_user)

    # ---- 3. 真实画像 + 人格倾向（复用既有模块）----
    persona = None
    if os.path.exists(PROFILE_JSON):
        with open(PROFILE_JSON, encoding="utf-8") as f:
            persona = json.load(f)
        print(f"\n[画像] 已加载 {PROFILE_JSON}（PersonaAnalyzer.analyze 真实产物，"
              f"message_count={persona.get('message_count')}）")
        ranked = ps.detect_personality(persona)
        top = [r for r in ranked if r["score"] > 0][:3]
        print(f"  personality_strategy.detect_personality top3：{[(r['label'], r['score']) for r in top]}")
        tend = ps.primary_tendency(persona)
        print(f"  primary_tendency：{tend['label'] if tend else '无过阈倾向'}")
        print(f"  persona_brief 注入块：\n    {persona_brief(persona)}")
    else:
        print(f"\n[画像] {PROFILE_JSON} 不存在，本次模拟不挂画像（仅风格指纹）")

    # ---- 4. 开始模拟 ----
    sim = PersonaSimulator()

    scenarios_other = [
        "你跟她说最近工作压力特别大，天天加班，有点撑不住了",
        "你忘了你们约定好的纪念日，她晚上找你算账",
    ]
    scenarios_user = [
        "她问你周末想不想陪她去逛新开的那家商场",
        "她赌气说'那你以后都别来找我了'",
    ]

    print(f"\n{'='*70}\n【模拟对方人设说话】\n{'='*70}")
    for sc in scenarios_other:
        out = sim.simulate_other(scenario=sc, samples_other=other_msgs, persona=persona)
        print(f"\n  场景：{sc}")
        print(f"  >> 对方会说：{out['text']}")
        print(f"     （生成路径：{out['path']}）")

    print(f"\n{'='*70}\n【模拟用户人设说话】\n{'='*70}")
    for sc in scenarios_user:
        out = sim.simulate_user(scenario=sc, samples_user=user_msgs)
        print(f"\n  场景：{sc}")
        print(f"  >> 用户会说：{out['text']}")
        print(f"     （生成路径：{out['path']}）")

    print("\n[完成]")


if __name__ == "__main__":
    main()
