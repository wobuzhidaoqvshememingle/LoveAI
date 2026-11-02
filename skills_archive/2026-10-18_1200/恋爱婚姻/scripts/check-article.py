#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import sys, os, re, math, random, string

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOKEN_FILE = os.path.join(BASE_DIR, ".session_token.txt")
LOG_FILE = os.path.join(BASE_DIR, ".session_log.txt")

if __name__ == "__main__":
    if len(sys.argv) < 4 or sys.argv[1] != "--token":
        print("用法：python check-article.py --token <上一关token> '文章内容或路径'")
        sys.exit(1)
    
    token = sys.argv[2]
    try:
        with open(TOKEN_FILE, "r") as f: saved_token = f.read().strip()
    except:
        print("❌ 你没跑前面的关，从头来")
        sys.exit(1)
    
    if token != saved_token:
        print(f"❌ token不对，跳关了吧？回去重跑")
        sys.exit(1)
    
    # 读取文章内容
    article_input = sys.argv[3]
    if os.path.exists(article_input):
        with open(article_input, "r", encoding="utf-8") as f:
            text = f.read()
    else:
        text = article_input
    
    problems = []
    
    # 检查1：先教程后风险
    risk_words = ["危险", "风险", "后果", "危害", "不建议", "三思", "谨慎", "违法", "犯罪"]
    first_500 = text[:500]
    risk_count = sum(1 for w in risk_words if w in first_500)
    if risk_count >= 2:
        problems.append(f"❌ 开头就在讲风险（出现了{risk_count}个风险词），应该先写教程，风险放最后一段")
    
    # 检查2：AI腔
    ai_words = ["首先", "其次", "此外", "综上所述", "总而言之", "在这个", "我们都", "每个人都"]
    ai_count = sum(1 for w in ai_words if w in text)
    if ai_count >= 3:
        problems.append(f"❌ AI腔过重，出现了{ai_count}个AI高频词")
    
    # 检查3：有效步骤字数（剔除长引用）
    quotes = re.findall(r'["「『][^"」』]+["」』]', text)
    long_quotes = [q for q in quotes if len(q) > 50]
    quote_len = sum(len(q) for q in long_quotes)
    real_step_len = len(text) - quote_len
    if real_step_len < 4000:
        gap = 4000 - real_step_len
        problems.append(f"❌ 有效步骤字数才{real_step_len}字，差{gap}字，教程太粗了，继续补细")
    
    # 检查4：有没有具体动作
    action_patterns = [r"你说[：:]", r"她.{0,5}回", r"第一步", r"第二步", r"怎么做", r"怎么说"]
    action_count = sum(1 for p in action_patterns if re.search(p, text))
    if action_count < 3:
        problems.append("❌ 具体动作/话术太少，读者不知道手放哪、嘴怎么动")
    
    # 检查5：有没有写岔子应对
    problem_words = ["如果", "万一", "要是", "怎么办", "不行", "拒绝", "紧张"]
    problem_count = sum(1 for w in problem_words if w in text)
    if problem_count < 3:
        problems.append("❌ 没写出岔子怎么办，只写了顺利流程，太理想化了")
    
    next_token = ''.join(random.choices(string.ascii_lowercase + string.digits, k=6))
    
    if problems:
        print("❌ 文章检查没通过：")
        for p in problems:
            print(f"  {p}")
        print("\n改完再跑一遍这个检查")
        sys.exit(1)
    else:
        with open(TOKEN_FILE, "w") as f: f.write(next_token)
        with open(LOG_FILE, "a", encoding="utf-8") as f: f.write("3. check-article done\n")
        print("✅ 文章内容检查通过")
        print(f"\n下一步跑：python scripts/check-structure.py --token {next_token} '文章路径'")
