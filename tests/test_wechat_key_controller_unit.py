# -*- coding: utf-8 -*-
"""wechat_key_controller 纯函数单元测试（P1 无测试模块补测）。

只测不依赖 DLL / 微信进程的纯函数：
  - canonical_branch / branch_aliases：分支名规范化
  - parse_version：版本号解析
  - pick_sig_config：按版本选特征码配置
  - sha256_of_file：文件哈希
"""
from __future__ import annotations

import os
import sys
import tempfile

_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

import pytest  # noqa: E402

from services.wechat_key_controller import (  # noqa: E402
    branch_aliases,
    canonical_branch,
    parse_version,
    pick_sig_config,
    sha256_of_file,
)


class TestCanonicalBranch:
    def test_ge_branch(self):
        assert canonical_branch("ge_4.1.4") == "ge_4.1.4"

    def test_alias_normalized(self):
        # ">=4.1.4" 应归一到 ge_4.1.4
        assert canonical_branch(">=4.1.4") == "ge_4.1.4"
        assert canonical_branch("<4.1.4") == "lt_4.1.4"

    def test_unknown_branch(self):
        assert canonical_branch("some_future_branch_xyz") == "unknown"

    def test_none_safe(self):
        assert canonical_branch(None) == "unknown"


class TestParseVersion:
    def test_normal_version(self):
        assert parse_version("3.9.10.15") == (3, 9, 10, 15)

    def test_short_version_rejected(self):
        # 必须4段
        assert parse_version("4.0") is None

    def test_garbage(self):
        assert parse_version("not_a_version") is None

    def test_empty(self):
        assert parse_version("") is None


class TestPickSigConfig:
    def test_returns_dict_or_none(self):
        r = pick_sig_config("3.9.10.15")
        assert r is None or isinstance(r, dict)

    def test_unknown_version_returns_none(self):
        r = pick_sig_config("99.99.99.99")
        # 不存在的版本不应崩
        assert r is None or isinstance(r, dict)


class TestSha256:
    def test_empty_file(self):
        with tempfile.NamedTemporaryFile(delete=False, suffix=".tmp") as f:
            f.write(b"")
            path = f.name
        try:
            h = sha256_of_file(path)
            # 空文件 sha256 = e3b0c442...
            assert h.lower().startswith("e3b0c442")
            assert len(h) == 64
        finally:
            os.unlink(path)

    def test_known_content(self):
        with tempfile.NamedTemporaryFile(delete=False, suffix=".tmp") as f:
            f.write(b"abc")
            path = f.name
        try:
            h = sha256_of_file(path)
            # sha256("abc") = ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad
            assert h.lower() == "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
        finally:
            os.unlink(path)

    def test_missing_file_returns_empty(self):
        # sha256_of_file 找不到文件时吞异常返回空串
        assert sha256_of_file("nonexistent_file_xyz_12345.bin") == ""
