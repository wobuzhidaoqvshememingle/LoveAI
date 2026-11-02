# -*- coding: utf-8 -*-
"""通路1 验证：P1SqlcipherDirectAdapter 离线解密真实跑通。
纪律：密钥值绝不打印；只打印 是否取到/长度/掩码。原库只读。"""
import sys, os, traceback, dataclasses

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
os.chdir(ROOT)
sys.path.insert(0, ROOT)

from services import wechat_key_extractor as kx
from services.collectors import env
from services.collectors.pc.p1_sqlcipher import P1SqlcipherDirectAdapter

ACCT = r"E:\xwechat_files\wxid_01ahr1ba97o722_90eb"

def mask(k: str) -> str:
    return f"mask={k[:4]}...{k[-4:]} len={len(k)}hexchars"

try:
    print("==[1] available() ==")
    ad = P1SqlcipherDirectAdapter()
    av = ad.available()
    print("adapter_id =", ad.id, "| risk =", ad.risk_level)
    print("available  =", av.available)
    print("reason     =", av.reason)
    roots = env.xwechat_roots()
    print("xwechat_roots() ->", roots)

    print("==[2] locate message dbs ==")
    dbs = env.find_message_dbs(ACCT)
    print("account_root =", ACCT)
    print("message_dbs  =", [os.path.basename(d) for d in dbs])
    probe = dbs[0]

    print("==[3] key from cache (value never printed) ==")
    key, how = None, ""
    cached = kx.get_cached_key(probe)
    if cached and cached.get("key"):
        key, how = cached["key"], f"per-db cache (via {cached.get('method')})"
        print("per-db cache HIT:", how, "|", mask(key))
    else:
        print("per-db cache MISS")
        gpath = os.path.join(kx._CACHE_DIR, "_global.db")
        g = kx.get_cached_key(gpath)
        if g and g.get("key"):
            key, how = g["key"], f"global cache (via {g.get('method')})"
            print("global cache HIT:", how, "|", mask(key))

    if not key:
        print("==[3b] cache miss -> extract_key_auto(enable_high_risk=False, read-only) ==")
        res = kx.extract_key_auto(probe, version="4.x", enable_high_risk=False)
        print("extract ok =", res.get("ok"), "| method =", res.get("method"))
        for e in res.get("log", []):
            print("   route:", e)
        if res.get("ok"):
            key, how = res["key"], res.get("method")
            print("extracted:", how, "|", mask(key))

    if not key:
        print("FATAL: no usable key")
        sys.exit(2)

    print("==[4] collect(key, account_root) ==")
    msgs = ad.collect(key=key, account_root=ACCT)
    print("MESSAGE_COUNT =", len(msgs))
    for i, m in enumerate(msgs[:5]):
        c = m.content or ""
        print(f"--- msg[{i}] ---")
        print("  direction :", m.direction)
        print("  msg_type  :", m.msg_type)
        print("  timestamp :", m.timestamp)
        print("  content_len:", len(c), "| preview:", repr(c[:30]))
        print("  peer_id   :", m.peer_id, "| speaker:", m.speaker)
    print("==[DONE] PASS-ish, count =", len(msgs))
except Exception:
    print("==[EXCEPTION] ==")
    traceback.print_exc()
    sys.exit(1)
