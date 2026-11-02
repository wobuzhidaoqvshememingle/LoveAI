# -*- coding: utf-8 -*-
"""167812 B收尾：LiveKit 管线逐层最小可验证（.venv python, 项目根 F:\\LoveAI_Portable\\LoveAI-v2）"""
import sys, os, socket, asyncio, traceback, importlib.metadata as md
sys.path.insert(0, r'F:\LoveAI_Portable\LoveAI-v2\services')

print('=== L0: SDK 导入与版本 ===')
try:
    import livekit, livekit.agents
    print('livekit', md.version('livekit'), '| livekit.agents', md.version('livekit-agents'))
except Exception as e:
    print('L0 FAIL', repr(e)); sys.exit(1)

print('=== L1: adapter 实例化（无 url/token）===')
import voice_pipeline
ad = voice_pipeline.LiveKitPipelineAdapter(url=None, token=None)
print('livekit_available =', ad.livekit_available, '| state =', ad.state, '| is_running =', ad.is_running)

print('=== L2: connect() 无凭证（设计上 fail-closed）===')
try:
    ad.connect()
    print('connect() returned:', ad._agent_session)
except NotImplementedError as e:
    print('NotImplementedError(设计fail-closed):', str(e)[:90])
except Exception as e:
    print('OTHER:', repr(e))

print('=== L2b: connect() 假凭证 → AgentSession 构造层 ===')
ad2 = voice_pipeline.LiveKitPipelineAdapter(url='wss://fake.invalid:7880', token='fake-jwt')
print('livekit_available(ad2) =', ad2.livekit_available)
try:
    ad2.connect()
    print('AgentSession 构造成功:', type(ad2._agent_session).__name__, '| connected =', ad2._connected)
except Exception as e:
    print('构造层失败:', repr(e)[:160])

print('=== L3: 探活（1次, 2-3s超时）===')
def probe(host, port, tmo):
    s = socket.socket(); s.settimeout(tmo)
    try:
        s.connect((host, port)); return f'OPEN {host}:{port}'
    except Exception as e:
        return f'CLOSED/UNREACHABLE {host}:{port} -> {type(e).__name__} {e}'
    finally:
        s.close()
print('本机7880:', probe('127.0.0.1', 7880, 2))
print('局域网扫描略(范围外); cloud.livekit.io:443:', probe('cloud.livekit.io', 443, 3))

print('=== 完成 ===')
