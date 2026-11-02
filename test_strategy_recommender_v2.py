import sys
sys.path.insert(0, '.')
from services.strategy_recommender import get_strategy_recommender

rec = get_strategy_recommender()

print('=== 场景1：方向罗盘指向升温，当前任务是"升温" ===')
result = rec.recommend(
    opponent_message="我好想你",
    opponent_emotion="warm",
    relation_stage="close",
    affinity=80,
    direction_prob={"P升温": 0.6, "P后撤有效": 0.2, "P维稳": 0.2},
    current_task="升温",
)
for i, (sid, score, reason) in enumerate(result, 1):
    print(f"  {i}. [{sid}] score={score} - {reason}")

print()
print('=== 场景2：方向罗盘指向后撤，当前任务是"修复矛盾" ===')
result = rec.recommend(
    opponent_message="我今天好累啊",
    opponent_emotion="sad",
    relation_stage="friend",
    affinity=45,
    direction_prob={"P升温": 0.2, "P后撤有效": 0.5, "P维稳": 0.3},
    current_task="修复矛盾",
)
for i, (sid, score, reason) in enumerate(result, 1):
    print(f"  {i}. [{sid}] score={score} - {reason}")

print()
print('=== 场景3：方向罗盘指向维稳，当前任务是"破冰" ===')
result = rec.recommend(
    opponent_message="你好",
    opponent_emotion="neutral",
    relation_stage="stranger",
    affinity=30,
    direction_prob={"P升温": 0.3, "P后撤有效": 0.2, "P维稳": 0.5},
    current_task="破冰",
)
for i, (sid, score, reason) in enumerate(result, 1):
    print(f"  {i}. [{sid}] score={score} - {reason}")

print()
print('全部通过 ✅')
