# -*- coding: utf-8 -*-
"""ErrorTranslator 单测：粗分类 + 四件套翻译。纯离线 mock 异常。"""
import errno
import os
import sys

_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

from services.error_translator import (
    CLASS_AUTH, CLASS_DECODE, CLASS_EMPTY, CLASS_NETWORK, CLASS_NOT_FOUND,
    CLASS_RATE_LIMIT, CLASS_TIMEOUT, CLASS_UNKNOWN, ErrorTranslator,
)


def _keys(d):
    assert set(d) >= {"short_reason", "likely_cause", "suggested_next_step", "retryable"}
    return d


def test_timeout_is_retryable():
    t = ErrorTranslator()
    out = _keys(t.translate(TimeoutError("read timed out"), context="拉模型"))
    assert out["retryable"] is True
    assert "拉模型" in out["short_reason"]
    assert t.classify(TimeoutError()) == CLASS_TIMEOUT


def test_connection_refused_classified_as_network():
    t = ErrorTranslator()
    exc = ConnectionRefusedError("Connection refused by peer")
    out = _keys(t.translate(exc))
    assert out["retryable"] is True
    assert out["classification"] == CLASS_NETWORK
    assert t.classify(exc) == CLASS_NETWORK


def test_auth_401_not_retryable():
    t = ErrorTranslator()
    out = _keys(t.translate(Exception("401 invalid api key")))
    assert out["retryable"] is False
    assert t.classify(Exception("401 invalid api key")) == CLASS_AUTH


def test_rate_limit_retryable_with_backoff():
    t = ErrorTranslator()
    out = _keys(t.translate(Exception("HTTP 429 Too Many Requests")))
    assert out["retryable"] is True
    assert t.classify(Exception("rate limit exceeded")) == CLASS_RATE_LIMIT


def test_file_not_found():
    t = ErrorTranslator()
    exc = FileNotFoundError(errno.ENOENT, "No such file or directory", "weights.bin")
    out = _keys(t.translate(exc))
    assert out["classification"] == CLASS_NOT_FOUND
    assert out["retryable"] is False
    assert t.classify(exc) == CLASS_NOT_FOUND


def test_unicode_decode_error():
    t = ErrorTranslator()
    exc = UnicodeDecodeError("utf-8", b"\xff\xfe", 0, 1, "invalid start byte")
    out = _keys(t.translate(exc))
    assert out["classification"] == CLASS_DECODE
    assert out["retryable"] is False


def test_empty_result():
    t = ErrorTranslator()
    out = _keys(t.translate(RuntimeError("query returned no rows")))
    assert out["classification"] == CLASS_EMPTY
    assert out["retryable"] is False


def test_unknown_exception_is_honest_not_retried():
    t = ErrorTranslator()
    out = _keys(t.translate(RuntimeError("something totally weird happened")))
    assert out["classification"] == CLASS_UNKNOWN
    assert out["retryable"] is False
    assert "未识别" in out["short_reason"]


def test_no_raw_traceback_piled_into_fields():
    # short_reason / cause / step 必须是人话，不能把整段 traceback 塞进去
    import traceback
    try:
        raise RuntimeError("deep nested failure detail " * 50)
    except RuntimeError as exc:
        t = ErrorTranslator()
        out = t.translate(exc)
        joined = out["short_reason"] + out["likely_cause"] + out["suggested_next_step"]
        assert "Traceback (most recent call last)" not in joined
        # 字段长度受控
        assert len(out["likely_cause"]) < 400
