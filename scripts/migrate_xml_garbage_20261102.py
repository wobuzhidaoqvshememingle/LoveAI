"""P0-4: 清洗 chat_messages.content 里的微信 XML 垃圾行。

策略：用正则宽松提取，不依赖严格 XML 解析（库里有不少被截断到 4000 字符的坏 XML）。
- 不动 schema、不 DELETE 行、不动 msg_type。
- 把 content 从原始 XML 替换为可读纯文本占位。
- 分批 5000 条 commit 一次。
"""
from __future__ import annotations

import os
import re
import sqlite3
import sys
import time
from pathlib import Path

DB = str(Path(__file__).resolve().parents[1] / "data" / "loveai.db")
BATCH = 5000

# 去掉 <?xml ...?> 声明（要完整匹配到 ?>）
_XML_DECL_RE = re.compile(r'^\s*<\?xml[^?]*\?>\s*', re.IGNORECASE | re.DOTALL)

# 提取 <title>...</title>，兼容 CDATA 和裸文本
_TITLE_RE = re.compile(r'<title>(?:<!\[CDATA\[(.*?)\]\]>|(.*?))</title>', re.DOTALL | re.IGNORECASE)
_DES_RE = re.compile(r'<des>(?:<!\[CDATA\[(.*?)\]\]>|(.*?))</des>', re.DOTALL | re.IGNORECASE)


def _extract_first(pattern: re.Pattern[str], text: str) -> str:
    m = pattern.search(text)
    if not m:
        return ""
    # 两个分组：CDATA 内容 或 裸文本
    raw = m.group(1) if m.group(1) is not None else (m.group(2) or "")
    return raw.strip()


def parse_xml_to_text(content: str) -> str:
    if not content:
        return "[消息]"
    s = _XML_DECL_RE.sub("", content, count=1).strip()
    if not s:
        return "[消息]"
    # 去掉外层 <msg> 包裹，定位内部第一个标签
    inner = s
    m = re.match(r'^<msg[^>]*>(.*)$', s, re.DOTALL | re.IGNORECASE)
    if m:
        inner = m.group(1).lstrip()

    # 按内部标签类型分发
    if re.match(r'^<img[\s/>]', inner, re.IGNORECASE):
        return "[图片]"
    if re.match(r'^<emoji[\s/>]', inner, re.IGNORECASE):
        return "[表情]"
    if re.match(r'^<voicemsg[\s/>]', inner, re.IGNORECASE):
        return "[语音]"
    if re.match(r'^<videomsg[\s/>]', inner, re.IGNORECASE):
        return "[视频]"
    if re.match(r'^<appmsg[\s/>]', inner, re.IGNORECASE):
        title = _extract_first(_TITLE_RE, inner)
        des = _extract_first(_DES_RE, inner)
        # 清理 des 里的换行压缩
        if title and des:
            return f"[分享] {title}\n{des}"
        if title:
            return f"[分享] {title}"
        if des:
            return f"[分享] {des}"
        return "[分享]"
    # 其他未知
    return "[消息]"


def count_garbage(cur: sqlite3.Cursor) -> int:
    cur.execute(
        "SELECT COUNT(*) FROM chat_messages "
        "WHERE content LIKE '<msg>%' OR content LIKE '<?xml version=%'"
    )
    return cur.fetchone()[0]


def main() -> int:
    if not os.path.exists(DB):
        print(f"DB_NOT_FOUND: {DB}", file=sys.stderr)
        return 2

    conn = sqlite3.connect(DB)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=OFF")
    cur = conn.cursor()

    total = cur.execute("SELECT COUNT(*) FROM chat_messages").fetchone()[0]
    before = count_garbage(cur)
    size_before = os.path.getsize(DB) / 1024 / 1024
    print(f"[before] total={total} xml_garbage={before} db_size_mb={size_before:.2f}", flush=True)

    last_id = 0
    updated = 0
    fallback = 0
    t0 = time.time()
    while True:
        cur.execute(
            "SELECT id, content FROM chat_messages "
            "WHERE (content LIKE '<msg>%' OR content LIKE '<?xml version=%') "
            "AND id > ? ORDER BY id LIMIT ?",
            (last_id, BATCH),
        )
        rows = cur.fetchall()
        if not rows:
            break
        batch_updates: list[tuple[str, int]] = []
        for rid, content in rows:
            new_text = parse_xml_to_text(content or "")
            if new_text == "[消息]":
                fallback += 1
            batch_updates.append((new_text, rid))
            last_id = rid
        cur.executemany(
            "UPDATE chat_messages SET content = ? WHERE id = ?",
            batch_updates,
        )
        conn.commit()
        updated += len(rows)
        if updated % (BATCH * 10) == 0 or updated >= before:
            elapsed = time.time() - t0
            rate = updated / elapsed if elapsed > 0 else 0
            print(
                f"  progress: updated={updated}/{before} "
                f"fallback=[消息]={fallback} rate={rate:.0f}/s",
                flush=True,
            )

    after = count_garbage(cur)
    size_mid = os.path.getsize(DB) / 1024 / 1024
    print(
        f"[after-migrate] xml_garbage={after} updated={updated} "
        f"fallback=[消息]={fallback} db_size_mb={size_mid:.2f}",
        flush=True,
    )
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
