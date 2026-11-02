# -*- coding: utf-8 -*-
"""mini_love_model 端到端冒烟 demo。

跑法（在项目根）：
    .venv\\Scripts\\python.exe scripts\\demo_mini_love_model.py

走一遍 5 个模块：情感分类 → 人格画像 → 回复预测 → 动作推荐 → 学习闭环。
不依赖任何外部服务，纯本地统计/规则/概率。
"""
from __future__ import annotations
import sys
import os
import time

# 让脚本能从项目根 import
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from services.mini_love_model import MiniLoveModel, Message, OutcomeRecord


def line(title: str) -> None:
    print("\n" + "=" * 60)
    print(f"  {title}")
    print("=" * 60)


def main() -> int:
    line("初始化 MiniLoveModel（首次会训练情感 NB 并加载 Q 表）")
    m = MiniLoveModel()
    print(f"  model_dir = {m.model_dir}")

    # ---- 模块1：情感分类 ----
    line("模块1 情感分析：她发的几条消息")
    samples = [
        "哇！好想你啊，周末见好不好",
        "哈哈哈挺好的",
        "哦。",
        "你烦不烦啊，能不能别这样",
        "你怎么半天不回我，是不是生气了",
    ]
    for s in samples:
        r = m.analyze_emotion(s)
        print(f"  [{r.label:12s} conf={r.confidence:.2f}] {s}")

    # ---- 模块2：人格画像 ----
    line("模块2 人格画像：构造一段对话历史")
    now = time.time()
    history = [
        Message("out", "在忙吗？", created_at=now - 3600),
        Message("in", "在呀，怎么啦", created_at=now - 3580),
        Message("out", "今天好累", created_at=now - 3500),
        Message("in", "怎么了？发生什么事跟我说说", created_at=now - 3490),
        Message("out", "没事，就是工作有点烦", created_at=now - 3400),
        Message("in", "别想太多嘛，你已经做得很好了。对了你吃饭了吗？", created_at=now - 3380),
        Message("out", "还没", created_at=now - 3300),
        Message("in", "那快去吃呀，饿坏了怎么办。你是不是又在熬啊？", created_at=now - 3290),
        Message("out", "哈哈好，点个外卖", created_at=now - 3200),
        Message("in", "好！要吃点好的，别老随便对付。对了周末想跟你一起去逛公园", created_at=now - 3190),
    ]
    persona = m.build_persona("demo_her", history)
    print(f"  依恋类型: {persona.attachment} (conf={persona.attachment_conf:.2f})")
    print(f"  回复延迟均值: {persona.avg_reply_delay_sec:.0f}s  提问率: {persona.question_rate:.2f}")
    print(f"  情绪稳定度: {persona.emotion_stability:.2f}  幽默: {persona.humor:.2f}")

    # ---- 模块3：回复预测 ----
    line("模块3 回复预测：我刚发了一句")
    my_msg = "周末去你上次说的那家咖啡馆怎么样？"
    pred = m.predict_reply(my_msg, persona, context={"hour": 20})
    print(f"  我发: {my_msg}")
    print(f"  她可能回: {pred.reply_type} (p={pred.probability:.2f}, 预期 {pred.expected_delay_sec:.0f}s)")
    print(f"  备选: {pred.top_alternatives}")
    print(f"  理由: {pred.reasons}")

    # ---- 模块4：动作推荐 ----
    line("模块4 动作推荐：现在我该干嘛")
    rec = m.recommend_action(
        state={"last_msg_age_sec": 120, "n_unanswered_from_her": 0, "hour": 20},
        persona=persona,
        prediction=pred,
    )
    print(f"  推荐动作: {rec.action}  EV={rec.expected_value:.2f}  risk={rec.risk:.2f}")
    print(f"  话术草稿: {rec.text_suggestion}")
    print(f"  理由: {rec.reason}")

    # ---- 模块5：学习闭环 ----
    line("模块5 学习闭环：模拟 3 次动作结果")
    state_key = f"attach={persona.attachment}|hour=20|reply={pred.reply_type}"
    for action, reward in [("send_message", 0.7), ("wait", -0.3), ("send_message", 0.5)]:
        m.record_outcome(OutcomeRecord(state_key=state_key, action=action, reward=reward))
    learner = m._ensure_learner()
    print(f"  当前状态: {state_key}")
    print(f"  该状态 Q 表: {learner.q_value(state_key, 'send_message'):.3f} (send_message) vs "
          f"{learner.q_value(state_key, 'wait'):.3f} (wait)")
    print(f"  best_action(explore=False) = {learner.best_action(state_key, explore=False)}")
    print(f"  learner.stats = {learner.stats()}")

    line("端到端 demo 完成 ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
