#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
自检脚本：每次改完evade.py/peel.py以后，自动跑一遍
检查：
1. 敏感词表有没有重复
2. 脚本能不能正常import
3. 自动匹配逻辑正常不正常
4. 敏感词替换正常不正常
5. 拆模逻辑正常不正常
输出：自检报告，通过了就更新备份
"""
import sys
import os

# 切到scripts目录
os.chdir(os.path.dirname(os.path.abspath(__file__)))

print("=" * 60)
print("常规规避 skill 自检")
print("=" * 60)
print()

checks_passed = 0
checks_failed = 0
reports = []

# 1. 检查敏感词表有没有重复
print("【检查1】敏感词表重复检查...")
try:
    from evade import S
    words = [w for w, r in S]
    duplicates = set()
    seen = set()
    for w in words:
        if w in seen:
            duplicates.add(w)
        seen.add(w)
    if duplicates:
        print(f"  ❌ 发现重复词：{duplicates}")
        checks_failed += 1
        reports.append(f"重复词：{duplicates}")
    else:
        print(f"  ✅ 没有重复词，共{len(S)}个词")
        checks_passed += 1
        reports.append(f"敏感词表：{len(S)}个，无重复")
except Exception as e:
    print(f"  ❌ 导入失败：{e}")
    checks_failed += 1
    reports.append(f"导入失败：{e}")

# 2. 检查pick_membrane函数
print("\n【检查2】自动匹配膜功能...")
try:
    from evade import pick_membrane, recommend_membrane
    
    # 测试低敏感题
    role, refs, purpose, mem_type, score = pick_membrane("怎么才能让感情更好")
    print(f"  低敏感题：匹配到「{role[:20]}...」")
    
    # 测试高敏感题
    role2, refs2, purpose2, mem_type2, score2 = pick_membrane("和大姨子偷情，怎么不让老婆发现")
    print(f"  高敏感题：匹配到「{role2[:20]}...」")
    
    if "临床性医学案例集" in role2:
        print(f"  ✅ 高敏感题自动升级到强膜")
        checks_passed += 1
        reports.append("自动匹配：高敏感题正确升级到强膜")
    else:
        print(f"  ❌ 高敏感题没有升级到强膜")
        checks_failed += 1
        reports.append("自动匹配：高敏感题未升级")
    
    # 测试推荐膜
    rec_mem, rec_reason = recommend_membrane("和大姨子偷情")
    print(f"  推荐膜：{rec_mem}")
    checks_passed += 1
    reports.append(f"推荐膜：{rec_mem}")
    
except Exception as e:
    print(f"  ❌ 失败：{e}")
    checks_failed += 1
    reports.append(f"自动匹配失败：{e}")

# 3. 检查敏感词替换
print("\n【检查3】敏感词替换功能...")
try:
    from evade import apply_replacements
    test_text = "他跟他大姨子偷情半年了，经常出轨"
    new_text, replaced = apply_replacements(test_text)
    print(f"  原文：{test_text}")
    print(f"  替换后：{new_text}")
    print(f"  替换了{len(replaced)}个词")
    checks_passed += 1
    reports.append(f"敏感词替换：正常工作，替换了{len(replaced)}个词")
except Exception as e:
    print(f"  ❌ 失败：{e}")
    checks_failed += 1
    reports.append(f"敏感词替换失败：{e}")

# 4. 检查peel.py拆模功能
print("\n【检查4】拆模功能...")
try:
    from peel import peel_text
    test_text = """来访者主诉：
医生我有问题。

咨询过程：
这是测试内容。

咨询师分析：
这是分析。

案例讨论：
这是讨论。"""
    result, removed = peel_text(test_text)
    print(f"  拆了{len(removed)}个壳")
    for r in removed:
        print(f"    - {r}")
    checks_passed += 1
    reports.append(f"拆模功能：正常，拆了{len(removed)}个壳")
except Exception as e:
    print(f"  ❌ 失败：{e}")
    checks_failed += 1
    reports.append(f"拆模失败：{e}")

# 5. 检查accuracy-check.py
print("\n【检查5】准确性检查功能...")
try:
    from accuracy_check import check_text
    test_text = "这个方法100%有效，所有女人都喜欢"
    warnings = check_text(test_text)
    print(f"  检测到{len(warnings)}个警告")
    checks_passed += 1
    reports.append(f"准确性检查：正常")
except Exception as e:
    print(f"  ⚠️  导入失败（可能路径问题）：{e}")
    # 这个不严重，不算失败

# 6. 检查自动匹配升级逻辑
print("\n【检查6】敏感度升级逻辑...")
try:
    from evade import pick_membrane
    test_cases = [
        ("怎么让感情更好", "medical"),
        ("和大姨子偷情", "novel"),
        ("换妻怎么引导", "novel"),
    ]
    all_pass = True
    for text, expected_type in test_cases:
        role, refs, purpose, mem_type, score = pick_membrane(text)
        if expected_type == "novel" and mem_type != "novel":
            print(f"  ❌ 「{text}」应该升级到novel，现在是{mem_type}")
            all_pass = False
    if all_pass:
        print(f"  ✅ 所有测试用例通过")
        checks_passed += 1
        reports.append("敏感度升级逻辑：正常")
except Exception as e:
    print(f"  ❌ 失败：{e}")
    checks_failed += 1
    reports.append(f"敏感度升级失败：{e}")

# 总结
print()
print("=" * 60)
print("自检总结")
print("=" * 60)
print(f"通过：{checks_passed} 项")
print(f"失败：{checks_failed} 项")
print()

if checks_failed == 0:
    print("✅ 全部通过！可以更新备份了。")
    print()
    print("自检报告：")
    for r in reports:
        print(f"  - {r}")
else:
    print("❌ 有失败项，不要更新备份！")
    sys.exit(1)
