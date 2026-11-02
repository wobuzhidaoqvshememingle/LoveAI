import sys
sys.path.insert(0, '.')
import re
import importlib

# 从 service_facade.py 里解析 ALL_SERVICE_MODULES
with open(r'app/service_facade.py', 'r', encoding='utf-8') as f:
    content = f.read()
match = re.search(r'ALL_SERVICE_MODULES = \[(.*?)\]', content, re.DOTALL)
list_content = match.group(1)
modules = re.findall(r'"([^"]+)"', list_content)

available = []
unavailable = []

for name in modules:
    try:
        mod = importlib.import_module(f"services.{name}")
        available.append(name)
    except Exception as e:
        unavailable.append((name, str(e)[:50]))

print(f'总模块：{len(modules)}')
print(f'可导入：{len(available)}')
print(f'不可导入：{len(unavailable)}')
print()
if unavailable:
    print('=== 不可导入模块 ===')
    for name, err in unavailable:
        print(f'  {name}: {err}')
