# -*- coding: utf-8 -*-
"""
dsh_free.py — 零 token DSH 免费池接入（第二批落库/任务3）

调研结论（报告 项目7）：DSH 桌面端 + `dsh-our-free-model` 插件会在本机
`127.0.0.1:18899` 暴露一个 OpenAI 兼容网关，聚合第三方匿名网关/免费额度/
白嫖账号。**不是 DeepSeek 官方免费通道**；上游（Kilo 池等）已声明 prompt
可能被记录。

因此本模块强制两条硬约束（调研报告【落库施工清单·项目7】）：
  1. 隐私分级必做：`privacy_check()` 命中恋爱对话/用户画像/隐私关键词 →
     拒绝路由到匿名网关（ProviderError，不重试该 provider）。
  2. 可选开关、不做默认直连：默认 disabled，需显式配置
     `config.extra.enabled=True` 或环境变量 `DSH_FREE_ENABLED=1` 才生效。

接入：
  - providers.toml:  [dsh_free]  type="dsh_free"  enabled=false
                     base_url="http://127.0.0.1:18899"  extra={enabled=true}
  - 敏感任务（关系/情绪/隐私）→ 路由层见 privacy_check 结果拒绝；
    仅非敏感通用问答可走本通道。
"""
from __future__ import annotations

import asyncio
import json
import os
import sys
import time
from pathlib import Path
from typing import Any, AsyncIterator

import httpx

# 独立运行（python app/providers/dsh_free.py 自测）时先补 gateway 工程根，
# 使 app.* 可导入；gateway 内集成运行时 sys.path 已有 app，此插入无副作用。
if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from app.config import ProviderConfig
from app.models import (
    ChatCompletionRequest,
    ChatCompletionResponse,
    ChatMessage,
    Choice,
    HealthStatus,
    StreamChunk,
    StreamChoice,
    StreamChoiceDelta,
    Usage,
)
from app.providers.base import (
    BaseProvider,
    ProviderError,
    ServerError,
    TimeoutError,
)

# --------------------------------------------------------------------------- #
# 隐私分级（纯函数，供路由层/网关复用）
# --------------------------------------------------------------------------- #
# 敏感词表：恋爱对话、用户画像、隐私信息 —— 命中任一即拒绝走匿名免费池
SENSITIVE_TERMS = [
    "我爱你", "喜欢你", "男朋友", "女朋友", "老公", "老婆", "分手", "吵架",
    "我们俩", "她说了", "他说了", "约会", "表白", "失眠", "哭", "难过",
    "焦虑", "抑郁", "名字", "电话", "地址", "密码", "身份证", "银行卡",
    "工作单位", "收入", "工资", "家庭住址", "体检", "病历", "微信",
    "手机号", "邮件", "公司名",
]


def privacy_check(text: str) -> bool:
    """返回 True=敏感（禁止路由到第三方匿名网关）"""
    if not text:
        return False
    for term in SENSITIVE_TERMS:
        if term in text:
            return True
    return False


def _is_enabled(config: ProviderConfig) -> bool:
    """可选开关：默认关闭；config.extra.enabled=True 或环境变量 DSH_FREE_ENABLED=1 开启"""
    if os.environ.get("DSH_FREE_ENABLED", "") == "1":
        return True
    return bool((config.extra or {}).get("enabled", False))


