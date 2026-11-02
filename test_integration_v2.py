import sys
sys.path.insert(0, '.')

# 1. 语法检查
print('=== 语法检查 ===')
import py_compile
for f in ['app/service_facade.py', 'services/chat_assist.py', 'services/game_system.py']:
    try:
        py_compile.compile(f, doraise=True)
        print(f'  {f}: OK')
    except py_compile.PyCompileError as e:
        print(f'  {f}: ERROR - {e}')

# 2. 模拟 generate_reply_candidates 返回结构
print()
print('=== 模拟代聊返回结构 ===')
from services.chat_assist import ChatAssistService
from services.game_system import get_game_system

gs = get_game_system()
gs.affinity = 45
ca = ChatAssistService()
result = ca.generate_replies('你在干嘛呢？')

print(f'返回顶层键：{list(result.keys())}')
print(f'回复条数：{len(result["replies"])}')
print(f'延迟建议：{result["delay_suggestion"]["label"]}')
print(f'人工复核开关：{result["human_review_enabled"]}')
print(f'会话状态：{result["session_state"]}')
for i, r in enumerate(result['replies']):
    print(f'  回复{i+1} [{r["style_name"]}] needs_review={r["needs_review"]}')

# 3. game_system 状态
print()
print('=== 游戏状态 ===')
print(f'阶段：{gs.get_stage_name()}')
print(f'好感度：{gs.affinity}/100')
print(f'亲密度：{gs.intimacy}/100')
