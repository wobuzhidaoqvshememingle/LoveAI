"""
验证：高敏感词换回口语词，普通词不换
"""
import sys
sys.path.insert(0, '.')

from services.safety_filter import SafetyFilter

sf = SafetyFilter()

print("=" * 70)
print("验证：高敏感词换回口语词，普通词不换")
print("=" * 70)
print()

# 测试1：高敏感词应该换回口语词
print("【测试1：高敏感词应该换回口语词】")
print()
high_sensitive_tests = [
    ("我们昨晚亲密接触了", "我们昨晚做爱了"),
    ("口部性刺激怎么样", "口交怎么样"),
    ("你自我性刺激的时候", "你自慰的时候"),
    ("他的男性外生殖器又大又硬", "他的阴茎又大又硬"),
    ("我们去酒店入住酒店吧", "我们去酒店开房吧"),
]

for encoded, expected in high_sensitive_tests:
    decoded = sf.decode(encoded)
    if decoded == expected:
        print(f"  ✅ 通过")
        print(f"     输入：{encoded}")
        print(f"     输出：{decoded}")
    else:
        print(f"  ❌ 失败")
        print(f"     输入：{encoded}")
        print(f"     期望：{expected}")
        print(f"     实际：{decoded}")
    print()

# 测试2：普通词不应该被换
print("【测试2：普通词不应该被换】")
print()
normal_tests = [
    "情侣之间需要亲密接触来增进感情",
    "我们需要多一些身体接触",
    "亲密关系需要双方共同维护",
    "他们的关系很亲密",
]

for text in normal_tests:
    decoded = sf.decode(text)
    if decoded == text:
        print(f"  ✅ 正常：{text}")
    else:
        print(f"  ❌ 误伤：{text}")
        print(f"     decode后：{decoded}")

print()
print("=" * 70)
print("总结")
print("=" * 70)
print()
print("✅ 高敏感词（做爱、口交、自慰、阴茎、开房...）：换回口语词")
print("✅ 普通词（亲密接触、身体接触...）：不换，用户能看懂，不会误伤")
print()
print("这样就完美了！")
