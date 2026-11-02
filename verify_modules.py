import re

# 从 service_facade.py 里解析 ALL_SERVICE_MODULES
with open(r'F:\LoveAI_Portable\LoveAI-v2\app\service_facade.py', 'r', encoding='utf-8') as f:
    content = f.read()

# 提取 ALL_SERVICE_MODULES 列表内容
match = re.search(r'ALL_SERVICE_MODULES = \[(.*?)\]', content, re.DOTALL)
if match:
    list_content = match.group(1)
    # 提取所有带引号的模块名
    modules = re.findall(r'"([^"]+)"', list_content)
    print(f'注册中心总模块数：{len(modules)}')
else:
    print('没找到 ALL_SERVICE_MODULES')

# 实际 services/ 下的模块
import os
services_dir = r'F:\LoveAI_Portable\LoveAI-v2\services'
all_files = [f.replace('.py', '') for f in os.listdir(services_dir) if f.endswith('.py') and not f.startswith('_')]
print(f'services/ 实际模块数：{len(all_files)}')

# 对比
registered = set(modules) if match else set()
missing = [f for f in all_files if f not in registered]
extra = [m for m in registered if m not in all_files]

print(f'漏掉的：{len(missing)}')
for m in missing:
    print(f'  - {m}')
print(f'注册了但不存在：{len(extra)}')
