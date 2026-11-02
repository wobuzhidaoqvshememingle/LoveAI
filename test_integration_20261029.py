import sys
sys.path.insert(0, '.')
from services.game_system import get_game_system
from services.chat_assist import get_chat_assist_service

# 1. game_system 定时任务真触发
gs = get_game_system()
gs.add_scheduled_task('morning_greet')
gs.add_scheduled_task('goodnight')
triggered = gs.check_due_tasks()
print('=== 定时任务触发测试 ===')
for t in triggered:
    name = t['name']
    msg = t['message']
    print(f'触发：{name} -> {msg}')
if not triggered:
    print('当前时间不在窗口内（正常，按当前时刻判断）')

# 2. chat_assist 融合验证
ca = get_chat_assist_service()
print()
print('=== 代聊融合验证 ===')
print(f'人工复核开关：{ca.human_review_enabled}')
print(f'会话状态：{ca.session_state}')
delay = ca._suggest_reply_delay({'stage': 'stranger'})
print(f'陌生人阶段延迟建议：{delay["label"]}（{delay["reason"]}）')
delay2 = ca._suggest_reply_delay({'stage': 'lover'})
print(f'爱人阶段延迟建议：{delay2["label"]}（{delay2["reason"]}）')

# 3. generate_replies 返回结构验证
print()
print('=== generate_replies 返回结构 ===')
result = ca.generate_replies('你在干嘛呢？')
print(f'返回顶层键：{list(result.keys())}')
print(f'delay_suggestion：{result["delay_suggestion"]["label"]}')
print(f'human_review_enabled：{result["human_review_enabled"]}')
print(f'会话状态：{result["session_state"]}')
for i, r in enumerate(result['replies']):
    print(f'  回复{i+1} [{r["style_name"]}] needs_review={r["needs_review"]} safety_leak={r["safety_leak"]}')
