# -*- coding: utf-8 -*-
"""RouteBackfill 单测：路径成败记录 + 优选高成功率/短路径 + 断档恢复。"""
import json
import os
import sys

_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

import pytest

from services.route_backfill import RouteBackfill


def test_record_and_prefer_best_success_rate(tmp_path):
    rb = RouteBackfill(tmp_path / "bf.json")
    # 长路径：3/4 成功
    for ok in (True, True, True, False):
        rb.record_path("写文案", ["小模型", "云端API", "人工兜底"], success=ok)
    # 短路径：1/2 成功
    for ok in (True, False):
        rb.record_path("写文案", ["云端API"], success=ok)

    pick = rb.preferred_path("写文案")
    assert pick == ["小模型", "云端API", "人工兜底"]  # 成功率 0.75 > 0.5


def test_tie_break_prefers_shorter_path(tmp_path):
    rb = RouteBackfill(tmp_path / "bf.json")
    rb.record_path("翻译", ["A", "B", "C"], success=True)
    rb.record_path("翻译", ["X"], success=True)  # 同样 1.0 成功，更短
    assert rb.preferred_path("翻译") == ["X"]


def test_unknown_task_type_returns_empty(tmp_path):
    rb = RouteBackfill(tmp_path / "bf.json")
    assert rb.preferred_path("从没见过的类型") == []


def test_persistence_after_restart(tmp_path):
    p = tmp_path / "bf.json"
    rb1 = RouteBackfill(p)
    rb1.record_path("画图", ["本地SD", "upscale"], success=True, score=0.8)
    rb1.record_path("画图", ["本地SD", "upscale"], success=False)

    rb2 = RouteBackfill(p)
    # 1 成功 / 2 次 = 0.5
    assert rb2.preferred_path("画图") == ["本地SD", "upscale"]
    data = json.loads(p.read_text(encoding="utf-8"))
    assert "画图" in data


def test_stats_exposes_success_rate_and_count(tmp_path):
    rb = RouteBackfill(tmp_path / "bf.json")
    rb.record_path("问答", ["RAG", "生成"], success=True)
    rb.record_path("问答", ["RAG", "生成"], success=True, score=0.9)
    rb.record_path("问答", ["纯大模型"], success=False)
    rows = rb.stats("问答")["问答"]
    by_path = {" -> ".join(r["path"]): r for r in rows}
    assert by_path["RAG -> 生成"]["count"] == 2
    assert by_path["RAG -> 生成"]["success_rate"] == 1.0
    assert by_path["纯大模型"]["success_rate"] == 0.0
    # 高成功率排前面
    assert rows[0]["success_rate"] == 1.0


def test_invalid_inputs_rejected(tmp_path):
    rb = RouteBackfill(tmp_path / "bf.json")
    with pytest.raises(ValueError):
        rb.record_path("", ["a"], success=True)
    with pytest.raises(ValueError):
        rb.record_path("t", [], success=True)


def test_no_temp_file_leftover(tmp_path):
    p = tmp_path / "nested" / "bf.json"
    rb = RouteBackfill(p)
    rb.record_path("t", ["a", "b"], success=True)
    leftovers = [f for f in os.listdir(p.parent) if f.startswith(p.name + ".")]
    assert leftovers == []
