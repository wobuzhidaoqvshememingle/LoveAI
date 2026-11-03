# -*- coding: utf-8 -*-
"""
Key 自动识别与探测。

流程:
  1. detect_by_prefix(raw_key) 精确命中 -> 直接返回指纹
  2. 没命中但 looks_like_generic_sk(raw_key) 为真:
     并发请求 GENERIC_OPENAI_COMPATIBLE_CANDIDATES 中每个 base_url 的
     GET /models (带 Authorization: Bearer <key>), 哪个 200 即命中
  3. 识别结果写 discovered_keys 表 (api_key 用 security.encrypt 密文存)
"""
from __future__ import annotations

import asyncio
import json
import logging
import time
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

import httpx

from app.config import GatewayConfig
from app.db import Database
from app.providers.key_detect import (
    GENERIC_OPENAI_COMPATIBLE_CANDIDATES,
    detect_by_prefix,
    looks_like_generic_sk,
)
from app.security import encrypt

logger = logging.getLogger(__name__)


@dataclass
class DiscoveredKey:
    provider_type: str
    provider_name: str
    base_url: str
    models: List[str]
    raw_key: str
    matched_by: str = "detected"  # "prefix" | "probe"（供调用方区分命中方式）

    def to_dict(self) -> Dict[str, Any]:
        return {
            "provider_type": self.provider_type,
            "provider_name": self.provider_name,
            "base_url": self.base_url,
            "models": self.models,
            "matched_by": self.matched_by,
        }


class KeyAutoDetector:
    def __init__(self, cfg: GatewayConfig, db: Database,
                 master_key_env: str = "GATEWAY_MASTER_KEY") -> None:
        self.cfg = cfg
        self.db = db
        # G7e-11：与 routes/admin.py 贴 Key 流程保持一致的主密钥环境变量名，
        # 否则自定义 master_key_env 时会用错主密钥解不开旧密文。
        self.master_key_env = master_key_env

    # ------------------------------------------------------------------ #
    # 主入口
    # ------------------------------------------------------------------ #
    async def detect(self, raw_key: str) -> Optional[DiscoveredKey]:
        raw_key = (raw_key or "").strip()
        if not raw_key:
            return None

        # 1) 前缀精确匹配
        fp = detect_by_prefix(raw_key)
        if fp:
            discovered = DiscoveredKey(
                provider_type=fp.provider_type,
                provider_name=fp.provider_name,
                base_url=fp.default_base_url,
                models=[],
                raw_key=raw_key,
                matched_by="prefix",
            )
            # 可选: 拉一次 models 列表
            discovered.models = await self._probe_models(discovered.base_url, raw_key)
            self._persist(discovered)
            return discovered

        # 2) 模糊 sk- 并发探测
        if looks_like_generic_sk(raw_key):
            discovered = await self._probe_generic(raw_key)
            if discovered:
                self._persist(discovered)
                return discovered

        return None

    # ------------------------------------------------------------------ #
    # 内部
    # ------------------------------------------------------------------ #
    async def _probe_generic(self, raw_key: str) -> Optional[DiscoveredKey]:
        tasks = [
            self._probe_one(name, base_url, raw_key)
            for name, base_url in GENERIC_OPENAI_COMPATIBLE_CANDIDATES
        ]
        for coro in asyncio.as_completed(tasks):
            try:
                result = await coro
            except Exception:
                continue
            if result is not None:
                # 取消其余
                for t in tasks:
                    if not t.done():
                        t.cancel()
                return result
        return None

    async def _probe_one(
        self, name: str, base_url: str, raw_key: str
    ) -> Optional[DiscoveredKey]:
        models = await self._probe_models(base_url, raw_key)
        if models is None:
            return None
        return DiscoveredKey(
            provider_type="openai_compatible",
            provider_name=name,
            base_url=base_url,
            models=models,
            raw_key=raw_key,
            matched_by="probe",
        )

    async def _probe_models(self, base_url: str, raw_key: str) -> Optional[List[str]]:
        url = base_url.rstrip("/") + "/models"
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                resp = await client.get(
                    url,
                    headers={"Authorization": f"Bearer {raw_key}"},
                )
                if resp.status_code != 200:
                    return None
                data = resp.json()
        except Exception as e:
            logger.debug("probe %s failed: %s", url, e)
            return None

        items = []
        if isinstance(data, dict):
            items = list(data.get("data") or data.get("models") or [])
        elif isinstance(data, list):
            items = list(data)
        out: List[str] = []
        for it in items:
            if isinstance(it, dict):
                mid = it.get("id") or it.get("model") or it.get("name")
                if mid:
                    out.append(str(mid))
            elif isinstance(it, str):
                out.append(it)
        return out

    # ------------------------------------------------------------------ #
    # 落库
    # ------------------------------------------------------------------ #
    def _persist(self, dk: DiscoveredKey) -> None:
        try:
            cipher = encrypt(dk.raw_key, data_dir=self.cfg.data_dir,
                             master_key_env=self.master_key_env)
        except Exception as e:
            logger.warning("encrypt key failed: %s", e)
            return
        now = time.time()
        with self.db.cursor() as cur:
            cur.execute(
                """INSERT INTO discovered_keys
                     (api_key_cipher, provider_type, provider_name, base_url,
                      models, detected_at, last_tested_at, last_health_ok)
                   VALUES (?,?,?,?,?,?,?,?)
                   ON CONFLICT(api_key_cipher) DO UPDATE SET
                     provider_type=excluded.provider_type,
                     provider_name=excluded.provider_name,
                     base_url=excluded.base_url,
                     models=excluded.models,
                     last_tested_at=excluded.last_tested_at,
                     last_health_ok=excluded.last_health_ok""",
                (
                    cipher,
                    dk.provider_type,
                    dk.provider_name,
                    dk.base_url,
                    json.dumps(dk.models, ensure_ascii=False),
                    now, now, 1,
                ),
            )

    def list_discovered(self) -> List[Dict[str, Any]]:
        """列出已识别的 key (不返回明文)。"""
        with self.db.cursor() as cur:
            cur.execute(
                """SELECT provider_type, provider_name, base_url, models,
                          detected_at, last_tested_at, last_health_ok
                   FROM discovered_keys ORDER BY detected_at DESC"""
            )
            return [dict(r) for r in cur.fetchall()]


