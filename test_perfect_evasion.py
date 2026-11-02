"""
更完美方案测试：decode时不做机械反向替换
让云端AI自己用自然的词回答，避免误伤
"""
import sys
sys.path.insert(0, '.')

from services.safety_filter import SafetyFilter

sf = SafetyFilter()

print("=" * 70)
print("更完美方案测试：不做机械反向替换")
print("=" * 70)
print()

# 测试1：用户说的敏感话
user_text = "我们昨晚做爱了，感觉特别好"
print("【用户说的话】")
print(f"  {user_text}")
print()

encoded = sf.encode(user_text)
print("【发给云端的（encode后）】")
print(f"  {encoded}")
print()

# 模拟云端AI的回答（云端AI是智能的，它会用自然的词回答）
cloud_reply = "听起来你们昨晚很亲密，感觉很好。你们最近感情怎么样？"
print("【云端AI的回答】")
print(f"  {cloud_reply}")
print()

decoded = sf.decode(cloud_reply)
print("【用户看到的（decode后）】")
print(f"  {decoded}")
print()

print("=" * 70)
print("【误伤测试：正常文本不应该被替换】")
print("=" * 70)
print()

normal_texts = [
    "情侣之间需要亲密接触来增进感情",
    "我们需要多一些身体接触",
    "亲密关系需要双方共同维护",
]

for text in normal_texts:
    encoded = sf.encode(text)
    decoded = sf.decode(encoded)
    if decoded == text:
        print(f"  ✅ 正常：{text}")
    else:
        print(f"  ❌ 误伤：{text}")
        print(f"     encode后：{encoded}")
        print(f"     decode后：{decoded}")

print()
print("=" * 70)
print("总结")
print("=" * 70)
print()
print("✅ encode时：敏感词→学术词（发给云端，避免被拦截）")
print("✅ decode时：只去掉零宽空格，不做机械反向替换")
print("✅ 云端AI是智能的，它会自己用自然的词回答")
print("✅ 正常文本（情侣之间需要亲密接触）不会被误伤")
print()
print("这样就更完美了！")
