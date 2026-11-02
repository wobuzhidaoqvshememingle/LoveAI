# -*- coding: utf-8 -*-
"""tests/test_attribution_registry.py — AttributionRegistry 单元测试。

覆盖：
  1. record 写入 + row id
  2. query_by_origin
  3. query_by_tag
  4. export_jsonl
  5. 非法 origin 抛 ValueError
  6. SQLite 持久化（重新打开后数据还在）
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from services.attribution_registry import AttributionRegistry


@pytest.fixture()
def db_path(tmp_path: Path) -> Path:
    return tmp_path / "attr.db"


@pytest.fixture()
def reg(db_path: Path):
    r = AttributionRegistry(db_path)
    yield r
    r.close()


class TestRecord:
    def test_record_returns_int_id(self, reg: AttributionRegistry):
        rid = reg.record(
            source="https://example.com/a",
            content_hash="abc123",
            origin="web_search",
            tags=["love", "advice"],
        )
        assert isinstance(rid, int)
        assert rid > 0

    def test_record_rejects_bad_origin(self, reg: AttributionRegistry):
        with pytest.raises(ValueError):
            reg.record(
                source="x",
                content_hash="y",
                origin="not_a_known_origin",
            )

    def test_record_default_tags_empty(self, reg: AttributionRegistry):
        rid = reg.record("src", "hash1", "built_in")
        rows = reg.query_by_origin("built_in")
        assert len(rows) == 1
        assert rows[0]["id"] == rid


class TestQuery:
    def test_query_by_origin(self, reg: AttributionRegistry):
        reg.record("src1", "h1", "web_search", ["t1"])
        reg.record("src2", "h2", "user_feedback", ["t2"])
        reg.record("src3", "h3", "web_search", ["t3"])

        rows = reg.query_by_origin("web_search")
        assert len(rows) == 2
        hashes = {r["content_hash"] for r in rows}
        assert hashes == {"h1", "h3"}

    def test_query_by_tag(self, reg: AttributionRegistry):
        reg.record("s1", "h1", "built_in", ["intro", "basic"])
        reg.record("s2", "h2", "external_borrow", ["intro"])
        reg.record("s3", "h3", "user_feedback", ["other"])

        rows = reg.query_by_tag("intro")
        assert len(rows) == 2
        hashes = {r["content_hash"] for r in rows}
        assert hashes == {"h1", "h2"}

    def test_query_by_tag_no_match(self, reg: AttributionRegistry):
        reg.record("s1", "h1", "built_in", ["a"])
        assert reg.query_by_tag("nope") == []


class TestExport:
    def test_export_jsonl(self, reg: AttributionRegistry, tmp_path: Path):
        reg.record("s1", "h1", "web_search", ["x"])
        reg.record("s2", "h2", "built_in", ["y"])

        out = tmp_path / "out.jsonl"
        n = reg.export_jsonl(out)
        assert n == 2
        assert out.exists()
        lines = out.read_text(encoding="utf-8").strip().splitlines()
        assert len(lines) == 2
        for line in lines:
            obj = json.loads(line)
            assert "content_hash" in obj
            assert "origin" in obj


class TestPersistence:
    def test_reopen_keeps_data(self, db_path: Path):
        r1 = AttributionRegistry(db_path)
        r1.record("s1", "h1", "web_search", ["x"])
        r1.close()

        r2 = AttributionRegistry(db_path)
        rows = r2.query_by_origin("web_search")
        assert len(rows) == 1
        assert rows[0]["content_hash"] == "h1"
        r2.close()
