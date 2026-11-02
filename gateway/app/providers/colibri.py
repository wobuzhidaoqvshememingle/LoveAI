# -*- coding: utf-8 -*-
"""
colibri.py — Colibri MoE 推理后端接入（第三批落库 / 调研报告项目3 施工清单）

调研结论（勿重复调研）：
- Colibri（JustVugg/colibri，Apache-2.0，约 4.2 万★）机制 = 17B 稠密底座常驻 +
  专家从 SSD 流式取；冷解码 0.05-0.1 token/s（演示级，不能照搬跑 744B 怪兽）。
- 对 LoveAI 的价值：内存 ≥16GB 起跑 Qwen3.6-35B-A3B 类 MoE（激活 3B，int4 权重
  约 20GB），替代 27M 蒸馏小模型。本机已确认 32GB（双条 16GB），达门槛。
- 落地形态：本 provider 对接 colibri 常驻服务 `coli serve` 的 OpenAI 兼容网关
  （默认 http://127.0.0.1:8000/v1）；python 侧由 llm_router 做降级链——
  "有 MoE（内存+开关+服务+模型齐全）用 MoE，缺任一条件自动回退现有 provider /
  C 侧蒸馏兜底"。

三道门（全部满足才算 usable）：
  1. 内存门槛：物理内存 ≥ 16GB（<16GB 自动跳过，不实例化推理）；
  2. 配置开关：默认关闭，需 config.extra.enabled=true 或环境变量 COLIBRI_ENABLED=1
     显式开启（模型权重未下载前不应误启用）；
  3. 服务探活：colibri 服务实际可访问（GET /health 或 /v1/models 200）。

自测（无 colibri.exe / 无模型时）：验证内存门槛、开关、探活与降级决策逻辑真实可测，
不做假推理。
"""
from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path
from typing import Any, AsyncIterator

import httpx

# 独立运行（python app/providers/colibri.py 自测）时先补 gateway 工程根；
# gateway 内集成运行时 sys.path 已有 app，此插入无副作用。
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

MOE_MIN_RAM_GB = 16.0          # 内存门槛：<16GB 自动跳过 MoE 路线
MOE_MODEL = "qwen3.6-35b-a3b"  # 目标 MoE 模型（激活 3B，int4 权重约 20GB）
DEFAULT_BASE = "http://127.0.0.1:8000"


# --------------------------------------------------------------------------- #
# 内存门槛检测（Windows 物理内存，ctypes 免依赖）
# --------------------------------------------------------------------------- #
def detect_total_ram_gb() -> float:
    """返回物理内存 GB（Windows GlobalMemoryStatusEx；失败返回 0 表示"无法确认"）"""
    try:
        import ctypes

        class _MEMORYSTATUSEX(ctypes.Structure):
            _fields_ = [
                ("dwLength", ctypes.c_ulong),
                ("dwMemoryLoad", ctypes.c_ulong),
                ("ullTotalPhys", ctypes.c_ulonglong),
                ("ullAvailPhys", ctypes.c_ulonglong),
                ("ullTotalPageFile", ctypes.c_ulonglong),
                ("ullAvailPageFile", ctypes.c_ulonglong),
                ("ullTotalVirtual", ctypes.c_ulonglong),
                ("ullAvailVirtual", ctypes.c_ulonglong),
                ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
            ]
        m = _MEMORYSTATUSEX()
        m.dwLength = ctypes.sizeof(m)
        if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)):
            return 0.0
        return m.ullTotalPhys / (1024.0 ** 3)
    except Exception:
        return 0.0


def ram_meets_gate() -> bool:
    """内存门槛：≥16GB 才允许走 MoE 路线（<16GB 自动跳过）"""
    return detect_total_ram_gb() >= MOE_MIN_RAM_GB


