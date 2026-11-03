# -*- coding: utf-8 -*-
"""G7f P1-7 验证：engine.py 真 import key_router + KeyPoolRotator 轮换真启用。"""
import sys, os
sys.path.insert(0, os.path.join(os.path.abspath("."), "gateway"))

# 1) engine.py 真 import key_router（通过模块对象检查）
import ast
src = open("gateway/app/core/engine.py", encoding="utf-8").read()
tree = ast.parse(src)
imports = [n for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)]
imp = [f"{n.module}:{a.name}" for n in imports for a in n.names]
print("=== 1) engine.py import key_router ===")
print("   key_router 相关 import:", [x for x in imp if "key_router" in x])

# 2) KeyPoolRotator 轮换真启用
from app.core.key_router import KeyPoolRotator
pool = KeyPoolRotator(["sk-AAAA1111", "sk-BBBB2222", "sk-CCCC3333"])
print("\n=== 2) KeyPoolRotator 轮换（3 把 key） ===")
seq = [pool.next_key()[-4:] for _ in range(3)]
print("   round-robin 尾4位序列:", seq)
pool.mark_failure("sk-AAAA1111")
nxt = pool.next_key()
print("   mark_failure(…1111) 后下一把尾4位:", nxt[-4:], "(应跳过 1111)")
print("   snapshot:", pool.snapshot())

# 3) 单 key 退化（行为不变）
single = KeyPoolRotator(["sk-only9999"])
print("   单 key 池:", [single.next_key()[-4:] for _ in range(2)])
print("DONE")
