# -*- coding: utf-8 -*-
"""
P0-3 端到端断言测试（二轮半修补锁）
=====================================

链路：导入聊天记录 → 自动建 persons → chat_messages 落库（带 person_id）
     → 记忆写入（long_term_memory 带 person_id）→ recall 按 person_id 隔离。

覆盖用例：
  TC1 导入即建 person：喂模拟微信导出文本（2 个联系人，每人 5~6 条消息），
      跑 ChatImporter.import_text，断言 persons 自动建行、chat_messages 每行
      person_id 非空且指向正确 person、direction 正确（我=sent / 对方=received）。
  TC2 记忆写入带 person_id：导入后用 MemoryService.ingest_chat_bulk 触发规则抽记忆，
      断言 long_term_memory 新行 person_id 与对应 chat_messages.person_id 一致，
      且记忆 content 能被 search_memories 召回。
  TC3 person_id 贯通 recall：用 person_id 召回，断言召回结果只含该 person_id 的行，
      不串到另一个人。
  TC4 幂等导入：同一份导出文本导两次，断言 persons 不重复建行、chat_messages 不重复插。

隔离保证：
  - 用 tmp_path 建临时 sqlite，绝不连生产 data/loveai.db；
  - 导入(ChatImporter) + 记忆抽取(MemoryService.ingest_chat_bulk) 均为纯规则实现，
    不发任何 LLM 请求、不读微信 IO，故无需 mock 外部调用（链路上本就没有）；
  - conftest.py 已全局禁外网。

注：生产方向字段约定为 sent(我方) / received(对方)，不是字面 in/out。
注：ChatImporter 的去重键为 (person_id, direction, content)，不写 wechat_msg_id（NULL）。
"""
from __future__ import annotations

import os
import sys

import pytest

_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from models.database import Database  # noqa: E402
from services.chat_importer import ChatImporter  # noqa: E402
from services.memory_service import MemoryService  # noqa: E402


# --- 模拟微信导出文本（"我:"=我方 / "她:","他:"=对方） ---
ALICE_TEXT = (
    "我: 在干嘛呢\n"
    "她: 我最喜欢吃火锅啦\n"
    "我: 那周末带你去\n"
    "她: 我们一起去那家新开的火锅店\n"
    "我: 好的就这么定\n"
    "她: 我觉得那家环境应该不错\n"
)

BOB_TEXT = (
    "我: 周末打球吗\n"
    "他: 我最喜欢打篮球了\n"
    "我: 那约体育馆\n"
    "他: 我们一起去体育馆打球\n"
    "我: 行\n"
    "他: 我觉得这个运动量刚好\n"
)

P_ALICE = "e2e_p03_alice"
P_BOB = "e2e_p03_bob"


@pytest.fixture()
def env(tmp_path):
    """临时 sqlite（tmp_path）+ 真实 ChatImporter / MemoryService。"""
    db = Database(str(tmp_path / "e2e_p03.db"))
    db.init_tables()
    importer = ChatImporter(db)
    mem = MemoryService(db, config=None, rag=None, signals=None)
    return db, importer, mem


# ---------------------------------------------------------------------- #
# TC1 导入即建 person
# ---------------------------------------------------------------------- #
def test_tc1_import_creates_person_and_tags_messages(env):
    db, importer, _mem = env

    result = importer.import_text(ALICE_TEXT, person_id=P_ALICE, person_nickname="Alice")
    assert result["inserted"] >= 5, f"应至少插入 5 条消息, 实际 {result}"

    # persons 表自动建了对应联系人
    person = db.fetch_one("SELECT * FROM persons WHERE id=:i", {"i": P_ALICE})
    assert person is not None, "导入后 persons 表应自动建出该联系人"
    assert person["nickname"] == "Alice"

    # chat_messages 每条记录 person_id 非空且指向正确 person
    rows = db.fetch_all(
        "SELECT * FROM chat_messages WHERE person_id=:i ORDER BY id", {"i": P_ALICE})
    assert len(rows) >= 5
    by_content = {}
    for row in rows:
        assert row["person_id"] == P_ALICE, "chat_messages.person_id 必须贯通到该 person"
        assert row["direction"] in ("sent", "received")
        by_content[row["content"]] = row["direction"]

    # direction 正确：我方行 = sent，对方行 = received
    assert by_content["在干嘛呢"] == "sent"
    assert by_content["那周末带你去"] == "sent"
    assert by_content["我最喜欢吃火锅啦"] == "received"
    assert by_content["我们一起去那家新开的火锅店"] == "received"


