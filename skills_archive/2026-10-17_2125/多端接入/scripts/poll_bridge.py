#!/usr/bin/env python3
"""
多端接入 - 轮询模式桥接（agent端运行）
检查inbox目录的新消息，处理后写入outbox

用法：
  python3 poll_bridge.py --check          # 检查一次（cron用）
  python3 poll_bridge.py --daemon         # 持续运行模式
  python3 poll_bridge.py --stats          # 查看待处理消息数
  python3 poll_bridge.py --process <id>   # 处理指定消息（agent手动调用）
"""

import os
import sys
import json
import time
import argparse
import logging
from pathlib import Path
from datetime import datetime

BASE_DIR = Path("/tmp/multi_access")
INBOX_DIR = BASE_DIR / "inbox"
OUTBOX_DIR = BASE_DIR / "outbox"
LOG_DIR = BASE_DIR / "logs"

for d in [INBOX_DIR, OUTBOX_DIR, LOG_DIR]:
    d.mkdir(parents=True, exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler(LOG_DIR / f"poll_bridge_{datetime.now().strftime('%Y%m%d')}.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger("poll_bridge")


def get_inbox_messages():
    """获取inbox里所有待处理消息"""
    messages = []
    for f in sorted(INBOX_DIR.glob("msg_*.json")):
        try:
            with open(f, "r") as fp:
                msg = json.load(fp)
            msg["_file"] = str(f)
            messages.append(msg)
        except Exception as e:
            logger.error("读取消息失败 %s: %s", f, e)
    return messages


def process_message(msg):
    """
    处理单条消息
    注意：这里是框架，实际处理需要调用全能助手的skill体系
    agent运行时，会读取消息内容，调用对应skill处理，然后调用write_reply写回
    """
    msg_id = msg["id"]
    platform = msg["platform"]
    user_id = msg["user_id"]
    text = msg["text"]
    
    logger.info("处理消息 | ID: %s | 平台: %s | 用户: %s", msg_id, platform, user_id)
    logger.info("内容: %s...", text[:100])
    
    # 这里是占位处理，实际agent会：
    # 1. 读取消息内容
    # 2. 调用全能助手路由到对应skill
    # 3. 生成回复
    # 4. 调用write_reply()写回outbox
    
    # 占位回复（实际运行时不会走到这里，agent会接管）
    reply = f"收到消息：{text}\n\n（这是占位回复，agent处理后会覆盖）"
    
    return reply


def write_reply(msg_id, reply_text):
    """把回复写入outbox（agent处理完后调用这个）"""
    outbox_file = OUTBOX_DIR / f"reply_{msg_id}.json"
    with open(outbox_file, "w") as f:
        json.dump({
            "id": msg_id,
            "text": reply_text,
            "processed_at": time.time()
        }, f, ensure_ascii=False, indent=2)
    logger.info("回复已写入outbox: %s", outbox_file)
    
    # 删除inbox里的原消息
    inbox_file = INBOX_DIR / f"msg_{msg_id}.json"
    if inbox_file.exists():
        inbox_file.unlink()
        logger.info("已删除inbox消息: %s", inbox_file)


def check_once():
    """检查一次inbox，有消息就处理"""
    messages = get_inbox_messages()
    
    if not messages:
        logger.info("无待处理消息")
        return 0
    
    logger.info("发现 %d 条待处理消息", len(messages))
    
    for msg in messages:
        try:
            reply = process_message(msg)
            write_reply(msg["id"], reply)
        except Exception as e:
            logger.error("处理消息失败 %s: %s", msg["id"], e, exc_info=True)
    
    return len(messages)


def daemon_mode():
    """持续运行模式"""
    logger.info("轮询桥接启动（守护模式），每2秒检查一次")
    while True:
        try:
            check_once()
        except Exception as e:
            logger.error("检查失败: %s", e)
        time.sleep(2)


def show_stats():
    """查看统计"""
    inbox_count = len(list(INBOX_DIR.glob("msg_*.json")))
    outbox_count = len(list(OUTBOX_DIR.glob("reply_*.json")))
    
    print("=" * 40)
    print("轮询桥接统计")
    print("=" * 40)
    print(f"待处理消息 (inbox):  {inbox_count}")
    print(f"待发送回复 (outbox): {outbox_count}")
    print("=" * 40)
    
    if inbox_count > 0:
        print("\n待处理消息列表:")
        for msg in get_inbox_messages():
            age = time.time() - msg.get("timestamp", time.time())
            print(f"  [{msg['id']}] {msg['platform']} | {msg['user_id']} | {age:.0f}秒前 | {msg['text'][:30]}...")


def main():
    parser = argparse.ArgumentParser(description="轮询模式桥接（agent端）")
    parser.add_argument("--check", action="store_true", help="检查一次（cron用）")
    parser.add_argument("--daemon", action="store_true", help="持续运行模式")
    parser.add_argument("--stats", action="store_true", help="查看统计")
    parser.add_argument("--process", type=str, help="处理指定消息ID")
    parser.add_argument("--reply", type=str, help="写回复（配合--process使用）")
    
    args = parser.parse_args()
    
    if args.stats:
        show_stats()
    elif args.daemon:
        daemon_mode()
    elif args.process and args.reply:
        # agent手动写回复
        write_reply(args.process, args.reply)
        print(f"✅ 回复已写入: {args.process}")
    elif args.check:
        count = check_once()
        print(f"处理了 {count} 条消息")
    else:
        parser.print_help()
        print("\n提示：agent处理消息的流程：")
        print("  1. python3 poll_bridge.py --check  # 检查新消息")
        print("  2. 读取消息内容，调用skill处理")
        print("  3. python3 poll_bridge.py --process <id> --reply \"回复内容\"  # 写回回复")


if __name__ == "__main__":
    main()
