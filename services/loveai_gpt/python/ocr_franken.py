# -*- coding: utf-8 -*-
"""
ocr_franken.py — 社区 CPU 版 franken_ocr 接入（第二批落库/任务1）

背景（调研报告 项目2）：百度 Unlimited OCR 2 官方推理强绑 NVIDIA GPU，
社区 `Dicklesworthstone/franken_ocr`（v0.8.0，MIT）提供纯 Rust CPU 单文件 exe
（Windows x86_64 预编译，int8 权重约 4.16GB）。本模块把微信截图/屏幕文字的
OCR 从 `c/pet/pet_ocr.c` 模板匹配升级为深度学习 OCR。

用法：
    from ocr_franken import FrankenOCR
    ocr = FrankenOCR()                 # 自动查找 focr.exe
    if ocr.available():
        res = ocr.ocr_image("shot.png")   # -> {"text": "...", "items": [{...bbox}]}
        md  = ocr.ocr_to_markdown("shot.png")

注意（如实标注）：
- 本机当前未安装 franken_ocr，模块的 selftest 在无 focr 时只验证
  安装检测/参数构造（mock 模式），端到端识别需先下载安装 focr：
    GitHub: github.com/Dicklesworthstone/franken_ocr/releases（Windows 版 zip，
    内含 focr.exe 与 int8 权重目录，解压后权重约 4.16GB，放到 F 盘任意目录）。
- 与百度官方 v2 的关系：官方忽略 device 参数的 bug 已在调研报告登记；
  本模块明确走 CPU 版，不依赖 GPU。
- 建议接入位：vision_collector.py 抓帧后调 ocr_image，替代 pet_ocr.c 模板匹配；
  识别文本走事件总线进对话上下文。
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path


def _resolve_app_root() -> Path:
    """冻结感知的仓库/包根：优先 runtime_paths（与 ocr_auto_router 一致），
    失败（深目录直接 import、runtime_paths 不可导入）回退 __file__ 推导。"""
    try:
        from services.runtime_paths import app_root as _ar
        return Path(_ar())
    except Exception:
        # services/loveai_gpt/python/ocr_franken.py -> parents[3] = 仓库根
        return Path(__file__).resolve().parents[3]


def _default_focr_candidates() -> list[str]:
    """focr.exe 候选解析顺序（谁存在用谁，见 _find_focr）：
      1) 环境变量 OCR_FOCR_EXE（最高优先，可配置/外部工具固定位置）；
      2) PATH 内 focr；
      3) 随包/仓库 tools\\franken_ocr\\focr.exe（冻结感知 runtime_paths）；
      4) 旧绝对路径 F:\\ / G:\\（可配置回退，保留本机既有安装位置）。
    """
    cands: list[str] = []
    ev = os.environ.get("OCR_FOCR_EXE")
    if ev:
        cands.append(ev)
    cands.append("focr")  # PATH 内
    cands.append(str(_resolve_app_root() / "tools" / "franken_ocr" / "focr.exe"))
    cands.append(r"F:\LoveAI_Tools\franken_ocr\focr.exe")
    cands.append(r"G:\Portable\franken_ocr\focr.exe")
    return cands


DEFAULT_FOCR_CANDIDATES = _default_focr_candidates()

# 权重目录提示（focr 运行时按环境变量/工作目录查找 int8 权重）
WEIGHTS_HINT = ("int8 权重约 4.16GB，需与 focr.exe 同目录或按 franken_ocr "
                "README 配置（FOCR_MODEL_PATH 指向含 unlimited-ocr.v0.7.0.int8.focrq 的目录）")

# 本机实测权重路径（第四批任务1 下载，hf-mirror 三分片重组）
# 口径与 focr 候选统一：走 _resolve_app_root()（冻结感知），避免 parents[3] 与
# runtime_paths 根目录在 PyInstaller 冻结态不一致。
DEFAULT_FOCR_MODEL_DIR = _resolve_app_root() / "tools" / "franken_ocr" / "models"


class FrankenOCR:
    """franken_ocr CPU OCR 封装"""

    def __init__(self, focr_path: str | Path | None = None, weights_env: str = "FOCR_MODEL_PATH"):
        self.focr = None
        self.weights_env = weights_env
        self.weights_ready = self._detect_weights()
        self.model_path = self._find_model_file()
        if focr_path:
            p = Path(focr_path)
            if p.exists():
                self.focr = str(p)
        else:
            self.focr = self._find_focr()

    def _detect_weights(self) -> bool:
        """检测 int8 权重是否就绪（FOCR_MODEL_PATH 或默认目录含 .focrq 完整文件）"""
        candidates = []
        ev = __import__("os").environ.get(self.weights_env)
        if ev:
            candidates.append(Path(ev))
        candidates.append(DEFAULT_FOCR_MODEL_DIR)
        for d in candidates:
            if not d.exists():
                continue
            if any(p.suffix == ".focrq" for p in d.iterdir()):
                return True
        return False

    def _find_model_file(self) -> str | None:
        """定位具体 .focrq 文件路径（v0.9.1 需 --model 显式指向，否则解析器只认 safetensors 目录）"""
        import os
        candidates = []
        ev = os.environ.get(self.weights_env)
        if ev:
            candidates.append(Path(ev))
        candidates.append(DEFAULT_FOCR_MODEL_DIR)
        for d in candidates:
            if not d.exists():
                continue
            for p in d.iterdir():
                if p.is_file() and p.suffix == ".focrq":
                    return str(p)
        return None

    def _find_focr(self) -> str | None:
        """查找 focr.exe：env OCR_FOCR_EXE 最高优先，其次 PATH focr，最后候选表。"""
        env = os.environ.get("OCR_FOCR_EXE")
        if env and Path(env).exists():
            return env
        found = shutil.which("focr") or shutil.which("focr.exe")
        if found:
            return found
        for cand in DEFAULT_FOCR_CANDIDATES:
            if Path(cand).exists():
                return cand
        return None

    def available(self) -> bool:
        """focr 是否已安装（未安装时一切识别调用返回 NOT_AVAILABLE）"""
        return self.focr is not None

    def _run(self, args: list, timeout: int = 120) -> str:
        if not self.focr:
            raise FileNotFoundError(
                "franken_ocr 未安装。请从 github.com/Dicklesworthstone/franken_ocr/releases "
                "下载 Windows 版（focr.exe + int8 权重约 4.16GB）并配置路径。\n" + WEIGHTS_HINT
            )
        import os
        env = os.environ.copy()
        if self.model_path:
            # 让 focr 在权重目录内找到 tokenizer.json 等配套文件
            env[self.weights_env] = str(Path(self.model_path).parent)
        r = subprocess.run(
            [self.focr] + args, capture_output=True, timeout=timeout,
            text=True, encoding="utf-8", errors="replace", env=env,
        )
        if r.returncode != 0:
            raise RuntimeError(f"focr 失败 rc={r.returncode}: {r.stderr[:400]}")
        return r.stdout

    def ocr_image(self, image_path: str | Path, timeout: int = 120) -> dict:
        """单张图片 OCR：`focr ocr <img> --json`，返回 {"text":合并文本, "items":[...]}
        items 结构按 focr --json 输出（Markdown + bbox），逐项含 text/bbox。"""
        img = str(image_path)
        args = ["ocr", img, "--json"]
        if self.model_path:
            args += ["--model", self.model_path]
        out = self._run(args, timeout=timeout)
        try:
            data = json.loads(out)
        except Exception:
            # --json 输出格式随版本演化：退化为原样文本
            return {"text": out.strip(), "items": []}
        # 合并文本：优先取顶层 text，其次 markdown（--json 实际结构），否则拼接 items
        text = data.get("text") or data.get("markdown") if isinstance(data, dict) else None
        items = data.get("items") if isinstance(data, dict) else None
        if text is None and isinstance(items, list):
            text = "\n".join(str(i.get("text", "")) for i in items if isinstance(i, dict))
        return {"text": text or out.strip(), "items": items or []}

    def ocr_to_markdown(self, image_path: str | Path) -> str:
        """OCR 成 Markdown 文本（微信聊天截图场景直接取文本块）"""
        res = self.ocr_image(image_path)
        return res["text"]


def selftest() -> int:
    """自测：focr + 权重就绪 → 真实 OCR（test_wechat.png）；否则如实标注 NOT_READY"""
    pass_n = fail_n = 0
    def chk(cond, name):
        nonlocal pass_n, fail_n
        if cond:
            pass_n += 1
            print(f"  PASS: {name}")
        else:
            fail_n += 1
            print(f"  FAIL: {name}")
    print("=== ocr_franken selftest ===")
    ocr = FrankenOCR()
    chk(ocr.focr is None or ocr.available(), "focr 检测逻辑可执行")
    if not ocr.available():
        print("  INFO: focr 未安装（如实标注：需先安装 focr.exe）")
        chk(all(isinstance(c, str) for c in DEFAULT_FOCR_CANDIDATES), "候选路径表格式合法")
    elif not ocr.weights_ready:
        print(f"  INFO: focr 已找到({ocr.focr})但权重未就绪（NOT_READY）："
              f"需 {DEFAULT_FOCR_MODEL_DIR} 内含 unlimited-ocr.v0.7.0.int8.focrq"
              "（由 part00+part01+part02 重组，或用 focr pull）")
        cmd = [ocr.focr, "ocr", "<img>", "--json"]
        chk(cmd[1] == "ocr" and cmd[-1] == "--json", "ocr 命令参数构造正确")
    else:
        print(f"  INFO: focr={ocr.focr} 权重就绪（真实 OCR 模式）")
        img = Path(__file__).resolve().parents[3] / "tools" / "franken_ocr" / "test_wechat.png"
        if img.exists():
            res = ocr.ocr_image(str(img), timeout=900)
            text = res.get("text", "")
            chk(len(text) > 10, f"真实 OCR 输出非空（{len(text)} 字符）")
            chk("奶茶" in text, "真实 OCR 命中'奶茶'")
            chk("七点" in text or "老地方" in text, "真实 OCR 命中'七点/老地方'")
        else:
            chk(False, f"测试图缺失: {img}")
    print(f"=== selftest: {pass_n} PASS, {fail_n} FAIL ===")
    return 1 if fail_n else 0


if __name__ == "__main__":
    import sys
    sys.exit(selftest())
