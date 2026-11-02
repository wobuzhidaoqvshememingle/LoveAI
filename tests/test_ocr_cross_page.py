"""
LoveAI v2.0 - OCR 跨页上下文融合模块单元测试
"""
import pytest

from services.ocr_cross_page import (
    extract_transition_signal,
    detect_page_break,
    merge_pages,
)


class TestExtractTransitionSignal:
    """测试衔接信号提取。"""

    # ---- 时间戳检测 ----
    def test_timestamp_bare_time(self):
        sig = extract_transition_signal("22:30\n晚上吃饭了吗")
        assert sig["has_timestamp"] is True
        assert "22:30" in sig["timestamp_text"]

    def test_timestamp_with_date_prefix(self):
        sig = extract_transition_signal("昨天 22:30 早点睡了")
        assert sig["has_timestamp"] is True
        assert "22:30" in sig["timestamp_text"]
        assert "昨天" in sig["timestamp_text"]

    def test_timestamp_weekday(self):
        sig = extract_transition_signal("周一 09:00 开会")
        assert sig["has_timestamp"] is True
        assert "09:00" in sig["timestamp_text"]

    def test_no_timestamp(self):
        sig = extract_transition_signal("今天天气不错啊")
        # 只有"今天"没有具体时分，不算时间戳
        # 但 _extract_timestamp 只认 HH:MM 或 X月X日
        # "今天天气不错"里没有 HH:MM，也没有 X月X日
        assert sig["has_timestamp"] is False

    # ---- 语气词开头检测 ----
    def test_starts_with_filler_en(self):
        sig = extract_transition_signal("嗯，好的，我知道了")
        assert sig["starts_with_filler"] is True

    def test_starts_with_filler_a(self):
        sig = extract_transition_signal("啊？你说什么")
        assert sig["starts_with_filler"] is True

    def test_not_starts_with_filler(self):
        sig = extract_transition_signal("明天我们去公园吧")
        assert sig["starts_with_filler"] is False

    # ---- 半截话结尾检测 ----
    def test_ends_incomplete_no_punct(self):
        sig = extract_transition_signal("我先睡")
        assert sig["ends_incomplete"] is True

    def test_ends_complete_with_punct(self):
        sig = extract_transition_signal("我先睡了。")
        assert sig["ends_incomplete"] is False

    def test_ends_complete_question(self):
        sig = extract_transition_signal("你吃饭了吗？")
        assert sig["ends_incomplete"] is False

    # ---- 回复标记检测 ----
    def test_has_reply_marker(self):
        sig = extract_transition_signal("回复 张三\n好的收到")
        assert sig["has_reply_marker"] is True

    def test_has_quote_marker(self):
        sig = extract_transition_signal("引用 李四的消息\n我同意")
        assert sig["has_reply_marker"] is True

    def test_no_reply_marker(self):
        sig = extract_transition_signal("今天天气真好")
        assert sig["has_reply_marker"] is False

    # ---- 首行/末行 ----
    def test_first_last_line(self):
        text = "第一行内容\n第二行\n第三行结尾"
        sig = extract_transition_signal(text)
        assert sig["first_line"] == "第一行内容"
        assert sig["last_line"] == "第三行结尾"

    # ---- 空文本 ----
    def test_empty_text(self):
        sig = extract_transition_signal("")
        assert sig["has_timestamp"] is False
        assert sig["first_line"] == ""
        assert sig["last_line"] == ""


