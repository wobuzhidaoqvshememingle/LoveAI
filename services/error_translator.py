# -*- coding: utf-8 -*-
"""错误信息转译器（ErrorTranslator）。

背景：``fault_router`` 只做故障分级，把原始 traceback 原样堆给调用方。模型/人
看到一长串栈帧没法直接行动。本模块把异常提炼成四件套：

``{short_reason, likely_cause, suggested_next_step, retryable}`` ——
"为什么失败 + 下一步怎么办"，而不是把 traceback 甩回去。

内置常见模式：网络超时 / 连接失败 -> 重试或换通道；鉴权失败 -> 查 key；
限流 -> 退避；文件不存在 -> 查路径；解码错误 -> 编码问题；空结果 -> 数据源问题。
纯标准库，不碰 openai/requests，模式匹配基于异常类型 + 错误文本。
"""
from __future__ import annotations

import errno
import re
from typing import Any, Dict, Optional

# 粗分类常量（classify 返回值）
CLASS_TIMEOUT = "timeout"
CLASS_NETWORK = "network"
CLASS_RATE_LIMIT = "rate_limit"
CLASS_AUTH = "auth"
CLASS_NOT_FOUND = "not_found"
CLASS_DECODE = "decode"
CLASS_EMPTY = "empty"
CLASS_CONFIG = "config"
CLASS_IO = "io"
CLASS_UNKNOWN = "unknown"