# --------------------------------------------------------------------------- #
# Provider
# --------------------------------------------------------------------------- #
class ColibriProvider(BaseProvider):
    """Colibri 本地 MoE 服务（OpenAI 兼容网关，三道门：内存/开关/探活）"""

    provider_type = "colibri"

    def __init__(self, config: ProviderConfig) -> None:
        super().__init__(config)
        # base_url 可能带尾 /v1（config.example.yaml 写法），统一剥掉：
        # 否则 _url("/v1/chat/completions") 会拼成 .../v1/v1/chat/completions（潜伏 bug）
        self.base_url = (config.base_url or DEFAULT_BASE).rstrip("/").removesuffix("/v1")
        # 配置开关：默认关闭，需 extra.enabled=true 或环境变量 COLIBRI_ENABLED=1
        self.enabled = os.environ.get("COLIBRI_ENABLED", "") == "1" or bool(
            (config.extra or {}).get("enabled", False)
        )
        self._health_cache: tuple[float, bool] | None = None

    # -- 三道门 ------------------------------------------------------------------ #
    def usable(self) -> bool:
        """全部条件满足才可用：内存≥16GB + 开关开 + 服务探活"""
        if not ram_meets_gate():
            return False
        if not self.enabled:
            return False
        return self._probe_service()

    def gate_reason(self) -> str:
        """不可用时给出明确原因（供降级链日志/UI 显示，不吞错误）"""
        if not ram_meets_gate():
            return f"内存不足: {detect_total_ram_gb():.1f}GB < {MOE_MIN_RAM_GB:g}GB（自动跳过 MoE）"
        if not self.enabled:
            return "配置开关未开（默认关闭：config.extra.enabled=true 或 COLIBRI_ENABLED=1）"
        if not self._probe_service():
            return f"colibri 服务未探活（{self.base_url}；需先常驻 `coli serve` 并下载 Qwen3.6-35B-A3B 权重）"
        return ""

    # -- 内部 ------------------------------------------------------------------ #
    def _probe_service(self, timeout: float = 2.0) -> bool:
        """轻量探活：/health 或 /v1/models 2xx。结果 30s 内缓存，避免每轮打探。"""
        now = time.monotonic()
        if self._health_cache and now - self._health_cache[0] < 30:
            return self._health_cache[1]
        ok = False
        try:
            with httpx.Client(timeout=timeout) as c:
                r = c.get(self._url("/health"))
                ok = r.status_code in (200, 404)  # 404=服务在但路径差异，视为活着
                if not ok:
                    r2 = c.get(self._url("/v1/models"))
                    ok = r2.status_code == 200
        except Exception:
            ok = False
        self._health_cache = (now, ok)
        return ok

    def _client(self) -> httpx.AsyncClient:
        return httpx.AsyncClient(timeout=httpx.Timeout(self.config.timeout_sec))

    def _url(self, path: str) -> str:
        return f"{self.base_url}{path}"

    def _guard(self, req: ChatCompletionRequest) -> None:
        if not self.usable():
            raise ProviderError(
                f"colibri 不可用: {self.gate_reason()}（降级链已回退，不应走到此处）",
                provider=self.name,
            )

    # -- 非流式 ---------------------------------------------------------------- #
    async def chat_completion(self, req: ChatCompletionRequest) -> ChatCompletionResponse:
        self._guard(req)
        url = self._url("/v1/chat/completions")
        payload = req.to_openai_dict()
        payload["stream"] = False
        try:
            async with self._client() as client:
                resp = await client.post(url, json=payload)
        except httpx.TimeoutException as e:
            raise TimeoutError(f"colibri timeout: {e}", provider=self.name, cause=e) from e
        except httpx.HTTPError as e:
            raise ServerError(f"colibri network error: {e}", provider=self.name, cause=e) from e
        if resp.status_code != 200:
            raise ServerError(f"colibri http {resp.status_code}: {resp.text[:300]}", provider=self.name)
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
                        raise ServerError(f"colibri http {resp.status_code}", provider=self.name)
                    async for line in resp.aiter_lines():
                        chunk = self._parse_sse_line(line, req.model)
                        if chunk is not None:
                            yield chunk
        except httpx.TimeoutException as e:
            raise TimeoutError(f"colibri stream timeout: {e}", provider=self.name, cause=e) from e
        except httpx.HTTPError as e:
            raise ServerError(f"colibri stream network error: {e}", provider=self.name, cause=e) from e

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
                delta=StreamChoiceDelta(role=delta.get("role"),
                                        content=delta.get("content"),
                                        tool_calls=delta.get("tool_calls")),
                finish_reason=c.get("finish_reason"),
            ))
        return StreamChunk(
            id=obj.get("id") or f"chatcmpl-{int(time.time())}",
            created=int(obj.get("created", int(time.time()))),
            model=obj.get("model") or model,
            choices=choices,
            provider=self.name,
        )

    # -- 模型/健康 -------------------------------------------------------------- #
    async def list_models(self) -> list[str]:
        try:
            async with self._client() as client:
                resp = await client.get(self._url("/v1/models"), timeout=5.0)
            if resp.status_code == 200:
                data = resp.json()
                return [m.get("id", "") for m in data.get("data", []) if m.get("id")]
        except Exception:
            pass
        return [MOE_MODEL]

    async def health_check(self) -> HealthStatus:
        return HealthStatus(provider=self.name, ok=self._probe_service())


