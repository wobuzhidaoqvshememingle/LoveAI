# -*- coding: utf-8 -*-
"""tests/test_multi_factor_c.py — multi_factor.c 存在性 + 可编译自测。

策略同 test_ai_detect_c.py：
  1. 文件存在 + 函数签名；
  2. 有编译器就编译跑 main()；没有就 skip。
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
    / "rules"
    / "multi_factor.c"
)


class TestFileExists:
    def test_file_present(self):
        assert C_FILE.exists(), f"missing: {C_FILE}"

    def test_exports_compute_function(self):
        text = C_FILE.read_text(encoding="utf-8")
        assert (
            "double compute_multi_factor_score("
            in text
        )
        # 五参数
        assert "double affection" in text
        assert "double reply_speed_sec" in text
        assert "double mood" in text
        assert "double init_freq" in text
        assert "double consistency" in text

    def test_has_weights(self):
        text = C_FILE.read_text(encoding="utf-8")
        assert "W_AFFECTION" in text
        assert "W_REPLY_SPEED" in text
        assert "W_MOOD" in text
        assert "W_INIT_FREQ" in text
        assert "W_CONSISTENCY" in text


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
        exe = tmp_path / "multi_factor_test.exe"
        defines = ["-DMULTI_FACTOR_MAIN"]
        cmd = [cc_path, *defines, str(C_FILE), "-o", str(exe)]
        if cc_name == "cl":
            cmd = [cc_path, "/DMULTI_FACTOR_MAIN", str(C_FILE), "/Fe:" + str(exe)]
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
        # main 打印三档：甜蜜期 / 冷淡期 / 平稳期
        assert "甜蜜期" in run.stdout
        assert "冷淡期" in run.stdout
        # 甜蜜期应该 > 冷淡期
        lines = run.stdout.strip().splitlines()
        scores = {}
        for ln in lines:
            for k in ("甜蜜期", "冷淡期", "平稳期"):
                if ln.startswith(k):
                    scores[k] = float(ln.split(":")[1].strip())
        assert scores["甜蜜期"] > scores["冷淡期"]
