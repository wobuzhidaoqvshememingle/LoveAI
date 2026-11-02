import os
import re
import sys

root = r'F:\LoveAI_Portable\LoveAI-v2'
services_dir = os.path.join(root, 'services')

# 1. services 下所有 .py 文件
all_services = [f for f in os.listdir(services_dir) if f.endswith('.py') and not f.startswith('_')]
print(f'services/ 总模块数：{len(all_services)}')

# 2. 主链路文件
main_files = [
    os.path.join(root, 'main.py'),
    os.path.join(root, 'app', 'service_facade.py'),
    os.path.join(root, 'services', 'llm_gateway.py'),
]

# 3. 收集主链路里所有 import 的服务模块
imported = set()
for mf in main_files:
    if not os.path.exists(mf):
        continue
    with open(mf, 'r', encoding='utf-8', errors='ignore') as f:
        content = f.read()
    # 匹配 from services.xxx import 或 from .xxx import
    for m in re.finditer(r'from\s+(?:services\.)?(\w+)\s+import', content):
        mod = m.group(1) + '.py'
        if mod in all_services:
            imported.add(mod)
    for m in re.finditer(r'import\s+(\w+)', content):
        mod = m.group(1) + '.py'
        if mod in all_services:
            imported.add(mod)

print(f'主链路已接入：{len(imported)}')
print(f'孤儿模块（未接入）：{len(all_services) - len(imported)}')
print()

# 4. 列出孤儿模块
orphans = sorted(set(all_services) - imported)
print('=== 孤儿模块列表 ===')
for o in orphans:
    size = os.path.getsize(os.path.join(services_dir, o))
    print(f'  {o} ({size} bytes)')
