import sys
sys.path.insert(0, '.')

print('=' * 50)
print('全量问题排查')
print('=' * 50)

# 1. 检查所有模块导入
print('\n【1】模块导入检查')
import os
svc_dir = 'services'
py_files = [f for f in os.listdir(svc_dir) if f.endswith('.py') and not f.startswith('_')]
failed_imports = []
for f in py_files:
    mod_name = f[:-3]
    try:
        __import__(f'services.{mod_name}')
    except Exception as e:
        failed_imports.append((mod_name, str(e)[:80]))
print(f'  总模块: {len(py_files)}')
print(f'  导入失败: {len(failed_imports)}个')
for mod, err in failed_imports:
    print(f'    - {mod}: {err}')

# 2. 检查核心模块是否接入主流程
print('\n【2】核心模块接入检查')
core_modules = [
    'strategy_recommender',
    'strategy_history',
    'chat_summarizer',
    'direction_compass',
    'task_engine',
    'personality_strategy',
    'chat_assist',
]
for mod in core_modules:
    try:
        __import__(f'services.{mod}')
        print(f'  ✅ {mod} 存在且可导入')
    except:
        print(f'  ❌ {mod} 缺失或导入失败')

# 3. 检查需求日志里的编号是否连续
print('\n【3】需求日志编号检查')
import re
with open('docs/交接与需求/LoveAI需求日志_融会贯通版.md', 'r', encoding='utf-8') as f:
    content = f.read()

# 找C开头的编号
c_ids = re.findall(r'\|\s*C(\d+)\s*\|', content)
c_nums = sorted([int(x) for x in c_ids])
print(f'  C系列编号: C1 ~ C{max(c_nums)}，共{len(c_nums)}个')

# 找不连续的地方
expected = set(range(1, max(c_nums)+1))
actual = set(c_nums)
missing = expected - actual
if missing:
    print(f'  缺失的编号: {sorted(missing)}')
else:
    print(f'  编号连续，无缺失')

# 4. 检查文件大小
print('\n【4】关键文件大小检查')
key_files = [
    'services/chat_assist.py',
    'services/strategy_recommender.py',
    'services/strategy_history.py',
    'services/chat_summarizer.py',
    'docs/交接与需求/LoveAI需求日志_融会贯通版.md',
]
for f in key_files:
    if os.path.exists(f):
        size = os.path.getsize(f)
        lines = len(open(f, 'r', encoding='utf-8').readlines())
        print(f'  {f}: {size}字节, {lines}行')
    else:
        print(f'  ❌ {f} 不存在')

print('\n' + '=' * 50)
print('排查完成')
print('=' * 50)
