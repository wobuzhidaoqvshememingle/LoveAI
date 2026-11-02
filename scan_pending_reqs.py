import re

log_path = r'F:\LoveAI_Portable\LoveAI-v2\docs\交接与需求\LoveAI需求日志_融会贯通版.md'
with open(log_path, 'r', encoding='utf-8') as f:
    content = f.read()

# 匹配表格行：| ID | 需求 | 优先级 | 状态 | 代码/证据 |
# 找所有状态列是 ⬜ 或 🟡 的行
lines = content.split('\n')
pending = []
in_progress = []

for line in lines:
    if not line.startswith('|'):
        continue
    parts = [p.strip() for p in line.split('|')]
    if len(parts) < 6:
        continue
    # parts: ['', ID, 需求, 优先级, 状态, 证据, '']
    status = parts[4]
    req_id = parts[1]
    req = parts[2]
    
    if '⬜' in status:
        pending.append((req_id, req, status))
    elif '🟡' in status:
        in_progress.append((req_id, req, status))

print(f'=== 未实现（⬜）：{len(pending)} 项 ===')
for rid, req, st in pending:
    print(f'  {rid}: {req[:60]}')

print()
print(f'=== 部分完成（🟡）：{len(in_progress)} 项 ===')
for rid, req, st in in_progress:
    print(f'  {rid}: {req[:60]}')

print()
print(f'合计未闭环：{len(pending) + len(in_progress)} 项')
