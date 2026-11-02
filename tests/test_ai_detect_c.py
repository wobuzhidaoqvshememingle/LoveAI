# -*- coding: utf-8 -*-
"""tests/test_ai_detect_c.py — ai_detect.c 存在性 + 可编译自测。

策略：
  1. 文件必须存在，且包含 detect_ai_probability 函数签名；
  2. 如果环境有 gcc / cl，尝试编译并跑 main() 自测；
  3. 没有编译器就 skip（不阻塞套件）。
"""
from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest

C_FILE = (
    Path(__file__).resolve().parents[1]
    / "services"
    / "loveai_gpt"
    / "c"
    / "chat_analysis"
    / "ai_detect.c"
)


class TestFileExists:
    def test_file_present(self):
        assert C_FILE.exists(), f"missing: {C_FILE}"

    def test_exports_detect_function(self):
        text = C_FILE.read_text(encoding="utf-8")
        # 兼容 const char* text 与 const char *text 两种写法
        assert (
            "double detect_ai_probability(const char *text)" in text
            or "double detect_ai_probability(const char* text)" in text
        )
        assert "#ifdef AI_DETECT_MAIN" in text

    def test_has_feature_comments(self):
        text = C_FILE.read_text(encoding="utf-8")
        for kw in ["句号", "口语", "连接词", "方差", "emoji"]:
            assert kw in text, f"missing feature keyword: {kw}"


def _find_compiler():
    for name in ("gcc", "cc", "clang", "cl"):
        path = shutil.which(name)
        if path:
            return name, path
    return None, None


@pytest.mark.skipif(
    _find_compiler()[0] is None,
    reason="C 编译链路未接入（无 gcc/clang/cl）",
)
class TestCompileRun:
    def test_compile_and_run(self, tmp_path: Path):
        cc_name, cc_path = _find_compiler()
        exe = tmp_path / "ai_detect_test.exe"
        defines = ["-DAI_DETECT_MAIN"]
        cmd = [cc_path, *defines, str(C_FILE), "-o", str(exe)]
        if cc_name == "cl":
            # MSVC 语法略不同，简化处理
            cmd = [cc_path, "/DAI_DETECT_MAIN", str(C_FILE), "/Fe:" + str(exe)]
        proc = subprocess.run(
            cmd, capture_output=True, text=True, timeout=30
        )
        assert proc.returncode == 0, (
            f"compile failed: {proc.stderr}\ncmd={cmd}"
        )
        run = subprocess.run(
            [str(exe)], capture_output=True, text=True, timeout=10
        )
        assert run.returncode == 0
        # 至少应该打印 4 行 sample
        assert "ai_prob=" in run.stdout
