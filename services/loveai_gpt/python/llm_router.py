# -*- coding: utf-8 -*-
"""
llm_router.py — MoneyPrinterTurbo 借鉴模块3：Provider 统一路由

统一入口：根据 providers.toml 注册的 provider，按健康状态选最优调用。
与现有 free_model_router 的关系：free_model_router 是免费池路由，
本模块是完整 provider 网关（含本地 GGUF / Ollama / 云端）。
"""
import json
import os
from pathlib import Path
from dataclasses import dataclass, field
try:
    import tomllib
except ImportError:  # py3.10 及以下
    tomllib = None

_PROJECT_ROOT = Path(__file__).resolve().parents[3]
CONFIG = _PROJECT_ROOT / "config" / "providers.toml"

# 第三批：Colibri MoE 本地档（内存≥16GB + 开关 + 服务探活才可用；缺任一自动降级）
MOE_MIN_RAM_GB = 16.0
MOE_MODEL = "qwen3.6-35b-a3b"
MOE_BASE_URL = "http://127.0.0.1:8000/v1"


def detect_total_ram_gb() -> float:
    """Windows 物理内存 GB（ctypes；失败返回 0 = 无法确认）"""
    try:
        import ctypes
        class _MS(ctypes.Structure):
            _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                        ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                        ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                        ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                        ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]
        m = _MS(); m.dwLength = ctypes.sizeof(m)
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
        return m.ullTotalPhys / (1024.0 ** 3)
    except Exception:
        return 0.0


@dataclass
class Provider:
    name: str
    type: str
    enabled: bool
    healthy: bool = True
    fail_count: int = 0
    base_url: str = ""
    models: list = field(default_factory=list)


class LLMRouter:
    def __init__(self, config_path: str = None):
        self.config_path = Path(config_path) if config_path else CONFIG
        self.providers = self._load_config()
        self.forced_model = None   # 运行时斜杠指令切换的模型（第二批落库/任务4）
        self.forced_file = _PROJECT_ROOT / "config" / "forced_model.txt"
        self._load_forced()

    def _load_config(self) -> list:
        """解析 providers.toml 注册 provider；解析失败/文件缺失回退内置默认"""
        if tomllib is None or not self.config_path.exists():
            return self._fallback()
        try:
            with open(self.config_path, "rb") as f:
                cfg = tomllib.load(f)
            out = []
            for name, sec in cfg.items():
                if not isinstance(sec, dict):
                    continue
                out.append(Provider(
                    name=name,
                    type=sec.get("type", "unknown"),
                    enabled=bool(sec.get("enabled", True)),
                    base_url=sec.get("base_url", ""),
                    models=list(sec.get("models", [])),
                ))
            # 第三批：providers.toml 无 colibri 时补内置 local 档（默认 disabled，
            # 内存≥16GB 且用户显式开启才参与路由，缺任一条件自动降级）
            if not any(p.name == "colibri" for p in out):
                out.append(Provider(
                    name="colibri", type="colibri", enabled=False,
                    base_url=MOE_BASE_URL, models=[MOE_MODEL],
                ))
            return out
        except Exception:
            return self._fallback()

    def _fallback(self) -> list:
        return [
            Provider("ollama_local", "ollama", True, base_url="http://127.0.0.1:11434", models=["loveai-qwen05b"]),
            Provider("qwen_local_gguf", "llama_cpp", True, models=["qwen2.5-0.5b-instruct-q4_k_m"]),
        ]

    def select(self) -> Provider:
        """健康 provider 选第一个可用的；若已斜杠切换模型则优先 forced_model 所在 provider"""
        if self.forced_model:
            for p in self.providers:
                if p.enabled and p.healthy and self.forced_model in p.models:
                    return p
        for p in self.providers:
            if p.enabled and p.healthy:
                return p
        return None

    def report_fail(self, name: str):
        for p in self.providers:
            if p.name == name:
                p.fail_count += 1
                if p.fail_count >= 3:
                    p.healthy = False

    def report_ok(self, name: str):
        for p in self.providers:
            if p.name == name:
                p.fail_count = 0
                p.healthy = True

    # ------------------------------------------------------------------ #
    # 斜杠切模型（第二批落库/任务4，借鉴 Hermes TUI 斜杠指令）
    # ------------------------------------------------------------------ #
    @staticmethod
    def parse_slash_command(text: str):
        """识别对话中的斜杠指令：`/model <模型名>` → ("model", "模型名")。
        命中斜杠指令返回 (cmd, arg)；无指令返回 None。
        注意：仅当文本以斜杠开头且形如 /cmd [arg] 才算指令。"""
        if not text:
            return None
        t = text.strip()
        if not t.startswith("/"):
            return None
        parts = t.split(maxsplit=1)
        cmd = parts[0].lstrip("/").lower()
        arg = parts[1].strip() if len(parts) > 1 else ""
        if not cmd:
            return None
        return (cmd, arg)

    def switch_model(self, name: str) -> bool:
        """切换模型：name 须存在于某已注册 provider 的 models 列表；
        成功则设为 forced_model 并持久化（下次生效），返回 True；否则 False。"""
        name = (name or "").strip()
        if not name:
            return False
        for p in self.providers:
            if p.enabled and name in p.models:
                self.forced_model = name
                try:
                    self.forced_file.parent.mkdir(parents=True, exist_ok=True)
                    self.forced_file.write_text(name, encoding="utf-8")
                except Exception:
                    pass
                return True
        return False

    def _load_forced(self):
        """启动时读取上次持久化的 forced_model（config 目录只读失败则忽略）"""
        try:
            if self.forced_file.exists():
                v = self.forced_file.read_text(encoding="utf-8").strip()
                if v:
                    self.forced_model = v
        except Exception:
            self.forced_model = None

    def current_model(self) -> str:
        """当前生效模型名（forced_model 优先，否则第一个健康 provider 的首模型）"""
        if self.forced_model:
            return self.forced_model
        p = self.select()
        if p and p.models:
            return p.models[0]
        return "unknown"

    # ------------------------------------------------------------------ #
    # 第三批：MoE 降级链（Colibri；"有 MoE 用 MoE，没有回退蒸馏"）
    # ------------------------------------------------------------------ #
    def moe_usable(self) -> bool:
        """MoE 三道门：内存≥16GB + colibri 开关开 + 服务探活。
        开关 = providers.toml 里 colibri.enabled=true 或环境变量 COLIBRI_ENABLED=1。"""
        if not (detect_total_ram_gb() >= MOE_MIN_RAM_GB):
            return False
        enabled = os.environ.get("COLIBRI_ENABLED", "") == "1"
        for p in self.providers:
            if p.name == "colibri":
                enabled = enabled or p.enabled
                break
        if not enabled:
            return False
        return self._moe_service_up()

    def _moe_service_up(self, timeout: float = 2.0) -> bool:
        """探活 coli serve（http://127.0.0.1:8000）"""
        try:
            import urllib.request
            url = MOE_BASE_URL.rstrip("/v1") + "/health"
            with urllib.request.urlopen(url, timeout=timeout) as r:
                return r.status in (200, 404)
        except Exception:
            return False

    def route_with_moe(self) -> dict:
        """降级链决策：{"path": "moe"|"provider"|"distill", "target": 名称, "reason": ""|原因}
        - moe:       MoE 可用 → 走 colibri 本地推理（qwen3.6-35b-a3b）
        - provider:  MoE 不可用 → 回退现有健康 provider（云端/本地 API）
        - distill:   也无可用 provider → 回退 C 侧 27M 蒸馏兜底"""
        if self.moe_usable():
            return {"path": "moe", "target": "colibri", "model": MOE_MODEL, "reason": ""}
        p = self.select()
        if p:
            return {"path": "provider", "target": p.name,
                    "model": (p.models[0] if p.models else ""),
                    "reason": "MoE 不可用（内存/开关/服务任一不满足），回退现有 provider"}
        return {"path": "distill", "target": "c_distill", "model": "27M蒸馏",
                "reason": "MoE 与全部 provider 均不可用，回退 C 侧蒸馏兜底"}


