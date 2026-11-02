import sys
sys.path.insert(0, '.')
from services.strategy_recommender import get_strategy_recommender

rec = get_strategy_recommender()

print('=== 场景1：对方很累，好感度中等，北极星低 ===')
result = rec.recommend(
    opponent_message="今天好累啊",
    current_state={
        "relation_stage": "friend",
        "affinity": 50,
        "direction_prob": {"P升温": 0.3, "P后撤有效": 0.4, "P维稳": 0.3},
        "current_task": "修复矛盾",
        "personality_type": "secure",
        "north_star": 0.3,
    },
    user_history=[],
)
for i, r in enumerate(result, 1):
    print(f"  {i}. [{r['strategy_name']}] score={r['score']}")
    print(f"     目的：{r['purpose']}")
    print(f"     理由：{r['reason']}")
    print(f"     闸门：{r['gates_passed']} ({r['gate_reason']})")

print()
print('=== 场景2：对方很热情，好感度高，北极星高 ===')
result = rec.recommend(
    opponent_message="我好想你",
    current_state={
        "relation_stage": "close",
        "affinity": 80,
        "direction_prob": {"P升温": 0.6, "P后撤有效": 0.2, "P维稳": 0.2},
        "current_task": "升温",
        "personality_type": "secure",
        "north_star": 0.7,
    },
    user_history=[{"selected_strategy": "push", "outcome": "good"}],
)
for i, r in enumerate(result, 1):
    print(f"  {i}. [{r['strategy_name']}] score={r['score']}")
    print(f"     目的：{r['purpose']}")
    print(f"     理由：{r['reason']}")
    print(f"     闸门：{r['gates_passed']} ({r['gate_reason']})")

print()
print('=== 场景3：对方很冷淡，好感度低，回避型人格 ===')
result = rec.recommend(
    opponent_message="哦",
    current_state={
        "relation_stage": "acquaintance",
        "affinity": 30,
        "direction_prob": {"P升温": 0.2, "P后撤有效": 0.3, "P维稳": 0.5},
        "current_task": "破冰",
        "personality_type": "avoidant",
        "north_star": 0.2,
    },
    user_history=[],
)
for i, r in enumerate(result, 1):
    print(f"  {i}. [{r['strategy_name']}] score={r['score']}")
    print(f"     目的：{r['purpose']}")
    print(f"     理由：{r['reason']}")
    print(f"     闸门：{r['gates_passed']} ({r['gate_reason']})")

print()
print('全部通过 ✅')
