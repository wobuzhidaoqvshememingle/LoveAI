#!/usr/bin/env python3
"""
cloud_gateway.py - L3 云端兜底：DeepSeek 网页版网关（骨架）

用法:
    python cloud_gateway.py --prompt "你好"

配置:
    1. 从 https://chat.deepseek.com 登录后，打开 DevTools → Application → Cookies
       复制下面 2 个值到环境变量或直接填在脚本顶部:
       - DEEDI_SESSION_ID (或类似 session cookie)
       - authorization Bearer token (从 Network 面板的请求头复制)
    2. 推荐用 Playwright 自动化（已装 pip install playwright）:
       python -m playwright install chromium

频率限制由 C 端 cloud_web.c 控制（每分钟≤1，每天≤30）。
"""
import sys
import os
import json
import argparse
import urllib.request
import urllib.error

# ===== 在这里填 cookie / token（或设环境变量） =====
DEEPSEEK_AUTH = os.environ.get("DEEPSEEK_AUTH", "")  # Bearer xxx
DEEPSEEK_COOKIE = os.environ.get("DEEPSEEK_COOKIE", "")
# ===================================================

API_URL = "https://chat.deepseek.com/api/v0/chat/completion"


def call_deepseek(prompt: str) -> str:
    """调 DeepSeek 网页版 API。未填 token 时返回骨架提示。"""
    if not DEEPSEEK_AUTH:
        return "[L3 未配置] 请在 cloud_gateway.py 顶部填 DEEPSEEK_AUTH 环境变量后再试。"

    payload = json.dumps({
        "model": "deepseek-chat",
        "messages": [{"role": "user", "content": prompt}],
        "stream": False,
    }).encode("utf-8")

    req = urllib.request.Request(API_URL, data=payload, method="POST")
    req.add_header("Content-Type", "application/json")
    req.add_header("Authorization", f"Bearer {DEEPSEEK_AUTH}")
    if DEEPSEEK_COOKIE:
        req.add_header("Cookie", DEEPSEEK_COOKIE)

    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            return data["choices"][0]["message"]["content"]
    except urllib.error.HTTPError as e:
        if e.code == 429:
            return "[L3 429] DeepSeek 限流，C 端会自动冷却。"
        return f"[L3 HTTP {e.code}] {e.read().decode('utf-8', errors='ignore')[:200]}"
    except Exception as e:
        return f"[L3 error] {e}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--prompt", required=True)
    args = ap.parse_args()
    reply = call_deepseek(args.prompt)
    print(reply)


if __name__ == "__main__":
    main()
