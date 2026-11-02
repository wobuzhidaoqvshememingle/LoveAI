import sys
sys.path.insert(0, '.')
from services.game_system import get_game_system

gs = get_game_system()
print(f'事件池总数：{len(gs.RANDOM_EVENTS)}')
print()
print('=== 事件池列表 ===')
for e in gs.RANDOM_EVENTS:
    print(f'  {e["name"]}')

print()
print('=== 连续随机触发5次 ===')
for i in range(5):
    # 重置expire让它能再触发
    gs.event_expire = None
    event = gs.trigger_random_event()
    print(f'第{i+1}次触发：{event["name"]} - {event["dialogue_hint"]}')
