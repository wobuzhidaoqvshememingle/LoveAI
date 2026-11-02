import sys
sys.path.insert(0, '.')

from services.chat_assist import get_chat_assist_service

# 初始化
ca = get_chat_assist_service()

print("=" * 60)
print("代聊功能测试")
print("=" * 60)
print()

# 测试：对方刚说"你在干嘛呢？"
user_message = "你在干嘛呢？"
context = "你们是情侣，刚聊了几句"

print(f"【对方刚说的话】")
print(f"  {user_message}")
print()

# 生成3条回复
replies = ca.generate_replies(user_message, context=context)

print(f"【生成的3条回复】")
for i, reply in enumerate(replies, 1):
    print(f"  {i}. [{reply['style_name']}] {reply['reply_text']}")
print()

# 测试另一个场景
print(f"【测试场景2：对方说'我们分手吧'】")
user_message2 = "我们分手吧"
replies2 = ca.generate_replies(user_message2, context=context)
for i, reply in enumerate(replies2, 1):
    print(f"  {i}. [{reply['style_name']}] {reply['reply_text']}")
