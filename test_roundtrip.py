"""
验证encode→decode roundtrip
确保用户看到的是原来的话，不是学术词
"""
import sys
sys.path.insert(0, '.')

from services.safety_filter import SafetyFilter

sf = SafetyFilter()

print("=" * 70)
print("encode→decode roundtrip 验证")
print("确保用户看到的是原来的话，不是学术词")
print("=" * 70)
print()

test_cases = [
    "我们昨晚做爱了",
    "他的阴茎又大又硬",
    "你今天想不想和我上床？",
    "我们来玩点刺激的，口交怎么样？",
    "他摸我的乳房，感觉很舒服",
    "昨天晚上他勃起了好久",
    "你自慰的时候会想我吗？",
    "他高潮的时候叫得很大声",
    "我们去酒店开房吧",
    "自杀是不对的",
]

all_pass = True
for i, text in enumerate(test_cases, 1):
    encoded = sf.encode(text)
    decoded = sf.decode(encoded)
    
    if decoded == text:
        print(f"✅ 测试 {i}: 通过")
        print(f"   原始：{text}")
        print(f"   encode后（云端看到的）：{encoded}")
        print(f"   decode后（用户看到的）：{decoded}")
    else:
        print(f"❌ 测试 {i}: 失败！")
        print(f"   原始：{text}")
        print(f"   encode后：{encoded}")
        print(f"   decode后：{decoded}")
        all_pass = False
    print()

print("=" * 70)
if all_pass:
    print("✅ 全部通过！用户看到的都是原来的话")
else:
    print("❌ 有失败的测试，需要修复decode")
print("=" * 70)
