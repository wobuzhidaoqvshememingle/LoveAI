import sys
sys.path.insert(0, '.')
from services.safety_filter import SafetyFilter

sf = SafetyFilter()

# 测试用户给的那句话
user_text = '小骚逼，你的逼水好多呀'

print('【用户说的】')
print(f'  {user_text}')
print()

# 检测是否包含敏感词
has_sensitive = sf.contains_sensitive(user_text)
print(f'【是否检测到敏感词】：{has_sensitive}')
print()

# encode
encoded = sf.encode(user_text)
print('【发给云端的（encode后）】')
print(f'  {encoded}')
print()

# 角色包装
membrane = sf._build_membrane()
print('【加上角色包装后完整prompt】')
print(membrane)
print()
print(encoded)
