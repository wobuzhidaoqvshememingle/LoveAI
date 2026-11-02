# -*- coding: utf-8 -*-
"""tests/test_onboarding.py — OnboardingWizard + is_first_run/complete_onboarding 单元测试。

覆盖：
  1. is_first_run 默认 True（无标记文件）
  2. complete_onboarding 写标记后 is_first_run 变 False
  3. OnboardingWizard 实例化 + 6 页 QStackedWidget
  4. 翻页逻辑（prev/next/go_to 边界）
  5. _on_done 触发 complete_onboarding
"""
from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

# offscreen Qt（无显示器也能跑）
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

PySide6 = pytest.importorskip("PySide6")
from PySide6.QtWidgets import QApplication, QStackedWidget  # noqa: E402

from app.widgets.onboarding import (  # noqa: E402
    OnboardingWizard,
    complete_onboarding,
    is_first_run,
)


@pytest.fixture(scope="module")
def qapp():
    app = QApplication.instance() or QApplication([])
    yield app


@pytest.fixture()
def marker_path(tmp_path: Path) -> Path:
    return tmp_path / "data" / "onboarding_done.json"


class TestStateAPI:
    def test_first_run_true_when_no_marker(self, marker_path: Path):
        if marker_path.exists():
            marker_path.unlink()
        assert is_first_run(marker_path) is True

    def test_complete_writes_marker(self, marker_path: Path):
        result = complete_onboarding(marker_path)
        assert result["ok"] is True
        assert marker_path.exists()
        data = json.loads(marker_path.read_text(encoding="utf-8"))
        assert data["done"] is True

    def test_first_run_false_after_complete(self, marker_path: Path):
        complete_onboarding(marker_path)
        assert is_first_run(marker_path) is False

    def test_corrupt_marker_treated_as_first_run(self, marker_path: Path):
        marker_path.parent.mkdir(parents=True, exist_ok=True)
        marker_path.write_text("{not json", encoding="utf-8")
        assert is_first_run(marker_path) is True


class TestWizard:
    def test_instantiate(self, qapp):
        wiz = OnboardingWizard()
        assert wiz is not None
        assert isinstance(wiz.stack, QStackedWidget)

    def test_has_6_pages(self, qapp):
        wiz = OnboardingWizard()
        assert wiz.stack.count() == 6
        assert wiz.PAGE_COUNT == 6

    def test_start_on_page_zero(self, qapp):
        wiz = OnboardingWizard()
        assert wiz.current_index() == 0

    def test_go_next_advances(self, qapp):
        wiz = OnboardingWizard()
        wiz.go_to(0)
        wiz._go_next()
        assert wiz.current_index() == 1

    def test_go_prev_blocked_at_first(self, qapp):
        wiz = OnboardingWizard()
        wiz.go_to(0)
        wiz._go_prev()
        assert wiz.current_index() == 0

    def test_go_to_clamps(self, qapp):
        wiz = OnboardingWizard()
        wiz.go_to(99)
        assert wiz.current_index() == 5
        wiz.go_to(-10)
        assert wiz.current_index() == 0

    def test_last_page_shows_done_button(self, qapp):
        wiz = OnboardingWizard()
        wiz.go_to(5)
        assert wiz._btn_done.isVisible() is True or wiz._btn_done.isEnabled()
        assert wiz._btn_next.isVisible() is False

    def test_on_done_calls_complete(self, qapp, tmp_path: Path, monkeypatch):
        # 把 complete_onboarding 指向临时路径
        from app.widgets import onboarding as ob_module

        marker = tmp_path / "done.json"
        monkeypatch.setattr(ob_module, "_MARKER_PATH", marker)
        wiz = OnboardingWizard()
        wiz.go_to(5)
        wiz._on_done()
        assert marker.exists()
        data = json.loads(marker.read_text(encoding="utf-8"))
        assert data["done"] is True