class ErrorTranslator:
    """把异常翻译成可行动结论。"""

    # 文本级模式（与异常类型无关，靠 str(exc) 命中）
    # (正则, 分类, short_reason, likely_cause, next_step, retryable)
    _TEXT_PATTERNS = [
        (re.compile(r"\b401\b|unauthor|invalid.*api.?key|api.?key.*invalid|未授权|鉴权失败", re.I),
         CLASS_AUTH, "鉴权失败",
         "API key 无效、过期或没填对，对端拒绝了身份",
         "检查 key 是否写对/过期/余额耗尽；换一个可用 key 再试，别靠重试解决",
         False),
        (re.compile(r"\b403\b|forbidden|permission denied|禁止访问", re.I),
         CLASS_AUTH, "没有访问权限",
         "身份被识别了但资源不让你访问（key 级别不够 / IP 白名单 / 资源被下架）",
         "核对账号权限与资源归属；需要更高权限就换账号，不要原地重试",
         False),
        (re.compile(r"\b429\b|rate.?limit|too many requests|限流|频率", re.I),
         CLASS_RATE_LIMIT, "触发限流",
         "短时间请求太多，对端按配额把你拦了",
         "按退避策略等一段时间再发；并发降下来，或切到配额更宽的通道",
         True),
        (re.compile(r"\b404\b|not found|no such (model|file|key)|can'?t open file|不存在", re.I),
         CLASS_NOT_FOUND, "资源/文件不存在",
         "模型名/URL/路径写错了，资源已被删除，或前置步骤没产出该文件",
         "核对名称拼写与可用清单；404 不是网络问题，重试无意义",
         False),
        (re.compile(r"empty|no (data|result|rows|content)|返回为空|空结果", re.I),
         CLASS_EMPTY, "空结果",
         "请求成功了但数据源什么都没返回（查询条件过窄、上游没数据）",
         "先确认上游数据源真有数据；放宽查询条件或换数据源，别把空响应当成功",
         False),
        (re.compile(r"keyerror|missing (required )?(config|setting|field)|config.*missing|配置", re.I),
         CLASS_CONFIG, "配置缺失",
         "代码依赖的配置项/参数没传或读错了来源",
         "检查配置文件与环境变量是否齐全；打印实际读到的值再定位",
         False),
    ]

    # 类型 + 文本联合规则：text_re 为 None 表示只看异常类型
    # (异常类型元组, 文本正则或 None, 分类, short_reason, cause, next_step, retryable)
    _TYPE_RULES = [
        ((TimeoutError,), None,
         CLASS_TIMEOUT, "请求超时",
         "对端响应太慢或网络被丢包，连接在限定时间内没完成握手/读完全部字节",
         "原通道重试一次；仍超时则切换备用通道或把该任务降级到更小的请求",
         True),
        ((UnicodeDecodeError, UnicodeEncodeError), None,
         CLASS_DECODE, "编解码错误",
         "字节流按错误字符集解码（常见于把 utf-8 文件按 gbk 读，或二进制当文本读）",
         "显式用 utf-8 打开并 errors='replace' 兜底；先确认数据源到底是不是文本",
         False),
        ((ConnectionError,),
         re.compile(r"refused|reset|aborted|unreachable|no route|getaddrinfo", re.I),
         CLASS_NETWORK, "网络连接失败",
         "目标端口没在监听、连接被中间设备重置，或 DNS 解析不到对端地址",
         "检查通道是否存活后重试；连续失败就换备用通道，不要在同一条死路上反复撞",
         True),
        ((FileNotFoundError,), None,
         CLASS_NOT_FOUND, "文件/路径不存在",
         "errno ENOENT：要读的文件、模型权重或配置路径拼错了，或前置步骤没产出它",
         "核对路径是否正确、相对路径的工作目录对不对；缺文件先补前置生成步骤",
         False),
    ]

    # ------------------------------------------------------------------ #
    def classify(self, exc: Exception) -> str:
        """粗分类：只给一个类名字符串，不给人看的解释。"""
        text = str(exc)
        for regex, cls, *_ in self._TEXT_PATTERNS:
            if regex.search(text):
                return cls
        for etypes, text_re, cls, *_ in self._TYPE_RULES:
            if isinstance(exc, etypes):
                if text_re is None or text_re.search(text):
                    return cls
        if isinstance(exc, OSError):
            return self._errno_class(exc)
        return CLASS_UNKNOWN

    # ------------------------------------------------------------------ #
    def translate(self, exc: Exception, context: str = "") -> Dict[str, Any]:
        """翻译成 {short_reason, likely_cause, suggested_next_step, retryable}。

        ``context`` 是调用方补的一句话现场（比如"拉 qwen3.6 时"），
        会拼进 short_reason，帮助定位是哪个环节挂的。
        """
        text = str(exc)

        # 1) 文本模式优先（401/403/429/404/空结果等都是文本信号）
        for regex, cls, short_reason, cause, step, retryable in self._TEXT_PATTERNS:
            if regex.search(text):
                return self._pack(short_reason, cause, step, retryable, context, cls)

        # 2) 类型 + 文本联合规则
        for etypes, text_re, cls, short_reason, cause, step, retryable in self._TYPE_RULES:
            if isinstance(exc, etypes):
                if text_re is None or text_re.search(text):
                    return self._pack(short_reason, cause, step, retryable, context, cls)

        # 3) 其余 OSError 按 errno 细分
        if isinstance(exc, OSError):
            eno = getattr(exc, "errno", None)
            if eno == errno.ENOENT:
                return self._pack("文件/路径不存在",
                                  "errno ENOENT：路径拼错或前置步骤没产出该文件",
                                  "核对路径与工作目录；缺文件先补前置步骤",
                                  False, context, CLASS_NOT_FOUND)
            if eno in (errno.ECONNREFUSED, errno.ECONNRESET, errno.ENETUNREACH,
                       errno.EHOSTUNREACH):
                return self._pack("网络连接失败",
                                  "对端没在监听/连接被重置/路由不可达",
                                  "检查通道存活后重试；连续失败就换备用通道",
                                  True, context, CLASS_NETWORK)
            return self._pack("系统 IO 错误",
                              f"errno={eno}，文本：{text or exc.__class__.__name__}",
                              "看 errno 含义定位（磁盘满/句柄占用/权限）；不是重试能解决的",
                              False, context, CLASS_IO)

        # 4) 真不认识：诚实说不认识，不编
        one_line = (text or exc.__class__.__name__).strip().splitlines()[0]
        if len(one_line) > 160:
            one_line = one_line[:157] + "..."
        return self._pack(
            short_reason=f"未识别的错误（{exc.__class__.__name__}）",
            likely_cause=f"错误文本：{one_line}",
            suggested_next_step="先把这段异常交给日志/人工看一眼；不要盲目重试，"
                                "确认根因后再决定重试、降级还是修配置",
            retryable=False,
            context=context,
            cls=CLASS_UNKNOWN,
        )

    # ------------------------------------------------------------------ #
    @staticmethod
    def _errno_class(exc: OSError) -> str:
        eno = getattr(exc, "errno", None)
        if eno == errno.ENOENT:
            return CLASS_NOT_FOUND
        if eno in (errno.ECONNREFUSED, errno.ECONNRESET, errno.ENETUNREACH,
                   errno.EHOSTUNREACH):
            return CLASS_NETWORK
        return CLASS_IO

    @staticmethod
    def _pack(short_reason: str, likely_cause: str, suggested_next_step: str,
              retryable: bool, context: str, cls: str) -> Dict[str, Any]:
        if context:
            short_reason = f"[{context}] {short_reason}"
        return {
            "short_reason": short_reason,
            "likely_cause": likely_cause,
            "suggested_next_step": suggested_next_step,
            "retryable": bool(retryable),
            "classification": cls,
        }
