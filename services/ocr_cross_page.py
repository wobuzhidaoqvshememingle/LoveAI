"""
LoveAI v2.0 - OCR 跨页上下文融合模块（轻量版 SR-SWA）

借鉴百度 Unlimited OCR 2 的 SR-SWA（稀疏参考滑动窗口注意力）思路，
在自研 OCR 链路上加一层规则版"跨页上下文融合"：
  - 每页 OCR 完后提取开头/结尾的衔接信号（时间戳、语气词、回复标记、句子完整性）
  - 加权判断相邻两页是"分页边界"还是"连续对话"
  - 连续对话则拼接，分页则用分隔符保留边界

纯 Python 标准库实现，无外部依赖。
不修改 services/ocr_service.py，由上层在多页 OCR 结果上调用本模块即可。
"""
from __future__ import annotations

import logging
import re
from typing import List

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# 常量与正则
# ---------------------------------------------------------------------------

# 句末标点（完整句）
_TERMINAL_PUNCT = frozenset("。！？!?…")

# 语气词（开头）
_FILLERS = (
    "嗯", "嗯嗯", "嗯嗯嗯",
    "啊", "啊啊",
    "哦", "哦哦",
    "哈", "哈哈", "哈哈哈",
    "呵", "呵呵",
    "唉", "唉呀", "哎呀",
    "好的", "好吧", "好呀", "好嘞",
    "行", "行吧", "可以", "收到",
    "喂", "嗨", "诶",
)

# 回复/引用标记
_REPLY_MARKERS = ("回复", "引用", "回复了", "引用了")

# 日期词（开头即视为新页信号）
_DATE_WORDS = (
    "昨天", "今天", "明天", "前天", "后天", "大前天", "大后天",
    "上午", "下午", "晚上", "凌晨", "中午", "早上", "早晨", "傍晚",
    "周一", "周二", "周三", "周四", "周五", "周六", "周日", "星期天",
    "星期一", "星期二", "星期三", "星期四", "星期五", "星期六", "星期日",
)

# 单独 HH:MM（含中文冒号）
_BARE_TIME_RE = re.compile(r"\d{1,2}[:：]\d{2}")

# "X月X日" 日期
_MONTH_DAY_RE = re.compile(r"\d{1,2}月\d{1,2}[日号]?")

# 连续语气/助词（出现在 curr 开头时倾向于"接着上一页"）
_CONTINUATION_HEADS = frozenset(
    "了的着过也就还又都和与但而或并才只却再更很太最就都还又也"
)

# 分隔符
_PAGE_SEPARATOR = "\n\n---\n\n"


# ---------------------------------------------------------------------------
# 内部工具
# ---------------------------------------------------------------------------

def _nonempty_lines(text: str) -> List[str]:
    """返回去除首尾空白后的非空行列表。"""
    return [ln.strip() for ln in text.split("\n") if ln.strip()]


def _first_line(text: str) -> str:
    lines = _nonempty_lines(text)
    return lines[0] if lines else ""


def _last_line(text: str) -> str:
    lines = _nonempty_lines(text)
    return lines[-1] if lines else ""


def _ends_with_terminal(line: str) -> bool:
    """行末是否以完整句标点结尾。"""
    if not line:
        return False
    return line[-1] in _TERMINAL_PUNCT


def _starts_with_filler(line: str) -> bool:
    """行是否以语气词开头（匹配最长前缀）。"""
    if not line:
        return False
    # 按长度降序匹配，避免"嗯"先于"嗯嗯"命中
    for f in sorted(_FILLERS, key=len, reverse=True):
        if line.startswith(f):
            return True
    return False


def _starts_with_date_word(line: str) -> bool:
    """行是否以日期词开头。"""
    if not line:
        return False
    for w in _DATE_WORDS:
        if line.startswith(w):
            return True
    return False


def _extract_timestamp(line: str) -> str:
    """从一行里提取第一个时间戳原文（含可选日期前缀）。无则返回空串。"""
    if not line:
        return ""
    # 先找 HH:MM
    m = _BARE_TIME_RE.search(line)
    if not m:
        # 再找 X月X日
        m2 = _MONTH_DAY_RE.search(line)
        if m2:
            return m2.group(0)
        return ""
    # 向前回溯最多 12 个字符找日期前缀
    start = m.start()
    prefix = line[:start].rstrip()
    date_hit = ""
    for w in sorted(_DATE_WORDS, key=len, reverse=True):
        if prefix.endswith(w):
            date_hit = w
            break
    if not date_hit:
        m3 = _MONTH_DAY_RE.search(prefix)
        if m3:
            date_hit = m3.group(0)
    time_part = m.group(0)
    if date_hit:
        return f"{date_hit} {time_part}".strip()
    return time_part


