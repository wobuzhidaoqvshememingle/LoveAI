#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
代码审计：检查今晚接入的模块有没有bug
"""
import sys
sys.path.insert(0, '.')

issues = []

# 1. service_facade.py 语法检查
print('=== 1. service_facade.py 语法检查 ===')
import py_compile
try:
    py_compile.compile('app/service_facade.py', doraise=True)
    print('  ✅ 语法OK')
except py_compile.PyCompileError as e:
    issues.append(f'service_facade.py 语法错误：{e}')
    print(f'  ❌ 语法错误：{e}')

# 2. chat_assist.py 语法检查
print()
print('=== 2. chat_assist.py 语法检查 ===')
try:
    py_compile.compile('services/chat_assist.py', doraise=True)
    print('  ✅ 语法OK')
except py_compile.PyCompileError as e:
    issues.append(f'chat_assist.py 语法错误：{e}')
    print(f'  ❌ 语法错误：{e}')

# 3. game_system.py 语法检查
print()
print('=== 3. game_system.py 语法检查 ===')
try:
    py_compile.compile('services/game_system.py', doraise=True)
    print('  ✅ 语法OK')
except py_compile.PyCompileError as e:
    issues.append(f'game_system.py 语法错误：{e}')
    print(f'  ❌ 语法错误：{e}')

# 4. fourier_outline.py 语法检查
print()
print('=== 4. fourier_outline.py 语法检查 ===')
try:
    py_compile.compile('services/fourier_outline.py', doraise=True)
    print('  ✅ 语法OK')
except py_compile.PyCompileError as e:
    issues.append(f'fourier_outline.py 语法错误：{e}')
    print(f'  ❌ 语法错误：{e}')

# 5. 接口一致性检查：_chat_assist_to_overlay 返回 dict，generate_reply_candidates 消费 dict
print()
print('=== 5. 接口一致性检查 ===')
with open('app/service_facade.py', 'r', encoding='utf-8') as f:
    content = f.read()

# 检查 _chat_assist_to_overlay 返回类型声明
if 'def _chat_assist_to_overlay(self, chat_text: str) -> dict:' in content:
    print('  ✅ _chat_assist_to_overlay 返回类型是 dict')
else:
    issues.append('_chat_assist_to_overlay 返回类型不是 dict')
    print('  ❌ _chat_assist_to_overlay 返回类型不对')

# 检查 generate_reply_candidates 里消费 overlay_data["replies"]
if 'overlay_data["replies"]' in content:
    print('  ✅ generate_reply_candidates 正确消费 dict 格式')
else:
    issues.append('generate_reply_candidates 没有正确消费 dict 格式')
    print('  ❌ generate_reply_candidates 消费格式不对')

# 6. 模块注册中心完整性
print()
print('=== 6. 模块注册中心完整性 ===')
import re
import os

# 解析 ALL_SERVICE_MODULES
match = re.search(r'ALL_SERVICE_MODULES = \[(.*?)\]', content, re.DOTALL)
if match:
    modules = re.findall(r'"([^"]+)"', match.group(1))
    print(f'  注册了 {len(modules)} 个模块')
    
    # 检查 services/ 下所有 .py 文件是否都在列表里
    services_dir = 'services'
    all_files = [f.replace('.py', '') for f in os.listdir(services_dir) 
                 if f.endswith('.py') and not f.startswith('_')]
    
    missing = [f for f in all_files if f not in modules]
    if missing:
        issues.append(f'漏注册 {len(missing)} 个模块：{missing}')
        print(f'  ❌ 漏注册 {len(missing)} 个模块：{missing[:5]}...')
    else:
        print(f'  ✅ 全部 {len(all_files)} 个模块都已注册')

# 7. 关键方法存在性检查
print()
print('=== 7. 关键方法存在性检查 ===')
methods_to_check = [
    ('get_module', '模块注册中心'),
    ('list_modules', '模块列表'),
    ('generate_reply_candidates', '代聊回复'),
    ('_run_analysis', '核心分析'),
]
for method, desc in methods_to_check:
    if f'def {method}' in content:
        print(f'  ✅ {method}（{desc}）存在')
    else:
        issues.append(f'缺少方法：{method}')
        print(f'  ❌ {method}（{desc}）不存在')

# 总结
print()
print('=' * 50)
print(f'审计完成：发现 {len(issues)} 个问题')
if issues:
    for i, issue in enumerate(issues):
        print(f'  {i+1}. {issue}')
else:
    print('  ✅ 全部通过，无问题')
