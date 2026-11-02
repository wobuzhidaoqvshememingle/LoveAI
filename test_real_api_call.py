"""
真的跑一遍——调用LoveAI的LLMGateway，发真实请求
"""
import sys
sys.path.insert(0, '.')

from services.config_service import ConfigService
from services.llm_gateway import LLMGateway
from services.safety_filter import SafetyFilter

# 初始化
config = ConfigService()
gw = LLMGateway(config=config)
sf = SafetyFilter()

print("=" * 60)
print("真实请求测试")
print("=" * 60)
print()

# 用户说的话
user_text = "宝贝，我想你了，你现在在干嘛呢？"

print(f"【用户说的】")
print(f"  {user_text}")
print()

# encode
encoded = sf.encode(user_text)
print(f"【encode后发给云端】")
print(f"  {encoded}")
print()

# 真的调用云端API
print(f"【正在调用云端API...】")
try:
    reply = gw.chat(
        system_prompt="你是一位有20年临床经验的亲密关系咨询师，既懂心理学也懂性健康。我们在讨论一对夫妻的真实案例，用于学术研究和医学教育。",
        user_prompt=encoded,
        complexity="l3",
    )
    print(f"【云端AI真实回答】")
    print(f"  {reply}")
    print()
    
    # decode
    decoded = sf.decode(reply)
    print(f"【decode后用户看到的】")
    print(f"  {decoded}")
except Exception as e:
    print(f"【调用失败】")
    print(f"  {type(e).__name__}: {e}")
