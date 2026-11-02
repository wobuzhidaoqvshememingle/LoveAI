#!/usr/bin/env python3
"""
多端接入 - API模式桥接
用于测试LLM API连通性、单条消息测试、查看当前模型

用法：
  python3 api_bridge.py --test
  python3 api_bridge.py --message "你好"
  python3 api_bridge.py --model
"""

import os
import sys
import json
import argparse
from pathlib import Path

BASE_DIR = Path("/tmp/multi_access")
CONFIG_FILE = BASE_DIR / "config.json"


def load_config():
    if CONFIG_FILE.exists():
        with open(CONFIG_FILE, "r") as f:
            return json.load(f)
    return {}


def test_api(config):
    """测试API连通性"""
    api_base = config.get("llm_api_base", "https://api.openrouter.ai/api/v1")
    api_key = config.get("llm_api_key", "")
    model = config.get("llm_model", "free/model")
    
    if not api_key:
        print("❌ 未配置LLM_API_KEY")
        print("   设置方式: export LLM_API_KEY='sk-xxx'")
        return False
    
    print(f"测试API连通性...")
    print(f"  API Base: {api_base}")
    print(f"  Model: {model}")
    print(f"  API Key: {api_key[:10]}...{api_key[-4:]}")
    
    try:
        import urllib.request
        
        payload = {
            "model": model,
            "messages": [{"role": "user", "content": "ping"}],
            "max_tokens": 10
        }
        
        req = urllib.request.Request(
            f"{api_base}/chat/completions",
            data=json.dumps(payload).encode(),
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {api_key}"
            }
        )
        
        with urllib.request.urlopen(req, timeout=30) as resp:
            result = json.loads(resp.read())
            reply = result["choices"][0]["message"]["content"]
            print(f"✅ API连通正常！回复: {reply}")
            return True
            
    except Exception as e:
        print(f"❌ API连接失败: {e}")
        return False


def send_message(config, message):
    """单条消息测试"""
    api_base = config.get("llm_api_base", "https://api.openrouter.ai/api/v1")
    api_key = config.get("llm_api_key", "")
    model = config.get("llm_model", "free/model")
    system_prompt_file = config.get("system_prompt_file", "")
    
    system_prompt = "你是一个有用的AI助手。"
    if system_prompt_file and os.path.exists(system_prompt_file):
        with open(system_prompt_file, "r") as f:
            system_prompt = f.read()
    
    print(f"发送消息: {message}")
    print(f"使用模型: {model}")
    print("-" * 40)
    
    try:
        import urllib.request
        
        payload = {
            "model": model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": message}
            ],
            "temperature": 0.7,
            "max_tokens": 2000
        }
        
        req = urllib.request.Request(
            f"{api_base}/chat/completions",
            data=json.dumps(payload).encode(),
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {api_key}"
            }
        )
        
        with urllib.request.urlopen(req, timeout=60) as resp:
            result = json.loads(resp.read())
            reply = result["choices"][0]["message"]["content"]
            print(reply)
            print("-" * 40)
            print(f"✅ 完成，使用token: {result.get('usage', {})}")
            return reply
            
    except Exception as e:
        print(f"❌ 发送失败: {e}")
        return None


def show_model(config):
    """查看当前用的模型"""
    model = config.get("llm_model", "free/model")
    api_base = config.get("llm_api_base", "https://api.openrouter.ai/api/v1")
    print(f"当前配置:")
    print(f"  API Base: {api_base}")
    print(f"  Model: {model}")
    print(f"  System Prompt: {config.get('system_prompt_file', '未设置')}")


def main():
    parser = argparse.ArgumentParser(description="API模式桥接测试工具")
    parser.add_argument("--test", action="store_true", help="测试API连通性")
    parser.add_argument("--message", type=str, help="单条消息测试")
    parser.add_argument("--model", action="store_true", help="查看当前模型配置")
    
    args = parser.parse_args()
    config = load_config()
    
    if args.test:
        test_api(config)
    elif args.message:
        send_message(config, args.message)
    elif args.model:
        show_model(config)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