# ---------------------------------------------------------------------- #
# TC2 记忆写入带 person_id
# ---------------------------------------------------------------------- #
def test_tc2_memory_write_carries_person_id_and_recallable(env):
    db, importer, mem = env

    importer.import_text(ALICE_TEXT, person_id=P_ALICE, person_nickname="Alice")
    msgs = db.fetch_all(
        "SELECT * FROM chat_messages WHERE person_id=:i ORDER BY id", {"i": P_ALICE})

    # 触发记忆写入（导入后侧写抽取入口，纯规则不调 LLM）
    added = mem.ingest_chat_bulk(P_ALICE, msgs)
    assert added >= 1, "应从聊天记录抽出至少 1 条记忆"

    # long_term_memory 新行的 person_id 与 chat_messages.person_id 一致
    mem_rows = db.fetch_all(
        "SELECT * FROM long_term_memory WHERE person_id=:i", {"i": P_ALICE})
    assert len(mem_rows) >= 1
    for m in mem_rows:
        assert m["person_id"] == P_ALICE, "记忆行 person_id 必须与 chat_messages.person_id 贯通"

    # 记忆 content 能在后续 recall 里被召回
    hits = mem.search_memories(P_ALICE, "火锅")
    assert hits, "应能按关键词召回刚写入的记忆"
    assert any("火锅" in (h.get("content") or "") for h in hits)


# ---------------------------------------------------------------------- #
# TC3 person_id 贯通 recall（不串人）
# ---------------------------------------------------------------------- #
def test_tc3_recall_scoped_to_person(env):
    db, importer, mem = env

    importer.import_text(ALICE_TEXT, person_id=P_ALICE, person_nickname="Alice")
    importer.import_text(BOB_TEXT, person_id=P_BOB, person_nickname="Bob")

    mem.ingest_chat_bulk(
        P_ALICE, db.fetch_all("SELECT * FROM chat_messages WHERE person_id=:i", {"i": P_ALICE}))
    mem.ingest_chat_bulk(
        P_BOB, db.fetch_all("SELECT * FROM chat_messages WHERE person_id=:i", {"i": P_BOB}))

    # Bob 确实有一条含"篮球"的独立记忆（用于反证泄漏）
    bob_ball = db.fetch_one(
        "SELECT * FROM long_term_memory WHERE person_id=:p AND content LIKE :kw",
        {"p": P_BOB, "kw": "%篮球%"})
    assert bob_ball is not None, "前置：Bob 应有一条篮球记忆"

    # 用 Alice 的 person_id 召回：只来自 Alice，绝不含 Bob 的篮球内容
    alice_hits = mem.search_memories(P_ALICE, "火锅")
    assert alice_hits, "Alice 应召回火锅相关记忆"
    for h in alice_hits:
        assert h["person_id"] == P_ALICE, "召回结果串到了别的 person_id"
        assert "篮球" not in (h.get("content") or ""), "Alice 的召回串入了 Bob 的记忆"

    # DB 层反证：Alice 的活跃记忆里查不到 Bob 的篮球
    leaked = db.fetch_all(
        "SELECT * FROM long_term_memory WHERE person_id=:p AND content LIKE :kw",
        {"p": P_ALICE, "kw": "%篮球%"})
    assert leaked == [], "Alice 的记忆表里出现了 Bob 的篮球记忆（person_id 未隔离）"

    # 反向：Bob 召回篮球，不串 Alice 的火锅
    bob_hits = mem.search_memories(P_BOB, "篮球")
    assert bob_hits
    for h in bob_hits:
        assert h["person_id"] == P_BOB
        assert "火锅" not in (h.get("content") or "")


# ---------------------------------------------------------------------- #
# TC4 幂等导入
# ---------------------------------------------------------------------- #
def test_tc4_idempotent_import(env):
    db, importer, _mem = env

    importer.import_text(ALICE_TEXT, person_id=P_ALICE, person_nickname="Alice")
    persons_after_1 = db.fetch_one("SELECT COUNT(*) AS c FROM persons")["c"]
    msgs_after_1 = db.fetch_one(
        "SELECT COUNT(*) AS c FROM chat_messages WHERE person_id=:i", {"i": P_ALICE})["c"]
    assert msgs_after_1 >= 5

    # 同一份导出文本再导一次
    importer.import_text(ALICE_TEXT, person_id=P_ALICE, person_nickname="Alice")
    persons_after_2 = db.fetch_one("SELECT COUNT(*) AS c FROM persons")["c"]
    msgs_after_2 = db.fetch_one(
        "SELECT COUNT(*) AS c FROM chat_messages WHERE person_id=:i", {"i": P_ALICE})["c"]

    # 不建重复联系人
    assert persons_after_2 == persons_after_1, "重复导入在 persons 表建了重复联系人"
    # 不重复插入消息（ChatImporter 去重键 = person_id+direction+content）
    assert msgs_after_2 == msgs_after_1, "重复导入向 chat_messages 重复插了消息"
