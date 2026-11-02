import sys
sys.path.insert(0, '.')

from services.game_system import get_game_system

gs = get_game_system()

print("=" * 60)
print("游戏系统测试")
print("=" * 60)
print()

# 初始状态
print("【初始状态】")
print(gs.get_status_summary())
print()

# 记录一次互动
print("【用户说：宝贝，我想你了】")
gs.record_interaction("宝贝，我想你了", "我也想你了！")
print(gs.get_status_summary())
print()

# 触发随机事件
print("【触发随机事件】")
event = gs.trigger_random_event()
print(f"事件：{event['name']}")
print(f"描述：{event['description']}")
print(f"对话提示：{event['dialogue_hint']}")
print()

# 获取对话上下文
print("【对话上下文（给LLM用）】")
print(gs.get_dialogue_context())
print()

# 多聊几次，升级阶段
print("【多聊几次，升级阶段】")
for i in range(20):
    gs.record_interaction("今天过得怎么样？", "挺好的，你呢？")
print(gs.get_status_summary())
