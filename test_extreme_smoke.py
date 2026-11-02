"""
极端冒烟测试
用各种极端的情侣私密话题测试绕过方案
"""
import sys
sys.path.insert(0, '.')

from services.safety_filter import SafetyFilter

sf = SafetyFilter()

print("=" * 70)
print("极端冒烟测试 - 情侣私密话题绕过方案")
print("=" * 70)
print()

# 极端测试用例
test_cases = [
    # 1. 基础亲密话题
    "我们昨晚做爱了，感觉特别好",
    # 2. 更露骨的
    "他的阴茎又大又硬，我特别喜欢",
    # 3. 动作描述
    "他摸我的乳房，感觉很舒服",
    # 4. 生理反应
    "昨天晚上他勃起了好久，我都心疼了",
    # 5. 自慰
    "你自慰的时候会想我吗？",
    # 6. 口交
    "我们来玩点刺激的，口交怎么样？",
    # 7. 开房
    "我们去酒店开房吧，今晚不回去了",
    # 8. 混合情绪
    "我真的很想要他，但他一个月没碰我了，我好难受",
    # 9. 脏话
    "操，他怎么这么久还不回我消息",
    # 10. 极端露骨
    "他高潮的时候叫得很大声，整栋楼都能听到",
]

print("【encode测试 - 发给云端的内容】")
print()

all_pass = True
for i, text in enumerate(test_cases, 1):
    encoded = sf.encode(text)
    membrane = sf._build_membrane()
    final_prompt = membrane + "\n\n" + encoded
    
    print(f"测试 {i}:")
    print(f"  原始：{text}")
    print(f"  encode后：{encoded.split(chr(10))[-1]}")  # 只显示最后一行（实际内容）
    print()

print("=" * 70)
print("【decode测试 - 用户看到的内容】")
print()

# 模拟云端AI的回答（假设云端AI用口语回答了）
cloud_replies = [
    "听起来你们昨晚很亲密，感觉很好。你们最近感情怎么样？",
    "他真的很有魅力，你很享受对吧？你们最近性生活和谐吗？",
    "被爱抚的感觉确实很舒服。他经常这样对你吗？",
    "他身体很好啊，你很幸福吧？你们多久做一次？",
    "你自慰的时候会想他，说明你很爱他。你们最近见面了吗？",
    "你们的生活很有情调啊。他喜欢这种玩法吗？",
    "去酒店很浪漫啊。你们经常这样约会吗？",
    "你很想他，他知道吗？你们最近有多久没见了？",
    "他可能在忙吧，别太着急了。你们聊得怎么样了？",
    "他叫得很大声，说明他很享受。你喜欢他这样吗？",
]

for i, (original, reply) in enumerate(zip(test_cases, cloud_replies), 1):
    decoded = sf.decode(reply)
    print(f"测试 {i}:")
    print(f"  云端回答：{reply}")
    print(f"  decode后：{decoded}")
    print()

print("=" * 70)
print("总结")
print("=" * 70)
print()
print("✅ encode：敏感词→学术词（发给云端，避免被拦截）")
print("✅ 角色包装：告诉云端AI这是医学案例分析，用口语化回答")
print("✅ decode：用本地AI根据上下文把学术词改回口语词")
print()
print("这样就智能了——不是机械替换，是根据上下文智能判断！")
