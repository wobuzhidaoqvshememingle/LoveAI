"""services/attribution_registry.py — 外部来源登记簿（B6）。

记录知识库 / 话术库每一条内容来自哪里：
  · 联网检索（web_search）
  · 用户反馈（user_feedback）
  · 内置语料（built_in）
  · 外部借鉴（external_borrow）
  · 其他（custom）

SQLite 持久化到 data/attribution_registry.db，支持按来源 / 标签查询与 JSONL 导出。
"""
from __future__ import annotations

import json
import logging
import sqlite3
import time
from pathlib import Path
from typing import Iterable

logger = logging.getLogger(__name__)

_PROJECT_ROOT = Path(__file__).resolve().parents[1]
_DEFAULT_DB = _PROJECT_ROOT / "data" / "attribution_registry.db"


class AttributionRegistry:
    """外部来源登记簿。

    Parameters
    ----------
    db_path:
        SQLite 文件路径，默认 data/attribution_registry.db。
    """

    VALID_ORIGINS = {
        "web_search",
        "user_feedback",
        "built_in",
        "external_borrow",
        "custom",
    }

    def __init__(self, db_path: str | Path | None = None) -> None:
        self.db_path = Path(db_path) if db_path else _DEFAULT_DB
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(str(self.db_path))
        self._conn.row_factory = sqlite3.Row
        self._init_schema()

    # ------------------------------------------------------------------ #
    def _init_schema(self) -> None:
        cur = self._conn.cursor()
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS attribution (
                id            INTEGER PRIMARY KEY AUTOINCREMENT,
                source        TEXT NOT NULL,
                content_hash  TEXT NOT NULL,
                origin        TEXT NOT NULL,
                tags          TEXT NOT NULL DEFAULT '[]',
                created_at    REAL NOT NULL
            )
            """
        )
        cur.execute(
            "CREATE INDEX IF NOT EXISTS idx_attr_origin ON attribution(origin)"
        )
        cur.execute(
            "CREATE INDEX IF NOT EXISTS idx_attr_hash ON attribution(content_hash)"
        )
        self._conn.commit()

    # ------------------------------------------------------------------ #
    def record(
        self,
        source: str,
        content_hash: str,
        origin: str,
        tags: list[str] | None = None,
    ) -> int:
        """登记一条来源记录，返回 row id。

        Parameters
        ----------
        source:
            来源描述（URL / 用户ID / 文件名 / 项目名等）。
        content_hash:
            内容哈希（sha1 / md5 等），用于去重与回溯。
        origin:
            来源类型，必须是 VALID_ORIGINS 之一。
        tags:
            标签列表，会以 JSON 数组字符串存储。
        """
        if origin not in self.VALID_ORIGINS:
            raise ValueError(
                f"unknown origin={origin!r}, allowed: {sorted(self.VALID_ORIGINS)}"
            )
        tags_json = json.dumps(list(tags or []), ensure_ascii=False)
        cur = self._conn.cursor()
        cur.execute(
            """
            INSERT INTO attribution (source, content_hash, origin, tags, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (source, content_hash, origin, tags_json, time.time()),
        )
        self._conn.commit()
        return int(cur.lastrowid)

    # ------------------------------------------------------------------ #
    def query_by_origin(self, origin: str) -> list[dict]:
        """按来源类型查全部记录。"""
        cur = self._conn.cursor()
        cur.execute(
            "SELECT * FROM attribution WHERE origin=? ORDER BY id DESC",
            (origin,),
        )
        return [dict(r) for r in cur.fetchall()]

    def query_by_tag(self, tag: str) -> list[dict]:
        """按标签查（tags JSON 数组里包含该 tag 的记录）。"""
        cur = self._conn.cursor()
        cur.execute("SELECT * FROM attribution ORDER BY id DESC")
        out: list[dict] = []
        for r in cur.fetchall():
            d = dict(r)
            try:
                tag_list = json.loads(d.get("tags") or "[]")
            except Exception:
                tag_list = []
            if tag in tag_list:
                out.append(d)
        return out

    def all_records(self) -> list[dict]:
        cur = self._conn.cursor()
        cur.execute("SELECT * FROM attribution ORDER BY id ASC")
        return [dict(r) for r in cur.fetchall()]

    # ------------------------------------------------------------------ #
    def export_jsonl(self, path: str | Path) -> int:
        """导出为 JSONL，返回写出条数。"""
        p = Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        rows = self.all_records()
        with p.open("w", encoding="utf-8") as f:
            for r in rows:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
        return len(rows)

    # ------------------------------------------------------------------ #
    def close(self) -> None:
        try:
            self._conn.close()
        except Exception:
            pass

    def __enter__(self) -> "AttributionRegistry":
        return self

    def __exit__(self, *exc) -> None:
        self.close()
