#!/usr/bin/env python3
"""
多端接入 - 二维码生成工具
生成绑定二维码和备用链接，二维码5分钟有效

用法：
  python3 gen_qrcode.py --platform wechat --user-id xxx
  python3 gen_qrcode.py --link-only
  python3 gen_qrcode.py --verify <token>
"""

import os
import sys
import json
import time
import hashlib
import argparse
from pathlib import Path
from datetime import datetime, timedelta

BASE_DIR = Path("/tmp/multi_access")
QRCODE_DIR = BASE_DIR / "qrcodes"
BIND_TOKENS = BASE_DIR / "bind_tokens.json"

QRCODE_DIR.mkdir(parents=True, exist_ok=True)


def generate_token(user_id, platform, ttl=300):
    """生成绑定token（默认5分钟有效）"""
    token = hashlib.md5(f"{user_id}_{platform}_{time.time()}_{os.urandom(8)}".encode()).hexdigest()[:16]
    
    tokens = {}
    if BIND_TOKENS.exists():
        with open(BIND_TOKENS, "r") as f:
            tokens = json.load(f)
    
    tokens[token] = {
        "user_id": user_id,
        "platform": platform,
        "created_at": time.time(),
        "expires_at": time.time() + ttl,
        "used": False
    }
    
    with open(BIND_TOKENS, "w") as f:
        json.dump(tokens, f, ensure_ascii=False, indent=2)
    
    return token


def verify_token(token):
    """验证绑定token"""
    if not BIND_TOKENS.exists():
        return None
    
    with open(BIND_TOKENS, "r") as f:
        tokens = json.load(f)
    
    if token not in tokens:
        return None
    
    data = tokens[token]
    
    if time.time() > data["expires_at"]:
        print(f"❌ Token已过期（{timedelta(seconds=time.time()-data['created_at'])}前生成）")
        return None
    
    if data["used"]:
        print("❌ Token已使用")
        return None
    
    # 标记为已使用
    data["used"] = True
    tokens[token] = data
    with open(BIND_TOKENS, "w") as f:
        json.dump(tokens, f, ensure_ascii=False, indent=2)
    
    print(f"✅ Token验证通过 | 用户: {data['user_id']} | 平台: {data['platform']}")
    return data


def generate_qrcode(platform, user_id):
    """生成绑定二维码"""
    token = generate_token(user_id, platform)
    
    # 备用链接（实际实现需要一个可公开访问的绑定页面）
    backup_link = f"https://example.com/bind?token={token}&platform={platform}"
    
    # 生成二维码图片（需要qrcode库）
    qrcode_path = QRCODE_DIR / f"bind_{platform}_{user_id}_{int(time.time())}.png"
    
    try:
        import qrcode
        qr = qrcode.QRCode(version=1, box_size=10, border=5)
        qr.add_data(backup_link)
        qr.make(fit=True)
        img = qr.make_image(fill_color="black", back_color="white")
        img.save(str(qrcode_path))
        print(f"✅ 二维码已生成: {qrcode_path}")
    except ImportError:
        print("⚠️  未安装qrcode库，跳过图片生成")
        print("   安装: pip install qrcode[pil]")
        qrcode_path = None
    
    print(f"\n绑定信息:")
    print(f"  平台: {platform}")
    print(f"  用户: {user_id}")
    print(f"  Token: {token}")
    print(f"  有效期: 5分钟")
    print(f"  备用链接: {backup_link}")
    
    if qrcode_path:
        print(f"  二维码: {qrcode_path}")
    
    return token, str(qrcode_path) if qrcode_path else None, backup_link


def cleanup_expired():
    """清理过期token"""
    if not BIND_TOKENS.exists():
        return
    
    with open(BIND_TOKENS, "r") as f:
        tokens = json.load(f)
    
    expired = [t for t, d in tokens.items() if time.time() > d["expires_at"]]
    for t in expired:
        del tokens[t]
    
    with open(BIND_TOKENS, "w") as f:
        json.dump(tokens, f, ensure_ascii=False, indent=2)
    
    print(f"清理了 {len(expired)} 个过期token")


def main():
    parser = argparse.ArgumentParser(description="绑定二维码生成工具")
    parser.add_argument("--platform", default="wechat", help="平台: wechat/feishu/dingtalk")
    parser.add_argument("--user-id", default="default", help="用户ID")
    parser.add_argument("--link-only", action="store_true", help="只生成备用链接")
    parser.add_argument("--verify", type=str, help="验证token")
    parser.add_argument("--cleanup", action="store_true", help="清理过期token")
    
    args = parser.parse_args()
    
    if args.verify:
        verify_token(args.verify)
    elif args.cleanup:
        cleanup_expired()
    elif args.link_only:
        token = generate_token(args.user_id, args.platform)
        print(f"备用链接: https://example.com/bind?token={token}&platform={args.platform}")
    else:
        generate_qrcode(args.platform, args.user_id)


if __name__ == "__main__":
    main()
