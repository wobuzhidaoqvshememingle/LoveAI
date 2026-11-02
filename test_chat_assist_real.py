import sys
sys.path.insert(0, '.')

from services.config_service import ConfigService
from services.llm_gateway import LLMGateway
from services.chat_assist import ChatAssistService

# 初始化
config = ConfigService()
gw = LLMGateway(config=config)
ca = ChatAssistService(llm_gateway=gw)

print("=" * 60)
print("代聊功能真实测试")
print("=" * 60)
print()

# 测试：对方刚说"你在干嘛呢？"
user_message = "你在干嘛呢？"
context = "你们是情侣，认识了3个月，关系还不错"

print(f"【对方刚说的话】")
print(f"  {user_message}")
print()

# 生成3条回复
print(f"【正在生成3条不同风格回复...】")
replies = ca.generate_replies(user_message, context=context)

print()
print(f"【生成结果】")
for i, reply in enumerate(replies, 1):
    print(f"  {i}. [{reply['style_name']}] {reply['reply_text']}")
print()

# 测试另一个场景
print(f"【测试场景2：对方说'我今天好难过'】")
user_message2 = "我今天好难过"
replies2 = ca.generate_replies(user_message2, context=context)
for i, reply in enumerate(replies2, 1):
    print(f"  {i}. [{reply['style_name']}] {reply['reply_text']}")