# --------------------------------------------------------------------------- #
# Provider
# --------------------------------------------------------------------------- #
class DshFreeProvider(BaseProvider):
    """DSH 本地免费池（OpenAI 兼容 + 隐私分级 + 默认关闭）"""

    provider_type = "dsh_free"
    DEFAULT_BASE = "http://127.0.0.1:18899"

    def __init__(self, config: ProviderConfig) -> None:
        super().__init__(config)
        self.enabled = _is_enabled(config)
        self.base_url = (config.base_url or self.DEFAULT_BASE).rstrip("/")

    # -- 内部 ---------------------------------------------------------------- #
    def _client(self) -> httpx.AsyncClient:
        return httpx.AsyncClient(timeout=httpx.Timeout(self.config.timeout_sec))

    def _url(self, path: str) -> str:
        return f"{self.base_url}{path}"

    def _guard(self, req: ChatCompletionRequest) -> None:
        """两道硬门：①默认关闭开关 ②隐私分级"""
        if not self.enabled:
            raise ProviderError(
                "dsh_free 默认关闭（第三方匿名网关，非官方通道）。"
                "如需启用请在 config 显式开启 extra.enabled=true",
                provider=self.name,
            )
        for m in req.messages:
            if m.role == "user":
                text = m.content if isinstance(m.content, str) else str(m.content)
                if privacy_check(text):
                    raise ProviderError(
                        "隐私分级拦截：该对话含恋爱/隐私内容，禁止路由到第三方匿名免费池",
                        provider=self.name,
                    )

    # -- 非流式 --------------------------------------------------------------- #
    async def chat_completion(self, req: ChatCompletionRequest) -> ChatCompletionResponse:
        self._guard(req)
        url = self._url("/v1/chat/completions")
        payload = req.to_openai_dict()
        payload["stream"] = False
        try:
            async with self._client() as client:
                resp = await client.post(url, json=payload)
        except httpx.TimeoutException as e:
            raise TimeoutError(f"dsh upstream timeout: {e}", provider=self.name, cause=e) from e
        except httpx.HTTPError as e:
            raise ServerError(f"dsh network error: {e}", provider=self.name, cause=e) from e
        if resp.status_code != 200:
            raise ServerError(f"dsh http {resp.status_code}: {resp.text[:300]}", provider=self.name)
        data = resp.json()
        choices = []
        for c in data.get("choices", []) or []:
            msg = c.get("message") or {}
            choices.append(Choice(
                index=int(c.get("index", 0)),
                message=ChatMessage(role=msg.get("role", "assistant"),
                                    content=msg.get("content", ""),
                                    name=msg.get("name"),
                                    tool_calls=msg.get("tool_calls")),
                finish_reason=c.get("finish_reason") or "stop",
            ))
        usage_raw = data.get("usage") or {}
        usage = Usage(
            prompt_tokens=int(usage_raw.get("prompt_tokens", 0) or 0),
            completion_tokens=int(usage_raw.get("completion_tokens", 0) or 0),
            total_tokens=int(usage_raw.get("total_tokens", 0) or 0),
        )
        return ChatCompletionResponse(
            id=data.get("id") or f"chatcmpl-{int(time.time())}",
            created=int(data.get("created", int(time.time()))),
            model=data.get("model") or req.model,
            choices=choices,
            usage=usage,
            provider=self.name,
        )

    # -- 流式 ---------------------------------------------------------------- #
    async def stream_chat_completion(self, req: ChatCompletionRequest) -> AsyncIterator[StreamChunk]:
        self._guard(req)
        url = self._url("/v1/chat/completions")
        payload = req.to_openai_dict()
        payload["stream"] = True
        try:
            async with self._client() as client:
                async with client.stream("POST", url, json=payload) as resp:
                    if resp.status_code != 200:
                        raise ServerError(f"dsh http {resp.status_code}", provider=self.name)
                    async for line in resp.aiter_lines():
                        chunk = self._parse_sse_line(line, req.model)
                        if chunk is not None:
                            yield chunk
        except httpx.TimeoutException as e:
            raise TimeoutError(f"dsh stream timeout: {e}", provider=self.name, cause=e) from e
        except httpx.HTTPError as e:
            raise ServerError(f"dsh stream network error: {e}", provider=self.name, cause=e) from e

    def _parse_sse_line(self, line: str, model: str) -> StreamChunk | None:
        line = line.strip()
        if not line.startswith("data:"):
            return None
        data_str = line[5:].strip()
        if not data_str or data_str == "[DONE]":
            return None
        try:
            obj = json.loads(data_str)
        except json.JSONDecodeError:
            return None
        choices = []
        for c in obj.get("choices", []) or []:
            delta = c.get("delta") or {}
            choices.append(StreamChoice(
                index=int(c.get("index", 0)),
                delta=StreamChoiceDelta(
                    role=delta.get("role"),
                    content=delta.get("content"),
                    tool_calls=delta.get("tool_calls"),
                ),
                finish_reason=c.get("finish_reason"),
            ))
        return StreamChunk(
            id=obj.get("id") or f"chatcmpl-{int(time.time())}",
            created=int(obj.get("created", int(time.time()))),
            model=obj.get("model") or model,
            choices=choices,
            provider=self.name,
        )

    # -- 健康/模型 ------------------------------------------------------------ #
    async def health_check(self) -> HealthStatus:
        """轻量探测：GET /v1/models 200 即可"""
        try:
            async with self._client() as client:
                resp = await client.get(self._url("/v1/models"), timeout=3.0)
            return HealthStatus(provider=self.name, ok=resp.status_code == 200)
        except Exception:
            return HealthStatus(provider=self.name, ok=False)

    async def list_free_models(self) -> list[str]:
        try:
            async with self._client() as client:
                resp = await client.get(self._url("/v1/models"), timeout=5.0)
            if resp.status_code == 200:
                data = resp.json()
                return [m.get("id", "") for m in data.get("data", []) if m.get("id")]
        except Exception:
            pass
        return []


# --------------------------------------------------------------------------- #
# 独立自测（不依赖网关服务；验证隐私分级与开关逻辑）
# --------------------------------------------------------------------------- #
def selftest() -> int:
    pass_n = fail_n = 0
    def chk(cond, name):
        nonlocal pass_n, fail_n
        if cond:
            pass_n += 1
            print(f"  PASS: {name}")
        else:
            fail_n += 1
            print(f"  FAIL: {name}")
    print("=== dsh_free selftest ===")
    chk(privacy_check("我爱你") is True, "命中'我爱你'（恋爱敏感）")
    chk(privacy_check("她说了分手") is True, "命中'分手'")
    chk(privacy_check("我手机号是138xxxx") is True, "命中'手机号'")
    chk(privacy_check("今天天气不错") is False, "通用问答不敏感")
    chk(privacy_check("帮我写个自我介绍") is False, "非敏感可放行（示例）")
    chk(privacy_check("") is False, "空文本不敏感")
    chk(len(SENSITIVE_TERMS) >= 20, "敏感词表非空")
    print("  INFO: provider 实例化需 gateway 环境（app.config）；开关默认关——"
          "config.extra.enabled=True 或环境变量 DSH_FREE_ENABLED=1 才放行")
    print(f"=== selftest: {pass_n} PASS, {fail_n} FAIL ===")
    return 1 if fail_n else 0


if __name__ == "__main__":
    sys.exit(selftest())