# --------------------------------------------------------------------------- #
# 降级链决策（python 侧 llm_router 复用；C 侧蒸馏兜底）
# --------------------------------------------------------------------------- #
def moe_route_decision(enabled: bool | None = None, base_url: str | None = None) -> dict:
    """返回当前 MoE 路线决策（供 llm_router / 桌宠对话选择路径）：
      {"usable": bool, "backend": "colibri"|None, "model": "qwen3.6-35b-a3b"|None,
       "reason": 不可用原因}
    """
    ram = detect_total_ram_gb()
    if ram < MOE_MIN_RAM_GB:
        return {"usable": False, "backend": None, "model": None,
                "reason": f"内存 {ram:.1f}GB < {MOE_MIN_RAM_GB:g}GB，MoE 自动跳过（回退蒸馏）"}
    if enabled is False:
        return {"usable": False, "backend": None, "model": None, "reason": "开关未开（默认关闭）"}
    try:
        cfg = ProviderConfig(
            name="colibri", type="colibri", base_url=base_url or DEFAULT_BASE,
            models=[MOE_MODEL], priority=10, cost_tier="free",
            enabled=enabled is not False, extra={"enabled": enabled is True},
        )
        p = ColibriProvider(cfg)
        if p.usable():
            return {"usable": True, "backend": "colibri", "model": MOE_MODEL, "reason": ""}
        return {"usable": False, "backend": None, "model": None, "reason": p.gate_reason()}
    except Exception as e:
        return {"usable": False, "backend": None, "model": None,
                "reason": f"探活异常: {e}"}


# --------------------------------------------------------------------------- #
# 自测（无 colibri 服务/无模型时验证三道门与降级逻辑，不做假推理）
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
    print("=== colibri selftest ===")
    ram = detect_total_ram_gb()
    print(f"  INFO: 物理内存 {ram:.1f}GB")
    chk(ram_meets_gate(), f"内存门槛（≥{MOE_MIN_RAM_GB:g}GB 才走 MoE；本机应达标）")
    chk(MOE_MODEL == "qwen3.6-35b-a3b", "目标模型名 qwen3.6-35b-a3b")
    # 开关默认关 → 不可用（即使内存达标）
    d_off = moe_route_decision(enabled=False)
    chk(d_off["usable"] is False and "开关" in d_off["reason"], "开关未开 → 自动降级（默认关闭）")
    # 开关开 + 服务未跑 → 不可用（探活如实失败）
    d_on = moe_route_decision(enabled=True)
    print(f"  INFO: 开关开后的降级原因: {d_on['reason']}")
    chk(d_on["usable"] is False, "开关开但 coli serve 未运行 → 探活失败降级（不假装推理）")
    chk(d_on["reason"] != "", "降级原因非空（如实标注）")
    # 降级链：MoE 不可用时回退现有 provider / 蒸馏（由 llm_router 执行，此处验证决策出口）
    chk(d_on["backend"] is None, "MoE 不可用 → backend=None（回退蒸馏兜底）")
    print("=== selftest: %d PASS, %d FAIL ===" % (pass_n, fail_n))
    return 1 if fail_n else 0


if __name__ == "__main__":
    sys.exit(selftest())