if __name__ == "__main__":
    r = LLMRouter()
    print("selected:", r.select())
    r.report_fail("ollama_local")
    r.report_fail("ollama_local")
    r.report_fail("ollama_local")
    print("after 3 fails:", r.select())
    # 第二批落库/任务4：斜杠切模型自测
    print("--- 斜杠切模型自测 ---")
    tests = [
        ("/model qwen2.5-0.5b-instruct-q4_k_m", ("model", "qwen2.5-0.5b-instruct-q4_k_m")),
        ("/model   spaced-name", ("model", "spaced-name")),
        ("/help", ("help", "")),
        ("普通对话文本", None),
        ("", None),
        ("/", None),
    ]
    ok = True
    for text, expect in tests:
        got = LLMRouter.parse_slash_command(text)
        mark = "PASS" if got == expect else "FAIL"
        if got != expect:
            ok = False
        print(f"  {mark}: {text!r} -> {got}")
    ok = ok and r.switch_model("free/qwen2.5-72b")
    print(f"  switch_model(真实配置模型): {'PASS' if ok else 'FAIL'}")
    bad = r.switch_model("不存在-模型名")
    print(f"  switch_model(不存在模型) 拒绝: {'PASS' if not bad else 'FAIL'}")
    ok = ok and not bad
    print(f"  current_model: {r.current_model()}")
    print(f"  斜杠切模型自测: {'ALL PASS' if ok else 'HAS FAIL'}")

    # 第三批：MoE 降级链自测（本机无 coli serve/权重 → 必须走 provider/distill，不假装 MoE）
    print("--- 第三批 MoE 降级链自测 ---")
    ram = detect_total_ram_gb()
    moe_ok = ram >= MOE_MIN_RAM_GB
    print(f"  INFO: 物理内存 {ram:.1f}GB, 门槛 {MOE_MIN_RAM_GB:g}GB -> {'达标' if moe_ok else '不足'}")
    if not moe_ok:
        print("  FAIL: 内存未达门槛（本机应为 32GB）")
        ok = False
    elif r.moe_usable():
        print("  FAIL: 无 coli serve/权重时不应误判 MoE 可用")
        ok = False
    else:
        print("  PASS: 无服务/无权重 → MoE 不可用（如实降级）")
    dec = r.route_with_moe()
    print(f"  INFO: 降级链决策: path={dec['path']} target={dec['target']} reason={dec['reason'][:40]}")
    if dec["path"] in ("provider", "distill"):
        print("  PASS: MoE 不可用时正确回退现有 provider / 蒸馏兜底")
    else:
        print("  FAIL: 应回退而非走 MoE")
        ok = False
    colibri_p = next((p for p in r.providers if p.name == "colibri"), None)
    if colibri_p and colibri_p.models == [MOE_MODEL]:
        print("  PASS: colibri local 档已注册（模型 qwen3.6-35b-a3b）")
    else:
        print("  FAIL: colibri local 档未正确注册")
        ok = False
    print(f"  第三批 MoE 降级链自测: {'ALL PASS' if ok else 'HAS FAIL'}")
    import sys
    sys.exit(0 if ok else 1)
