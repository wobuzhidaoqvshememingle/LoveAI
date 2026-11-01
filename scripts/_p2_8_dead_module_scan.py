# -*- coding: utf-8 -*-
"""P2-8: services/*.py 可达性统计（死模块扫描）。

口径：
  - 被引用 = 全工程（app/services/ui/main.py/tests/scripts）的静态 import 中，
    出现过 "services.<模块名>"、"; <模块名>"（from <模块名> import / import <模块名>）
    或 services 内部相对导入 "from .<模块名>"。
  - 自身文件内的 import 不计。
  - 动态导入（importlib/__import__）单独列出人工核，不静默算活。
输出：总数 / 活模块数 / 死模块候选（含字节大小）/ 动态导入点。
"""
import ast
import os
import sys
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SERVICES_DIR = os.path.join(ROOT, "services")
SCAN_DIRS = ["app", "services", "ui", "tests", "scripts", "main.py", "bootstrap.py"]
SERVICES_PREFIX = "services."


def iter_py_files():
    seen = set()
    for item in SCAN_DIRS:
        p = os.path.join(ROOT, item)
        if os.path.isfile(p):
            if p.endswith(".py") and p not in seen:
                seen.add(p)
                yield p
        elif os.path.isdir(p):
            for dirpath, _dirnames, filenames in os.walk(p):
                for fn in filenames:
                    if fn.endswith(".py"):
                        fp = os.path.join(dirpath, fn)
                        if fp not in seen:
                            seen.add(fp)
                            yield fp


def scan():
    referenced = defaultdict(int)      # 模块名 -> 被引用次数
    dynamic_imports = []               # (file, line, text)
    services_files = sorted(
        fn[:-3] for fn in os.listdir(SERVICES_DIR)
        if fn.endswith(".py") and not fn.startswith("_") and fn != "__init__.py"
    )

    for fp in iter_py_files():
        try:
            tree = ast.parse(open(fp, encoding="utf-8").read(), filename=fp)
        except SyntaxError:
            continue
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    name = alias.name
                    if name.startswith(SERVICES_PREFIX):
                        referenced[name[len(SERVICES_PREFIX):]] += 1
            elif isinstance(node, ast.ImportFrom):
                mod = node.module or ""
                if mod.startswith(SERVICES_PREFIX):
                    referenced[mod[len(SERVICES_PREFIX):]] += 1
                elif mod == "services":
                    for a in node.names:
                        referenced[a.name] += 1
                elif mod and not mod.startswith(".") and mod.split(".")[0] in services_files:
                    # 顶层模块名直接引用（如 from memory_service import ...）
                    referenced[mod.split(".")[0]] += 1
                elif mod and mod.startswith(".") and mod.count(".") == 1:
                    # services 内部相对导入：from .xxx import ...
                    # 需要知道该文件属于 services 包
                    rel = os.path.relpath(fp, ROOT)
                    if rel.startswith("services") and mod[1:]:
                        referenced[mod[1:]] += 1
            elif isinstance(node, ast.Call):
                fn = node.func
                fname = ""
                if isinstance(fn, ast.Name):
                    fname = fn.id
                elif isinstance(fn, ast.Attribute):
                    fname = fn.attr
                if fname in ("import_module", "__import__"):
                    arg = ""
                    if node.args:
                        a = node.args[0]
                        arg = a.value if isinstance(a, ast.Constant) else "<expr>"
                    dynamic_imports.append((os.path.relpath(fp, ROOT), node.lineno, arg))

    dead = [m for m in services_files if referenced[m] == 0]
    live = [m for m in services_files if referenced[m] > 0]
    sizes = {}
    for m in services_files:
        p = os.path.join(SERVICES_DIR, m + ".py")
        sizes[m] = os.path.getsize(p) if os.path.exists(p) else 0

    print("== P2-8 可达性统计 ==")
    print("services/*.py 模块总数: %d (核对审查报告口径 187)" % len(services_files))
    print("被引用(活)模块: %d" % len(live))
    print("零引用(死)模块候选: %d" % len(dead))
    print("\n-- 零引用候选清单 (名 / 字节) --")
    for m in sorted(dead):
        print("  %-45s %d" % (m, sizes[m]))
    print("\n-- 动态导入点 (人工核对，防止误判) --")
    for rel, ln, arg in dynamic_imports:
        print("  %s:%d %s" % (rel, ln, arg))
    print("\nTOTAL_SIZE_DEAD=%d" % sum(sizes[m] for m in dead))


if __name__ == "__main__":
    scan()