# --------------------------------------------------------------------- #
# G7f P1-7：免费 key 轮换池（KeyAutoDetector 只做探测落库，这里做运行时轮换）
# --------------------------------------------------------------------- #
class KeyPoolRotator:
    """按 key 池轮询 + 失败轮换：每次 LLM 调用取一个 key，失败 mark_failure 切下一个。

    与 KeyAutoDetector（探测/落库）职责分离：本类只在运行时给「同一 provider 的多把
    免费 key」做 round-robin 与故障转移。单 key 池退化为恒返回那一把（行为不变）。
    """

    def __init__(self, keys: Optional[List[str]] = None) -> None:
        self._keys = [k.strip() for k in (keys or []) if k and k.strip()]
        self._idx = 0
        self._dead: set = set()  # 标记失败的 key（尾4位）

    def __len__(self) -> int:
        return len(self._keys)

    def next_key(self) -> Optional[str]:
        """取当前可用 key；全部标记为失败时回退到首把（fail-open，不阻断）。"""
        alive = [k for k in self._keys if k[-4:] not in self._dead]
        pool = alive or self._keys
        if not pool:
            return None
        k = pool[self._idx % len(pool)]
        self._idx = (self._idx + 1) % max(len(pool), 1)
        return k

    def mark_failure(self, key: str) -> None:
        """某 key 调用失败（401/429/超限），标记并切到下一把。"""
        if key and len(key) >= 4:
            self._dead.add(key[-4:])
        self._idx += 1

    def snapshot(self) -> Dict[str, Any]:
        """可观测：池大小、已死 key 尾4位（不返回明文）。"""
        return {"pool_size": len(self._keys),
                "alive": len(self._keys) - len(self._dead),
                "dead_tail4": sorted(self._dead)}