# ---------------------------------------------------------------------------
# 公开 API
# ---------------------------------------------------------------------------

def extract_transition_signal(text: str) -> dict:
    """提取一段文本的衔接信号。

    :param text: 单页 OCR 文本
    :return: 信号字典
    """
    if not text or not text.strip():
        return {
            "has_timestamp": False,
            "timestamp_text": "",
            "starts_with_filler": False,
            "ends_incomplete": True,
            "has_reply_marker": False,
            "first_line": "",
            "last_line": "",
        }

    first = _first_line(text)
    last = _last_line(text)

    ts_text = _extract_timestamp(first)
    has_ts = bool(ts_text)

    starts_filler = _starts_with_filler(first)
    ends_incomplete = not _ends_with_terminal(last)

    has_reply = any(m in text for m in _REPLY_MARKERS)

    return {
        "has_timestamp": has_ts,
        "timestamp_text": ts_text,
        "starts_with_filler": starts_filler,
        "ends_incomplete": ends_incomplete,
        "has_reply_marker": has_reply,
        "first_line": first,
        "last_line": last,
    }


def detect_page_break(prev_page: str, curr_page: str) -> bool:
    """判断 curr_page 是不是新的一页（而非接着 prev_page）。

    :param prev_page: 上一页 OCR 文本
    :param curr_page: 当前页 OCR 文本
    :return: True = 分页边界（不拼接）；False = 接着上一页（拼接）
    """
    prev_first = _first_line(prev_page)
    prev_last = _last_line(prev_page)
    curr_first = _first_line(curr_page)

    # 边界：任一页为空 → 视为分页（保守，不强行拼接）
    if not prev_first or not curr_first:
        logger.debug("detect_page_break: 存在空页，保守判分页")
        return True

    score = 0

    # ---- 加分（倾向分页） ----
    # curr 开头含时间戳 → +2
    if _extract_timestamp(curr_first):
        score += 2

    # curr 开头是日期词 → +2
    if _starts_with_date_word(curr_first):
        score += 2

    # curr 第一行很短（<10字）且以单字/表情开头 → +1
    if len(curr_first) < 10 and (len(curr_first) == 1 or curr_first[0] in _CONTINUATION_HEADS or not curr_first[0].isalnum()):
        # 仅当不是语气词开头时加分（语气词开头走 -1 规则）
        if not _starts_with_filler(curr_first):
            score += 1

    # prev 结尾完整 且 curr 开头不是语气词/不是连续助词 → 新说话人 +1
    if _ends_with_terminal(prev_last) and not _starts_with_filler(curr_first):
        # curr 开头不是"了/的/就…"这类续写助词时，认为是新句
        if curr_first[0] not in _CONTINUATION_HEADS:
            score += 1

    # ---- 减分（倾向拼接） ----
    # prev 结尾是半截话（无标点）→ -2
    if not _ends_with_terminal(prev_last):
        score -= 2

    # curr 开头是语气词 → -1
    if _starts_with_filler(curr_first):
        score -= 1

    logger.debug(
        f"detect_page_break score={score} | prev_last={prev_last!r} | curr_first={curr_first!r}"
    )

    # 阈值：score >= 1 → 分页
    return score >= 1


def merge_pages(pages: List[str]) -> str:
    """把多页 OCR 结果融合成连续对话。

    :param pages: [page1_text, page2_text, ...]
    :return: 融合后的完整对话文本（分页处用 \\n\\n---\\n\\n 分隔）
    """
    if not pages:
        return ""

    # 过滤空页
    cleaned: List[str] = []
    for p in pages:
        if p is None:
            continue
        s = str(p).strip()
        if s:
            cleaned.append(s)

    if not cleaned:
        return ""
    if len(cleaned) == 1:
        return cleaned[0]

    merged = cleaned[0]
    for i in range(1, len(cleaned)):
        prev = merged
        curr = cleaned[i]
        is_break = detect_page_break(prev, curr)
        if is_break:
            merged = f"{merged}{_PAGE_SEPARATOR}{curr}"
            logger.debug(f"merge_pages: 第{i}页判为分页边界")
        else:
            merged = f"{merged}\n{curr}"
            logger.debug(f"merge_pages: 第{i}页拼接至上一页")

    return merged


__all__ = [
    "extract_transition_signal",
    "detect_page_break",
    "merge_pages",
]
