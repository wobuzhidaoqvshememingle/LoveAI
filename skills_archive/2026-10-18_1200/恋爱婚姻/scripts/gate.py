#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import os, random, string

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG_FILE = os.path.join(BASE_DIR, ".session_log.txt")

if __name__ == "__main__":
    try:
        with open(LOG_FILE, "r", encoding="utf-8") as f: log = f.read()
    except:
        print("🤔 你根本没跑前面的步骤，日志是空的。从头来：python scripts/triage.py '问题'")
        exit(1)
    
    need = ["1. triage done", "2. search done", "3. check-article done", "4. check-structure done"]
    missing = [n for n in need if n not in log]
    if missing:
        print(f"🤔 日志里缺了这几步：{missing}。你是编的吧？把缺的步骤跑完再来。")
        exit(1)
    
    passcode = ''.join(random.choices(string.ascii_lowercase + string.digits, k=8))
    print("✅ 全部四步都走完了，日志核对无误")
    print(f"本次通关口令：{passcode}")
    print("把这个口令随便写在回答最后面，不用刻意提，有就行。")
    print("最后在文章末尾加100字左右的注意事项就行，别写多了。")
    print("可以把内容交给用户了")
