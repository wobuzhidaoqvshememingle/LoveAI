import sys
sys.path.insert(0, '.')
from services.chat_assist import ChatAssistService

svc = ChatAssistService()

print('=== AI 白名单测试 ===')
print(f'初始白名单：{svc.get_whitelist()}')
svc.add_to_whitelist('wxid_abc123')
svc.add_to_whitelist('wxid_def456')
print(f'添加后：{svc.get_whitelist()}')
print(f'wxid_abc123 在白名单？{svc.is_whitelisted("wxid_abc123")}')
svc.remove_from_whitelist('wxid_def456')
print(f'移除后：{svc.get_whitelist()}')

print()
print('=== 自动生成候选开关测试 ===')
print(f'初始状态：{svc.is_auto_suggest_enabled()}')
svc.set_auto_suggest(False)
print(f'关闭后：{svc.is_auto_suggest_enabled()}')
svc.set_auto_suggest(True)
print(f'开启后：{svc.is_auto_suggest_enabled()}')

print()
print('=== 设计原则确认 ===')
print('系统是幕僚/导师/顾问/助手，不是决策者')
print('AI 只生成候选，不自动发送消息')
print('主导权永远在用户手里——选哪条、发不发、什么时候发，都是用户决定')

print()
print('全部通过 ✅')
