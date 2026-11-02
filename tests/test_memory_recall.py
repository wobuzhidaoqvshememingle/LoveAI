# -*- coding: utf-8 -*-
"""MemoryRecaller 单元测试：分桶召回、相关性自检、KV-cache 友好渲染。"""
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from services.memory_recall import BUCKETS, MemoryRecaller


def _recaller():
    return MemoryRecaller()


def test_empty_store_returns_all_five_buckets():
    r = _recaller()
    result = r.recall("今晚吃什么", {})
    assert set(result.keys()) == set(BUCKETS)
    for bucket in BUCKETS:
        assert result[bucket] == []


def test_irrelevant_entries_are_filtered_out():
    r = _recaller()
    store = {
        "user_profile": [
            {"text": "用户讨厌吃香菜，过敏", "tags": ["饮食禁忌"]},
            {"text": "用户喜欢爬山", "tags": ["运动"]},
        ],
    }
    result = r.recall("帮我点外卖，不要放香菜", store)
    texts = [item["text"] for item in result["user_profile"]]
    assert any("香菜" in t for t in texts)
    assert not any("爬山" in t for t in texts)


def test_bucket_routing_and_chinese_bigram_match():
    r = _recaller()
    store = {
        "episodic": [
            "上次约会去西餐厅，用户觉得氛围很好",
            "上周加班到很晚，心情很差",
        ],
        "semantic": [
            "西餐厅约会适合提前预约靠窗座位",
        ],
    }
    result = r.recall("安排一次约会餐厅", store)
    epi_texts = [i["text"] for i in result["episodic"]]
    sem_texts = [i["text"] for i in result["semantic"]]
    assert any("西餐厅" in t for t in epi_texts)
    assert any("约会" in t for t in sem_texts)
    # 加班与餐厅任务无关，应被相关性自检剔除
    assert not any("加班" in t for t in epi_texts)


def test_k_truncates_per_bucket():
    r = _recaller()
    store = {"episodic": [f"约会餐厅记录第{i}次" for i in range(7)]}
    result = r.recall("约会餐厅", store, k=3)
    assert len(result["episodic"]) == 3


def test_tags_outweight_plain_text():
    r = _recaller()
    store = {
        "procedural": [
            {"text": "一段不含关键词的长文本", "tags": ["餐厅预订流程"]},
            {"text": "餐厅", "tags": []},
        ],
    }
    result = r.recall("餐厅预订", store)
    items = result["procedural"]
    assert items[0]["text"].startswith("一段不含关键词")
    assert items[0]["score"] > items[1]["score"]


def test_render_block_fixed_prefix_and_order():
    r = _recaller()
    store = {"user_profile": [{"text": "用户讨厌香菜"}], "episodic": ["上次约会很开心"]}
    block = r.render_prompt_block(r.recall("香菜 约会", store))
    # 固定抬头逐字节一致
    assert block.startswith("# 记忆召回\n以下为与当前任务相关的历史记忆，按固定类别顺序排列：")
    # 小节顺序固定
    order = [block.index(t) for t in (
        "## 用户画像（偏好/禁忌）",
        "## 情景事件",
        "## 抽象知识",
        "## 流程技能",
        "## 长任务状态",
    )]
    assert order == sorted(order)


def test_render_block_kv_cache_stable_header():
    """命中与否，固定抬头字节不变（KV-cache 友好）。"""
    r = _recaller()
    empty_block = r.render_prompt_block({b: [] for b in BUCKETS})
    hit_block = r.render_prompt_block({"episodic": [{"text": "某次约会"}]})
    fixed_prefix = "# 记忆召回\n以下为与当前任务相关的历史记忆，按固定类别顺序排列："
    assert empty_block.startswith(fixed_prefix)
    assert hit_block.startswith(fixed_prefix)


def test_flat_entries_shape_supported():
    r = _recaller()
    store = {"entries": [
        {"text": "用户怕狗", "bucket": "user_profile", "tags": []},
        {"text": "无关内容", "bucket": "semantic"},
    ]}
    result = r.recall("路上遇到狗怎么办", store)
    assert any("怕狗" in i["text"] for i in result["user_profile"])
