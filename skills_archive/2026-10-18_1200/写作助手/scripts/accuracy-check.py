#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
准确性检查：写完文章后自动扫一遍，找出可能不准确的地方。
不是改内容，是标出来让你自己看。
"""
import sys
import re

# 常见错误/夸大/编造模式
CHECKS = [
    (r'100%|百分百|根治|包治百病|彻底治愈', '夸大效果，医学上很少有100%有效的事'),
    (r'所有女人|所有男人|每个人都', '绝对化表述，个体差异很大'),
    (r'研究表明.*?[0-9]+%.*?的人', '检查这个数据是不是编造的'),
    (r'根据.{2,10}大学.{2,10}研究', '检查这个研究是不是真实存在'),
    (r'阴茎.{0,5}厘米|长度.{0,5}[0-9]+.{0,5}厘米', '检查数字是否准确，不要乱编'),
    (r'G点.{0,10}(每个人|一定|必须)', 'G点不是所有人都有，不要绝对化'),
    (r'潮吹.{0,10}(必须|一定|每个女人)', '潮吹不是所有人都会'),
    (r'处女.{0,10}(纯洁|肮脏)', '不要给处女加道德评判'),
    (r'自慰.{0,10}(有害|伤身|肾虚)', '自慰是正常行为，不要妖魔化'),
    (r'伟哥.{0,10}(壮阳|增大)', 'PDE5抑制剂不能增大，只是帮助勃起'),
    (r'春药|催情药|迷情药', '没有科学证明有效的催情药'),
    (r'增大.{0,5}手术|阴茎延长', '增大手术效果有限且有风险，要说明'),
]

def check_text(text):
    warnings = []
    for pattern, note in CHECKS:
        matches = re.findall(pattern, text)
        if matches:
            warnings.append(f"  ⚠️ 命中「{matches[0]}」— {note}")
    return warnings

def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    if args:
        with open(args[0], 'r', encoding='utf-8') as f:
            text = f.read()
    else:
        text = sys.stdin.read()
    
    if not text.strip():
        print("用法：python3 accuracy-check.py 文章.md")
        sys.exit(1)
    
    warnings = check_text(text)
    
    if not warnings:
        print("[OK] 没有发现明显的准确性问题。仍建议人工通读。")
        return
    
    print(f"发现 {len(warnings)} 处需要检查：\n")
    for w in warnings:
        print(w)
    
    print("\n注意：")
    print("1. 这些只是提醒，不一定是错的")
    print("2. 涉及具体数据和文献的，自己核实一下")
    print("3. 不要为了吸引人而夸大效果")

if __name__ == '__main__':
    main()
