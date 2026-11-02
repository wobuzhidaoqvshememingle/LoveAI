# -*- coding: utf-8 -*-
"""P1#3 回归：记忆召回阈值不能等于没设。

背景（审查报告 P1#3）：MIN_SCORE=1 + 中文按单字切词 → 只要共享一个停用字
（我/今/上…）分数就是 1，噪声记忆全部注入 prompt；而真正相关但措辞不同的
记忆分数反而是 0。先按实测分数分布把阈值抬到 2（=至少双字或二元组命中）。
"""
from services.memory_recall import MemoryRecaller


Q = "帮我挑今晚约会餐厅"
STORE = {
    "user_profile": [
        # 与 query 共享 bigram「今晚」→ 单字 今/晚 + bigram 今晚 = 3 分，必须保留
        {"text": "他今晚有空，喜欢安静的环境", "tags": ["约会"], "keywords": []},
    ],
    "episodic": [
        # 只共享一个停用字「我」→ 1 分，纯噪声，必须丢弃
        "我妈妈生日快到了，准备礼物",
    ],
}


def test_noise_single_char_overlap_is_dropped():
    r = MemoryRecaller()
    result = r.recall(Q, STORE, k=5)
    texts = [it["text"] for it in result["episodic"]]
    assert "我妈妈生日快到了，准备礼物" not in texts, \
        f"仅共享一个停用字的噪声记忆被注入：{texts}"


def test_bigram_relevant_memory_is_kept():
    r = MemoryRecaller()
    result = r.recall(Q, STORE, k=5)
    texts = [it["text"] for it in result["user_profile"]]
    assert any("他今晚有空" in t for t in texts), \
        f"bigram 命中的相关记忆被误杀：{texts}"
