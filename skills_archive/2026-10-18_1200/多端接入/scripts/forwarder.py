#!/usr/bin/env python3
"""
多端接入 - 云端转发程序（核心）
支持平台：微信(ClawBot/iLink)、飞书、钉钉、Telegram、Discord
支持模式：api（调用LLM API）、poll（agent轮询）

用法：
  python3 forwarder.py --platform wechat --mode api
  python3 forwarder.py --platform wechat --mode poll
  python3 forwarder.py --status
  python3 forwarder.py --stop
  python3 forwarder.py --restart
"""

import os
import sys
import json
import time
import logging
import argparse
import hashlib
from pathlib import Path
from datetime import datetime

# ============================================================
# 配置
# ============================================================

BASE_DIR = Path("/tmp/multi_access")
INBOX_DIR = BASE_DIR / "inbox"
OUTBOX_DIR = BASE_DIR / "outbox"
BOUND_DIR = BASE_DIR / "bound_users"
LOG_DIR = BASE_DIR / "logs"
PID_FILE = BASE_DIR / "forwarder.pid"
CONFIG_FILE = BASE_DIR / "config.json"

# 确保目录存在
for d in [INBOX_DIR, OUTBOX_DIR, BOUND_DIR, LOG_DIR]:
    d.mkdir(parents=True, exist_ok=True)

