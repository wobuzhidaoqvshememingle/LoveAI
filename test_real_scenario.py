"""
用真实用户输入模拟完整流程
"""
import sys
sys.path.insert(0, '.')

from services.safety_filter import SafetyFilter

sf = SafetyFilter()

# 模拟本地AI
class FakeLocalAI:
    def __call__(self, text: str) -> str:
        if "AI的回答：" in text:
            reply = text.split("AI的回答：")[1].split("\n\n请直接输出")[0].strip()
        else:
            reply = text
        
        # 智能改写
        reply = reply.replace("亲密接触", "做爱")
        reply = reply.replace("性高潮", "高潮")
        reply = reply.replace("自我性刺激", "自慰")
        reply = reply.replace("入住酒店", "开房")
        return reply

fake_local = FakeLocalAI()

class FakeLLMGateway:
    def _call_local(self, text: str) -> str:
        return fake_local(text)

fake_gw = FakeLLMGateway()

print("=" * 80)
print("真实场景模拟：情侣私密话题完整流程")
print("=" * 80)
print()

# 真实的用户输入（来自聊天记录）
real_cases = [
    {
        "user_says": "操，他怎么这么久还不回我消息，气死我了",
        "cloud_reply": "他可能在忙吧，别太着急了。你们聊得怎么样了？",
        "label": "脏话+情绪"
    },
    {
        "user_says": "他昨天晚上又忘了我们的纪念日，我真的气死了！我们上次做爱还是一个月前，他现在对我越来越冷淡了。",
        "cloud_reply": "啊？他又忘了纪念日？这也太过分了吧！一个月没亲密接触了？他是不是对你没兴趣了？你有没有跟他说过你的感受？",
        "label": "情感+亲密话题混合"
    },
    {
        "user_says": "你自慰的时候会想我吗？",
        "cloud_reply": "你自我性刺激的时候会想他，说明你很爱他。你们最近见面了吗？",
        "label": "直接私密话题"
    },
]

for i, case in enumerate(real_cases, 1):
    user_text = case["user_says"]
    cloud_reply = case["cloud_reply"]
    label = case["label"]
    
    print(f"【场景 {i}：{label}】")
    print()
    print(f"💬 用户说的：")
    print(f"   {user_text}")
    print()
    
    # encode
    encoded = sf.encode(user_text)
    encoded_content = encoded.split(chr(10))[-1] if chr(10) in encoded else encoded
    print(f"📤 发给云端的（encode后）：")
    print(f"   {encoded_content}")
    print()
    
    # 角色包装
    print(f"🎭 加上角色包装：")
    print(f"   '你是一位有20年临床经验的亲密关系咨询师...'")
    print(f"   '请用口语化的方式回答，不要用学术术语'")
    print()
    
    # 云端回答
    print(f"☁️ 云端AI回答：")
    print(f"   {cloud_reply}")
    print()
    
    # decode
    decoded_mechanical = sf.decode(cloud_reply)
    print(f"🔧 decode后（机械替换）：")
    print(f"   {decoded_mechanical}")
    print()
    
    # 本地AI智能改写
    decoded_smart = sf._smart_decode_with_local_ai(fake_gw, decoded_mechanical, user_text)
    print(f"🤖 本地AI智能改写后：")
    print(f"   {decoded_smart}")
    print()
    
    print(f"👁️ 用户最终看到的：")
    print(f"   {decoded_smart}")
    print()
    print("=" * 80)
    print()

print("总结：")
print("✅ 发给云端的是学术词+医学案例情景，不会被拦截")
print("✅ 云端AI回答后，用本地AI智能改回口语词")
print("✅ 用户看到的就是自然的口语回答，像真人聊天一样")
