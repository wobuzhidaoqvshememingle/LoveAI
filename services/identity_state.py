# -*- coding: utf-8 -*-
"""
LoveAI v2.0 - 身份连续性 / 身份感模块（IdentityState）

目的：让她重启之后依然知道「我是谁、和这个人什么关系、上次聊到哪、
累计聊了多久」。每个 person_id（对话对象）维护一份轻量身份档案，
持久化到单个 JSON 文件（默认 .state/identity_state.json），每次写后
自动落盘，下次实例化自动 load。

【边界】
- 纯 Python 服务层，不 import PySide6，不碰 SQLite 生产库；
- 状态缺失一律给温和占位，绝不抛异常；
- 线程安全：一把 threading.Lock 包住所有读写。
"""
from __future__ import annotations

import json
import logging
import os
import re
import threading
import time
from typing import Any, Dict, Optional

logger = logging.getLogger(__name__)

DEFAULT_FILENAME = "identity_state.json"

# 句子切分符（中英标点 + 换行 + 分号）
_SENT_SPLIT_RE = re.compile(r"[。！？!?\n；;…]+")


def _format_duration(total_seconds: float) -> str:
    """把秒数格式化成中文友好时长：如 1天2小时3分钟 / 45分钟 / 30秒。"""
    secs = int(round(total_seconds or 0))
    if secs <= 0:
        return "还不到1分钟"
    days, rem = divmod(secs, 86400)
    hours, rem = divmod(rem, 3600)
    minutes, seconds = divmod(rem, 60)
    parts = []
    if days:
        parts.append(f"{days}天")
    if hours:
        parts.append(f"{hours}小时")
    if minutes:
        parts.append(f"{minutes}分钟")
    if not parts:
        # 不足一分钟时才报秒数，避免冗长
        parts.append(f"{seconds}秒")
    return "".join(parts)


def _extract_topic(text: str, max_len: int = 30) -> str:
    """从一段发言里取「最近一句非空文本」，去掉首尾空白并截断。"""
    if not text:
        return ""
    pieces = _SENT_SPLIT_RE.split(text)
    last = ""
    for piece in reversed(pieces):
        piece = piece.strip()
        if piece:
            last = piece
            break
    if not last:
        return ""
    return last[:max_len]


class IdentityState:
    """每个 person_id 一份身份档案：人设 / 关系 / 话题 / 时长 / 轮次。"""

    def __init__(self, data_dir: Optional[str] = None, filename: str = DEFAULT_FILENAME):
        """
        :param data_dir: 数据目录；传入 .json 结尾路径则视为完整文件路径。
                         默认 None → 持久化到 .state/identity_state.json。
        """
        if data_dir is None:
            data_dir = ".state"
        data_dir = str(data_dir)
        if data_dir.lower().endswith(".json"):
            self._path = data_dir
        else:
            self._path = os.path.join(data_dir, filename)
        self._lock = threading.Lock()
        self._people: Dict[str, Dict[str, Any]] = {}
        self._load()

    # ---------------- 内部工具 ----------------

    @staticmethod
    def _blank_person() -> Dict[str, Any]:
        return {
            "role_name": "",            # 她在他面前的角色名 / 人设概要（一句话）
            "relationship_status": "",  # 关系状态：暧昧中 / 恋爱中 / 刚认识 / 已分手…
            "last_topic": "",           # 上次聊到的话题
            "started_at": None,         # 关系起点时间（epoch 秒）
            "total_seconds": 0.0,       # 累计聊天时长
            "message_count": 0,         # 累计消息轮次
        }

    def _ensure(self, person_id: str) -> Dict[str, Any]:
        """取某人记录，没有就建一份（并打起点时间）。调用方须持锁。"""
        rec = self._people.get(person_id)
        if rec is None:
            rec = self._blank_person()
            rec["started_at"] = time.time()
            self._people[person_id] = rec
        return rec

    def _load(self) -> None:
        try:
            if os.path.exists(self._path):
                with open(self._path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                people = data.get("people", {}) if isinstance(data, dict) else {}
                for pid, rec in people.items():
                    if not isinstance(rec, dict):
                        continue
                    merged = self._blank_person()
                    for key in merged:
                        if key in rec:
                            merged[key] = rec[key]
                    self._people[pid] = merged
                logger.info("IdentityState 载入 %d 份身份档案 ← %s",
                            len(self._people), self._path)
        except Exception as e:  # 文件损坏也不阻塞启动
            logger.warning("IdentityState 读取失败，按空状态启动: %s", e)
            self._people = {}

    def _save(self) -> None:
        try:
            directory = os.path.dirname(os.path.abspath(self._path))
            os.makedirs(directory, exist_ok=True)
            tmp_path = self._path + ".tmp"
            with open(tmp_path, "w", encoding="utf-8") as f:
                json.dump({"version": 1, "people": self._people},
                          f, ensure_ascii=False, indent=2)
            os.replace(tmp_path, self._path)
        except Exception as e:
            logger.warning("IdentityState 保存失败: %s", e)

    # ---------------- 写操作 ----------------

    def set_persona(self, person_id: str, role_name: str, relationship_status: str) -> None:
        """设定她在这个人面前的角色名 / 人设概要 与 关系状态。"""
        with self._lock:
            rec = self._ensure(person_id)
            rec["role_name"] = (role_name or "").strip()
            rec["relationship_status"] = (relationship_status or "").strip()
            self._save()

    def mark_topic(self, person_id: str, topic: str) -> None:
        """手动标记当前话题。"""
        with self._lock:
            rec = self._ensure(person_id)
            rec["last_topic"] = (topic or "").strip()
            self._save()

    def record_turn(self, person_id: str, text: Optional[str] = None,
                    seconds: float = 0) -> Dict[str, Any]:
        """每聊一轮调用一次：轮次+1、时长累加；给了 text 就顺手更新最近话题。"""
        with self._lock:
            rec = self._ensure(person_id)
            rec["message_count"] += 1
            try:
                rec["total_seconds"] += float(seconds or 0)
            except (TypeError, ValueError):
                pass
            if text:
                topic = _extract_topic(text)
                if topic:
                    rec["last_topic"] = topic
            self._save()
            return dict(rec)

    # ---------------- 读操作 ----------------

    def get_state(self, person_id: str) -> Dict[str, Any]:
        """返回某人的身份档案拷贝；不存在时返回空白档案（不落盘、不抛错）。"""
        with self._lock:
            rec = self._people.get(person_id)
            return dict(rec) if rec else self._blank_person()

    def inject(self, person_id: str) -> str:
        """注入到 system prompt 最开头的身份块（中文）；状态缺失给温和占位。"""
        with self._lock:
            rec = self._people.get(person_id)

        if not rec:
            # 第一次见这个人：温和的初见面口吻
            return ("【我是谁】我是一个正在陪你聊天的AI伙伴；"
                    "我们的关系：刚认识，慢慢来；"
                    "这是我们的第一次对话，从当下开始就好。")

        role = rec.get("role_name") or "一个正在陪你聊天的AI伙伴"
        rel = rec.get("relationship_status") or "刚认识，还在慢慢了解彼此"
        turns = int(rec.get("message_count") or 0)
        duration = _format_duration(float(rec.get("total_seconds") or 0))
        topic = rec.get("last_topic") or "还没有固定话题，从当下开始就好"
        return (f"【我是谁】我是{role}；我们的关系：{rel}；"
                f"这是我们聊的第{turns}轮，累计{duration}；"
                f"上次我们聊到{topic}，接着这个往下。")