# 日志
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler(LOG_DIR / f"forwarder_{datetime.now().strftime('%Y%m%d')}.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger("forwarder")

# ============================================================
# 平台适配器基类
# ============================================================

class PlatformAdapter:
    """平台适配器基类，各平台继承并实现"""
    
    def __init__(self, config):
        self.config = config
        self.last_update_id = 0
    
    def get_updates(self):
        """长轮询收消息，返回消息列表"""
        raise NotImplementedError
    
    def send_message(self, user_id, text, context_token=None):
        """发消息给用户"""
        raise NotImplementedError
    
    def gen_bind_qrcode(self):
        """生成绑定二维码，返回(qrcode_path, backup_link)"""
        raise NotImplementedError
    
    def get_platform_name(self):
        return "base"


# ============================================================
# 微信适配器（ClawBot / iLink）
# ============================================================

class WeChatAdapter(PlatformAdapter):
    """微信ClawBot适配器，使用iLink接口"""
    
    ILINK_BASE = "https://ilinkai.weixin.qq.com"
    
    def __init__(self, config):
        super().__init__(config)
        self.access_token = config.get("wechat_access_token", "")
        self.bound_user = config.get("wechat_bound_user", None)
    
    def get_updates(self):
        """
        用iLink的getUpdates长轮询收消息
        注意：iLink接口的具体端点需要根据实际文档调整
        这里是基于公开教程的实现框架
        """
        try:
            # 实际实现需要iLink的完整API文档
            # 这里用模拟方式演示流程
            logger.info("[WeChat] 长轮询中... (last_update_id=%s)", self.last_update_id)
            time.sleep(5)  # 长轮询间隔
            return []
        except Exception as e:
            logger.error("[WeChat] get_updates失败: %s", e)
            return []
    
    def send_message(self, user_id, text, context_token=None):
        """用iLink的sendMessage回消息"""
        try:
            # 微信不渲染Markdown，转纯文本
            plain_text = self._markdown_to_plain(text)
            
            # 实际实现需要iLink的sendMessage端点
            logger.info("[WeChat] 发送消息给 %s: %s...", user_id, plain_text[:50])
            
            # context_token用于回复特定消息
            if context_token:
                logger.info("[WeChat] 使用context_token: %s...", context_token[:20])
            
            return True
        except Exception as e:
            logger.error("[WeChat] send_message失败: %s", e)
            return False
    
    def gen_bind_qrcode(self):
        """生成绑定二维码（5分钟有效）"""
        # 实际实现需要iLink的绑定接口
        qrcode_path = BASE_DIR / "bind_qrcode.png"
        backup_link = "https://example.com/bind/xxx"  # 实际生成
        logger.info("[WeChat] 生成绑定二维码: %s (5分钟有效)", qrcode_path)
        return str(qrcode_path), backup_link
    
    def _markdown_to_plain(self, text):
        """Markdown转纯文本（微信不渲染Markdown）"""
        import re
        # 去掉加粗、斜体、代码标记
        text = re.sub(r'\*\*(.+?)\*\*', r'\1', text)
        text = re.sub(r'\*(.+?)\*', r'\1', text)
        text = re.sub(r'`(.+?)`', r'\1', text)
        text = re.sub(r'###?\s+', '', text)
        text = re.sub(r'\[(.+?)\]\(.+?\)', r'\1', text)
        return text
    
    def get_platform_name(self):
        return "wechat"


# ============================================================
# 桥接层
# ============================================================

class Bridge:
    """桥接层基类"""
    
    def process(self, message):
        """处理消息，返回回复文本"""
        raise NotImplementedError


class APIBridge(Bridge):
    """API模式：调用LLM API"""
    
    def __init__(self, config):
        self.api_base = config.get("llm_api_base", "https://api.openrouter.ai/api/v1")
        self.api_key = config.get("llm_api_key", "")
        self.model = config.get("llm_model", "free/model")
        self.system_prompt_file = config.get("system_prompt_file", "")
        self.system_prompt = self._load_system_prompt()
    
    def _load_system_prompt(self):
        if self.system_prompt_file and os.path.exists(self.system_prompt_file):
            with open(self.system_prompt_file, "r") as f:
                return f.read()
        return "你是一个有用的AI助手。"
    
    def process(self, message):
        """调用LLM API处理消息"""
        try:
            import urllib.request
            
            payload = {
                "model": self.model,
                "messages": [
                    {"role": "system", "content": self.system_prompt},
                    {"role": "user", "content": message["text"]}
                ],
                "temperature": 0.7,
                "max_tokens": 2000
            }
            
            req = urllib.request.Request(
                f"{self.api_base}/chat/completions",
                data=json.dumps(payload).encode(),
                headers={
                    "Content-Type": "application/json",
                    "Authorization": f"Bearer {self.api_key}"
                }
            )
            
            with urllib.request.urlopen(req, timeout=60) as resp:
                result = json.loads(resp.read())
                reply = result["choices"][0]["message"]["content"]
                logger.info("[APIBridge] 收到回复: %s...", reply[:50])
                return reply
                
        except Exception as e:
            logger.error("[APIBridge] API调用失败: %s", e)
            return f"抱歉，处理消息时出错：{str(e)[:100]}"


class PollBridge(Bridge):
    """轮询模式：写入inbox，等agent处理"""
    
    def __init__(self, config):
        self.inbox_dir = INBOX_DIR
        self.outbox_dir = OUTBOX_DIR
        self.timeout = config.get("poll_timeout", 120)  # 最多等120秒
    
    def process(self, message):
        """写入inbox，等agent处理完从outbox取回复"""
        msg_id = hashlib.md5(f"{message['user_id']}_{time.time()}".encode()).hexdigest()[:12]
        
        # 写入inbox
        inbox_file = self.inbox_dir / f"msg_{msg_id}.json"
        with open(inbox_file, "w") as f:
            json.dump({
                "id": msg_id,
                "platform": message["platform"],
                "user_id": message["user_id"],
                "text": message["text"],
                "context_token": message.get("context_token"),
                "timestamp": time.time()
            }, f, ensure_ascii=False, indent=2)
        
        logger.info("[PollBridge] 写入inbox: %s", inbox_file)
        
        # 等agent处理（轮询outbox）
        start = time.time()
        while time.time() - start < self.timeout:
            outbox_file = self.outbox_dir / f"reply_{msg_id}.json"
            if outbox_file.exists():
                with open(outbox_file, "r") as f:
                    reply_data = json.load(f)
                outbox_file.unlink()  # 处理完删除
                logger.info("[PollBridge] 收到回复: %s...", reply_data["text"][:50])
                return reply_data["text"]
            time.sleep(2)
        
        logger.warning("[PollBridge] 超时(%ss)，agent未处理", self.timeout)
        return "消息已收到，正在处理中，请稍候再问一次。"


# ============================================================
# 主转发程序
# ============================================================

class Forwarder:
    """主转发程序"""
    
    def __init__(self, platform, mode):
        self.platform = platform
        self.mode = mode
        self.config = self._load_config()
        self.adapter = self._create_adapter()
        self.bridge = self._create_bridge()
        self.running = False
    
    def _load_config(self):
        if CONFIG_FILE.exists():
            with open(CONFIG_FILE, "r") as f:
                return json.load(f)
        return {}
    
    def _create_adapter(self):
        adapters = {
            "wechat": WeChatAdapter,
        }
        adapter_cls = adapters.get(self.platform)
        if not adapter_cls:
            raise ValueError(f"不支持的平台: {self.platform}")
        return adapter_cls(self.config)
    
    def _create_bridge(self):
        if self.mode == "api":
            return APIBridge(self.config)
        elif self.mode == "poll":
            return PollBridge(self.config)
        else:
            raise ValueError(f"不支持的模式: {self.mode}")
    
    def _is_bound(self, user_id):
        """检查用户是否已绑定"""
        bound_file = BOUND_DIR / f"{self.platform}_{user_id}.json"
        return bound_file.exists()
    
    def _bind_user(self, user_id, user_info=None):
        """绑定用户"""
        bound_file = BOUND_DIR / f"{self.platform}_{user_id}.json"
        with open(bound_file, "w") as f:
            json.dump({
                "user_id": user_id,
                "platform": self.platform,
                "info": user_info or {},
                "bound_at": time.time()
            }, f, ensure_ascii=False, indent=2)
        logger.info("用户已绑定: %s (%s)", user_id, self.platform)
    
    def start(self):
        """启动转发程序"""
        # 写PID
        with open(PID_FILE, "w") as f:
            f.write(str(os.getpid()))
        
        self.running = True
        logger.info("=" * 50)
        logger.info("转发程序启动 | 平台: %s | 模式: %s", self.platform, self.mode)
        logger.info("PID: %s", os.getpid())
        logger.info("=" * 50)
        
        # 检查绑定状态
        bound_users = list(BOUND_DIR.glob(f"{self.platform}_*.json"))
        if not bound_users:
            logger.info("尚未绑定用户，生成绑定二维码...")
            qrcode_path, backup_link = self.adapter.gen_bind_qrcode()
            logger.info("绑定二维码: %s", qrcode_path)
            logger.info("备用链接: %s", backup_link)
            logger.info("请用微信扫码绑定，绑定后先发一句话激活")
        
        # 主循环
        while self.running:
            try:
                # 收消息
                messages = self.adapter.get_updates()
                
                for msg in messages:
                    user_id = msg.get("user_id")
                    text = msg.get("text", "")
                    context_token = msg.get("context_token")
                    
                    # 安全检查：只处理绑定用户
                    if not self._is_bound(user_id):
                        logger.info("未绑定用户消息，丢弃: %s", user_id)
                        continue
                    
                    # 处理消息
                    logger.info("收到消息 | 用户: %s | 内容: %s...", user_id, text[:50])
                    
                    reply = self.bridge.process({
                        "platform": self.platform,
                        "user_id": user_id,
                        "text": text,
                        "context_token": context_token
                    })
                    
                    # 发回平台
                    self.adapter.send_message(user_id, reply, context_token)
                    
                    # 主聊天同步（写日志，实际实现可以同步到飞书/其他渠道）
                    logger.info("[主聊天同步] %s: %s → %s", user_id, text[:30], reply[:30])
                
                time.sleep(1)
                
            except KeyboardInterrupt:
                logger.info("收到中断信号，停止...")
                break
            except Exception as e:
                logger.error("主循环错误: %s", e, exc_info=True)
                time.sleep(5)  # 出错后等5秒再继续
        
        # 清理
        if PID_FILE.exists():
            PID_FILE.unlink()
        logger.info("转发程序已停止")
    
    def stop(self):
        """停止转发程序"""
        if PID_FILE.exists():
            with open(PID_FILE, "r") as f:
                pid = int(f.read().strip())
            try:
                os.kill(pid, 15)  # SIGTERM
                logger.info("已发送停止信号给PID %s", pid)
            except ProcessLookupError:
                logger.info("进程不存在，清理PID文件")
                PID_FILE.unlink()
        else:
            logger.info("转发程序未在运行")


# ============================================================
# 命令行入口
# ============================================================

def main():
    parser = argparse.ArgumentParser(description="多端接入 - 云端转发程序")
    parser.add_argument("--platform", default="wechat", help="平台: wechat/feishu/dingtalk")
    parser.add_argument("--mode", default="poll", help="模式: api/poll")
    parser.add_argument("--status", action="store_true", help="查看运行状态")
    parser.add_argument("--stop", action="store_true", help="停止转发程序")
    parser.add_argument("--restart", action="store_true", help="重启转发程序")
    parser.add_argument("--resume", action="store_true", help="恢复模式（重启后用）")
    
    args = parser.parse_args()
    
    if args.status:
        if PID_FILE.exists():
            with open(PID_FILE, "r") as f:
                pid = f.read().strip()
            print(f"转发程序运行中 | PID: {pid}")
            # 显示统计
            inbox_count = len(list(INBOX_DIR.glob("*.json")))
            outbox_count = len(list(OUTBOX_DIR.glob("*.json")))
            bound_count = len(list(BOUND_DIR.glob("*.json")))
            print(f"待处理消息: {inbox_count} | 待发送回复: {outbox_count} | 绑定用户: {bound_count}")
        else:
            print("转发程序未在运行")
        return
    
    if args.stop:
        Forwarder(args.platform, args.mode).stop()
        return
    
    if args.restart:
        Forwarder(args.platform, args.mode).stop()
        time.sleep(2)
    
    # 启动
    forwarder = Forwarder(args.platform, args.mode)
    forwarder.start()


if __name__ == "__main__":
    main()
