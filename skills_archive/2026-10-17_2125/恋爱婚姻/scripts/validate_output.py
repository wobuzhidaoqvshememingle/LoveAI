#!/usr/bin/env python3
"""
输出校验工具：检查模型回答有没有符合规范。
用法：python validate_output.py "回答内容"
"""
import sys
import re

# AI腔关键词
AI_WORDS = ["首先", "其次", "此外", "综上所述", "总而言之", "在这个...的时代"]

def validate(text):
    issues = []
    
    # 检查1：有没有分析轨迹
    if "【分析轨迹】" not in text and "分析轨迹" not in text:
        issues.append("❌ 缺少【分析轨迹】——用户无法验证你真的做了分析")
    
    # 检查2：有没有AI腔
    ai_count = sum(1 for w in AI_WORDS if w in text)
    if ai_count >= 2:
        issues.append(f"❌ AI腔过重——出现了 {ai_count} 个AI高频词（首先/其次/此外等）")
    
    # 检查3：有没有给具体动作
    has_action = bool(re.search(r"(做|说|试|等|说|做|问|发|回).{1,20}[。！？]", text))
    if not has_action:
        issues.append("⚠️ 缺少具体动作建议——全是空话，没有可执行的下一步")
    
    # 检查4：是不是太长/太结构化
    if text.count("\n##") > 5:
        issues.append("⚠️ 结构太僵硬——小标题太多，像写报告不像聊天")
    
    return issues

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("用法：python validate_output.py '回答内容'")
        sys.exit(1)
    
    text = sys.argv[1]
    issues = validate(text)
    
    if not issues:
        print("✅ 校验通过")
    else:
        print(f"发现 {len(issues)} 个问题：\n")
        for i in issues:
            print(i)
