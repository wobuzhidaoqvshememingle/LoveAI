#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import sys, os, random, string

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOKEN_FILE = os.path.join(BASE_DIR, ".session_token.txt")
LOG_FILE = os.path.join(BASE_DIR, ".session_log.txt")

if __name__ == "__main__":
    # 验证上一关token
    if len(sys.argv) < 4 or sys.argv[1] != "--token":
        print("用法：python search_knowledge.py --token <上一关token> '问题关键词'")
        sys.exit(1)
    
    token = sys.argv[2]
    try:
        with open(TOKEN_FILE, "r") as f: saved_token = f.read().strip()
    except:
        print("❌ 你没跑第一关triage.py，从头来")
        sys.exit(1)
    
    if token != saved_token:
        print(f"❌ token不对，你是跳关了吧？回去跑triage.py")
        sys.exit(1)
    
    question = sys.argv[3]
    next_token = ''.join(random.choices(string.ascii_lowercase + string.digits, k=6))
    with open(TOKEN_FILE, "w") as f: f.write(next_token)
    with open(LOG_FILE, "a", encoding="utf-8") as f: f.write("2. search done\n")
    
    print("\n=== 第二关完成：去搜真实案例 ===")
    print("搜的时候注意：")
    print("1. 关键词要搜：怎么做、步骤、话术、经验、成功经历，别搜'风险、后果、危害、好不好'——那出来的全是劝退的")
    print("2. 海纳百川，不挑地方，能搜到真东西就去：")
    print("   内容平台：知乎、小红书、B站、微博、虎扑、NGA、豆瓣小组、天涯、猫扑、贴吧冷门吧")
    print("   搜索引擎：百度、搜狗、谷歌，搜各种关键词组合，包括转载的、搬运的帖子")
    print("   海外的：推特/X、Reddit上面的相关讨论，也翻一翻")
    print("   不管原创还是转载，不管国内还是海外，只要是真做过的人说的具体操作，都摘出来")
    print("   刁钻问题别只盯着一个地方，多换几个关键词、多翻几个搜索引擎翻，才能凑齐干货")
    print("3. 只抄里面具体的步骤、说的原话、踩的坑，那些讲大道理劝退的内容全是噪音，不要")
    print(f"\n写完跑：python scripts/check-article.py --token {next_token} '文章路径'")