class TestDetectPageBreak:
    """测试分页判定。"""

    # 场景1：第3页最后"我先睡了"（语义完整句），第4页开头"昨天 22:30 早上好"
    # → 新页（True）。日期词+时间戳加分超过半截话减分。
    def test_scenario1_new_day_timestamp(self):
        prev = "今天聊得挺开心\n我先睡了"
        curr = "昨天 22:30 早上好\n昨晚睡得好吗"
        assert detect_page_break(prev, curr) is True

    # 场景2：第3页最后"我先睡"（半截话），第4页开头"了啊"
    # → 拼接（False）。prev 结尾无标点 -2，curr 短行续写 +1，净 -1。
    def test_scenario2_incomplete_continuation(self):
        prev = "今天聊得挺开心\n我先睡"
        curr = "了啊，你也早点休息"
        assert detect_page_break(prev, curr) is False

    # 场景3：第3页完整，第4页开头"嗯，好的"
    # → 拼接（False，语气词开头 -1）。
    def test_scenario3_filler_starts_merge(self):
        prev = "明天我们去公园吧。\n就这么说定了。"
        curr = "嗯，好的，几点出发？"
        assert detect_page_break(prev, curr) is False

    # 场景4：第3页完整，第4页开头"周一 09:00"
    # → 新页（True，日期+时间戳 +4，新说话人 +1）。
    def test_scenario4_weekday_time_break(self):
        prev = "周末愉快。\n下周一见。"
        curr = "周一 09:00 项目会议"
        assert detect_page_break(prev, curr) is True

    # 场景5a：空页 → 保守判分页
    def test_scenario5a_empty_prev(self):
        assert detect_page_break("", "新内容") is True

    def test_scenario5b_empty_curr(self):
        assert detect_page_break("上一页内容。", "") is True

    def test_scenario5c_both_empty(self):
        assert detect_page_break("", "") is True

    # 额外：完整句 + 新句首（无语气词、无日期时间戳）→ 倾向分页 +1
    def test_complete_prev_new_sentence_break(self):
        prev = "我到公司了。"
        curr = "今天的会议几点开始"
        # prev 完整结尾 +1，curr 无特殊减分
        assert detect_page_break(prev, curr) is True

    # 额外：prev 半截话 + curr 续写助词开头 → 拼接
    def test_incomplete_continuation_particle(self):
        prev = "这个事情我觉得应"
        curr = "该可以这么处理"
        assert detect_page_break(prev, curr) is False


class TestMergePages:
    """测试多页融合。"""

    def test_merge_two_pages_should_join(self):
        """场景2的两页：半截话 + 续写 → 拼接，无分隔符。"""
        pages = [
            "今天聊得挺开心\n我先睡",
            "了啊，你也早点休息",
        ]
        result = merge_pages(pages)
        assert "---" not in result
        assert "我先睡" in result
        assert "了啊" in result

    def test_merge_three_pages_with_two_breaks(self):
        """三页中有两个分页边界。"""
        pages = [
            "今天中午吃什么？",
            "昨天 22:30 早点睡了",
            "周一 09:00 晨会",
        ]
        result = merge_pages(pages)
        # 两个分页边界 → 两处 "---"
        assert result.count("---") == 2

    def test_merge_single_page(self):
        """单页直接返回原文。"""
        pages = ["只有一页内容"]
        assert merge_pages(pages) == "只有一页内容"

    def test_merge_empty_list(self):
        """空列表返回空字符串。"""
        assert merge_pages([]) == ""

    def test_merge_all_empty_pages(self):
        """所有页都是空/空白。"""
        assert merge_pages(["", "   ", "\n"]) == ""

    def test_merge_skips_empty_middle_page(self):
        """中间空页应被跳过，不影响融合。"""
        pages = [
            "第一页内容。",
            "",
            "嗯，好的收到",
        ]
        result = merge_pages(pages)
        # 第一页完整，第二页是语气词开头 → 拼接（无 ---）
        assert "---" not in result

    def test_merge_mixed_break_and_join(self):
        """混合：第1→2拼接，第2→3分页。"""
        pages = [
            "我先睡",
            "了啊，晚安",
            "周一 09:00 上班",
        ]
        result = merge_pages(pages)
        # 1→2 拼接，2→3 分页 → 1 个 ---
        assert result.count("---") == 1
        # 拼接段在一起
        assert "我先睡" in result.split("---")[0]
        assert "了啊" in result.split("---")[0]
