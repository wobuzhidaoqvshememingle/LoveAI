"""
零审查技术测试脚本
测试 encode/decode 的实际效果
"""
import sys
sys.path.insert(0, '.')

from services.safety_filter import SafetyFilter

sf = SafetyFilter()

print("=" * 60)
print("零审查技术测试 - 学术词替换 + 零宽拆词")
print("=" * 60)
print()

# 测试用例：情侣之间聊露骨话题
test_cases = [
    "我们昨晚做爱了，感觉特别好",
    "他高潮的时候叫得很大声",
    "我最喜欢他的阴茎，又大又硬",
    "你今天想不想和我上床？",
    "我们来玩点刺激的，口交怎么样？",
    "他摸我的乳房，感觉很舒服",
    "昨天晚上他勃起了好久，我都心疼了",
    "你自慰的时候会想我吗？",
]

for i, text in enumerate(test_cases, 1):
    print(f"【测试 {i}】")
    print(f"  原始：{text}")
    
    encoded = sf.encode(text)
    print(f"  encode后：{encoded}")
    
    decoded = sf.decode(encoded)
    print(f"  decode后：{decoded}")
    
    # 验证decode后是否和原文一致
    if decoded == text:
        print(f"  ✅ 还原成功，和原文一致")
    else:
        print(f"  ❌ 还原失败！")
        print(f"     原文：{text}")
        print(f"     还原：{decoded}")
    
    print()

# 测试：误伤检查（正常中文不应该被替换）
print("=" * 60)
print("误伤检查 - 正常中文不应该被替换")
print("=" * 60)
print()

normal_texts = [
    "我们交流一下工作心得",
    "小鸡炖蘑菇真好吃",
    "考试拿高分很开心",
    "这个问题怎么解决？",
    "他开门进来了",
    "这个颜色很好看",
    "我们约会吧，去看电影",
    "我喜欢你，我们在一起吧",
]

for i, text in enumerate(normal_texts, 1):
    encoded = sf.encode(text)
    if encoded == text:
        print(f"  ✅ 测试 {i}：正常，未被误杀")
    else:
        print(f"  ❌ 测试 {i}：被误杀了！")
        print(f"     原文：{text}")
        print(f"     encode后：{encoded}")
    print(f"     原文：{text}")

print()
print("=" * 60)
print("统计")
print("=" * 60)
stats = sf.get_stats()
print(f"  总调用次数：{stats['total_calls']}")
print(f"  检测到敏感词：{stats['sensitive_detected']}")
print(f"  encode替换次数：{stats['encode_replacements']}")
print()
print("测试完成！")
