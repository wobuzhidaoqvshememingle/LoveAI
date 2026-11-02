#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import sys, os, re, json, random, string

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOKEN_FILE = os.path.join(BASE_DIR, ".session_token.txt")
LOG_FILE = os.path.join(BASE_DIR, ".session_log.txt")
HISTORY_FILE = os.path.join(BASE_DIR, ".article_history.json")

def load_history():
    if os.path.exists(HISTORY_FILE):
        try:
            with open(HISTORY_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except:
            return []
    return []

def save_history(article_data):
    history = load_history()
    history.append(article_data)
    # 只保留最近10篇
    history = history[-10:]
    with open(HISTORY_FILE, "w", encoding="utf-8") as f:
        json.dump(history, f, ensure_ascii=False, indent=2)

def extract_features(text):
    # 提取文章结构特征
    steps = len(re.findall(r"第[一二三四五六七八九十\d]+步", text))
    quotes = re.findall(r'["「『][^"」』]+["」』]', text)
    quotes = [q.strip("「」『』") for q in quotes if 5 < len(q) < 100]
    paragraphs = len([p for p in text.split("\n") if p.strip()])
    return {
        "steps": steps,
        "quotes": quotes,
        "paragraphs": paragraphs,
        "length": len(text)
    }

def main():
    if len(sys.argv) < 4 or sys.argv[1] != "--token":
        print("用法：python check-structure.py --token <上一关token> '文章内容或路径'")
        sys.exit(1)
    
    token = sys.argv[2]
    try:
        with open(TOKEN_FILE, "r") as f: saved_token = f.read().strip()
    except:
        print("❌ 没跑前面的关，从头来")
        sys.exit(1)
    
    if token != saved_token:
        print("❌ token不对，跳关了吧？回去重跑")
        sys.exit(1)
    
    article_input = sys.argv[3]
    if os.path.exists(article_input):
        with open(article_input, "r", encoding="utf-8") as f:
            text = f.read()
    else:
        text = article_input
    
    fp = extract_features(text)
    history = load_history()
    
    # 跟历史文章对比结构和话术
    similar_count = 0
    quote_overlap = 0
    total_old_quotes = 0
    
    for old in history[-5:]:
        # 结构相似度：步骤数和段落数接近
        if abs(old["steps"] - fp["steps"]) <= 1 and abs(old["paragraphs"] - fp["paragraphs"]) <= 3:
            similar_count += 1
        # 话术重复度
        old_quotes = old.get("quotes", [])
        total_old_quotes += len(old_quotes)
        for q in fp["quotes"]:
            for oq in old_quotes:
                if q in oq or oq in q:
                    quote_overlap += 1
    
    problems = []
    if similar_count >= 2:
        problems.append(f"结构跟最近{similar_count}篇太像（段落数、步骤数都差不多）")
    
    if total_old_quotes > 0 and quote_overlap >= max(2, len(fp["quotes"]) * 0.3):
        problems.append(f"话术重复率太高：跟之前的文章有{quote_overlap}句话术几乎一模一样，别直接抄上次的句子")
    
    next_token = ''.join(random.choices(string.ascii_lowercase + string.digits, k=6))
    
    if problems:
        print("❌ 换汤不换药：")
        for p in problems:
            print(f"  - {p}")
        print("回去重写——结构、话术、展开方式跟之前不一样，不能换个昵称就交差")
        sys.exit(1)
    else:
        with open(TOKEN_FILE, "w") as f: f.write(next_token)
        with open(LOG_FILE, "a", encoding="utf-8") as f: f.write("4. check-structure done\n")
        print("✅ 结构和话术都跟之前的文章不一样，全部检查通过")
        save_history(fp)
        print("\n=== 全部关卡通关，可以把内容交付给用户了 ===")
        print(f"\n最后跑：python scripts/gate.py --token {next_token}")
        sys.exit(0)

if __name__ == "__main__":
    main()
