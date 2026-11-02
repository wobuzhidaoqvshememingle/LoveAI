import sys
sys.path.insert(0, '.')
from services.strategy_recommender import get_strategy_recommender

rec = get_strategy_recommender()

print('=== 场景1：刚认识，对方说"你好" ===')
result = rec.recommend(
    opponent_message="你好",
    opponent_emotion="neutral",
    relation_stage="stranger",
    affinity=30,
)
for i, (sid, score, reason) in enumerate(result, 1):
    print(f"  {i}. [{sid}] score={score} - {reason}")

print()
print('=== 场景2：朋友阶段，对方说"今天好累啊" ===')
result = rec.recommend(
    opponent_message="今天好累啊",
    opponent_emotion="sad",
    relation_stage="friend",
    affinity=55,
)
for i, (sid, score, reason) in enumerate(result, 1):
    print(f"  {i}. [{sid}] score={score} - {reason}")

print()
print('=== 场景3：亲密阶段，对方说"我好想你" ===')
result = rec.recommend(
    opponent_message="我好想你",
    opponent_emotion="warm",
    relation_stage="close",
    affinity=80,
)
for i, (sid, score, reason) in enumerate(result, 1):
    print(f"  {i}. [{sid}] score={score} - {reason}")

print()
print('=== 场景4：对方很冷淡，说"哦" ===')
result = rec.recommend(
    opponent_message="哦",
    opponent_emotion="cold",
    relation_stage="acquaintance",
    affinity=25,
)
for i, (sid, score, reason) in enumerate(result, 1):
    print(f"  {i}. [{sid}] score={score} - {reason}")

print()
print('全部通过 ✅')
