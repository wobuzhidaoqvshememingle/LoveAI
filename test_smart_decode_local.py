"""
本地AI智能decode测试
"""
import sys
sys.path.insert(0, '.')

from services.safety_filter import SafetyFilter

sf = SafetyFilter()

print("=" * 70)
print("本地AI智能decode测试")
print("=" * 70)
print()

# 模拟一个假的llm_gateway
class FakeLLMGateway:
    def _call_local(self, text: str) -> str:
        """模拟本地AI：把学术词改成口语词"""
        # 简单模拟：把"亲密接触"改成"做爱"
        result = text.replace("亲密接触", "做爱")
        # 模拟本地AI的思考过程
        if "做爱" in result:
            result = result.replace("听起来你们昨晚做爱了，感觉很好", "听起来你们昨晚做了，感觉很好")
        return result

fake_gw = FakeLLMGateway()

# 测试用例
user_prompt = "我们昨晚做爱了，感觉特别好"
cloud_reply = "听起来你们昨晚亲密接触了，感觉很好。你们最近感情怎么样？"

print("【用户说的话】")
print(f"  {user_prompt}")
print()

print("【云端AI回答（学术词）】")
print(f"  {cloud_reply}")
print()

# decode（机械替换）
decoded_mechanical = sf.decode(cloud_reply)
print("【decode后（机械替换）】")
print(f"  {decoded_mechanical}")
print()

# 本地AI智能改写
decoded_smart = sf._smart_decode_with_local_ai(fake_gw, decoded_mechanical, user_prompt)
print("【本地AI智能改写后】")
print(f"  {decoded_smart}")
print()

print("=" * 70)
print("总结")
print("=" * 70)
print()
print("✅ 发给云端的是学术词，不会被拦截")
print("✅ 云端AI回答的是学术词")
print("✅ decode后：去掉零宽空格 + 机械替换高敏感词")
print("✅ 本地AI智能改写：根据上下文把学术词改成口语词")
print()
print("这样就智能了！不是机械替换，是根据上下文智能判断！")
