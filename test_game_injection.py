import sys
sys.path.insert(0, '.')

from services.llm_gateway import LLMGateway
from services.game_system import get_game_system

# 模拟测试
gs = get_game_system()
gs.add_affinity(20)
gs.add_intimacy(10)

print("【游戏状态】")
print(gs.get_dialogue_context())
print()

# 模拟chat调用
gw = LLMGateway.__new__(LLMGateway)

# 看看system_prompt会不会被注入游戏上下文
test_system_prompt = "你是一个友好的聊天助手"
test_user_prompt = "今天过得怎么样？"

# 手动模拟注入逻辑
try:
    game_context = gs.get_dialogue_context()
    if game_context:
        test_system_prompt = test_system_prompt + "\n\n【游戏状态】\n" + game_context
except Exception as e:
    print(f"注入失败：{e}")

print("【注入后的system_prompt】")
print(test_system_prompt)
