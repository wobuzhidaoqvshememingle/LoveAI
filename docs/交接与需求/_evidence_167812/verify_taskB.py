# -*- coding: utf-8 -*-
"""167812 任务B 验证：livekit SDK 本体探测 + 无凭证连接尝试的真实报错"""
import sys
sys.path.insert(0, r'F:\LoveAI_Portable\LoveAI-v2')

print('=== 1. SDK 版本 ===')
import livekit, livekit.agents
print('livekit', livekit.__version__ if hasattr(livekit, '__version__') else '(pkg)')
import importlib.metadata as md
for pkg in ('livekit', 'livekit-agents'):
    print(' ', pkg, md.version(pkg))

print('=== 2. LiveKitPipelineAdapter 实例化（services/voice_pipeline.py:922）===')
from services.voice_pipeline import LiveKitPipelineAdapter
ad = LiveKitPipelineAdapter(url=None, token=None)
print('livekit_available =', ad.livekit_available)
print('state =', ad.state)

print('=== 3. 无凭证 connect() 真实报错（fail-closed 设计）===')
try:
    ad.connect()
    print('  !! 未抛错（异常）')
except NotImplementedError as e:
    print('  NotImplementedError:', str(e)[:120])
except Exception as e:
    print('  ', type(e).__name__, str(e)[:120])

print('=== 4. 带假 URL/Token 连接尝试（应网络失败而非构造失败）===')
ad2 = LiveKitPipelineAdapter(url='wss://localhost:7880', token='fake_token_for_probe')
print('livekit_available =', ad2.livekit_available)
try:
    s = ad2.connect()
    print('  connect() 返回对象:', type(s).__name__)
except Exception as e:
    print('  ', type(e).__name__, ':', str(e)[:150])
