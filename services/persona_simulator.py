# -*- coding: utf-8 -*-
"""
人物说话方式模拟器（P0-1，数字分身基础模块）

两个方向：
  1. simulate_other ：模拟「对方」人设会怎么说话——给定对方人设画像 + 对方真实聊天样本
     + 一个要回复的场景，输出带对方口癖/语气/句式/emoji/标点习惯的回复文本。
  2. simulate_user  ：模拟「用户本人」会怎么说话——基于用户自己的真实聊天样本生成。

设计原则（零假数据铁律）：
  - 风格指纹全部从传入的真实聊天样本用纯 Python 统计得出（口癖 n-gram / 高频词 /
    平均句长 / emoji / 标点 / 开头结尾常用语），不做任何「她喜欢说…」式人工捏造。
  - 生成优先走 services.llm_gateway.LLMGateway（tier="simulate"，allow_rule_fallback=False）；
    当全模型层不可用返回空串时，退回「本地真实特征兜底」——模板里只填真实统计出来的
    开口/结尾/emoji/语气词 + 场景本身的关键词，绝不编造人物性格细节。
  - 复用：PersonaAnalyzer / personality_strategy / six_layer_persona 只调用不重写；
    画像可由调用方用 PersonaAnalyzer().analyze() 跑出来后传入，也可传 None。

本文件为全新模块，不修改任何既有文件。
"""
from __future__ import annotations

import logging
import re
from collections import Counter
from typing import Optional

logger = logging.getLogger(__name__)

# --------------------------------------------------------------------------- #
# 一、真实样本清洗 + 风格指纹统计（全部数字来自传入样本，不引入外部假设）
# --------------------------------------------------------------------------- #

# 常见语气/卖萌粒子（真实计数用，不做任何倾向性推断）
_PARTICLES = [
    "哈哈", "哈哈哈", "嗯嗯", "哦哦", "嘿嘿", "嘻嘻",
    "呀", "嘛", "吧", "呢", "啦", "啊", "哦", "嗯", "哈", "吖", "喔", "哟",
]

# emoji 常见区段（微信常用表情大多落在这些区段）
_EMOJI_RE = re.compile(
    "["
    "\U0001F300-\U0001FAFF"   # 符号图形/扩展
    "\U00002600-\U000027BF"   # 杂项符号 + 装饰符号
    "\U0001F000-\U0001F0FF"   # 麻将/牌牌
    "\U0001F1E6-\U0001F1FF"   # 国旗
    "️"
    "]"
)

_CJK_RUN_RE = re.compile(r"[\u4e00-\u9fff]+")


def _clean_messages(messages: list[str]) -> list[str]:
    """清洗真实消息样本：去空白、剔除二进制垃圾（protobuf 序列化串 b'\\x..'）。"""
    out = []
    for m in messages or []:
        if not isinstance(m, str):
            continue
        t = m.strip()
        if len(t) < 2:
            continue
        # 微信消息里夹带的二进制序列化串，形如 b"(\\xb5/\\xfd ..."，无对话语义
        if t.startswith("b'") or t.startswith('b"'):
            continue
        # 纯控制字符/不可见内容直接丢弃
        if not re.search(r"[\u4e00-\u9fffA-Za-z0-9]", t):
            continue
        out.append(t)
    return out


def extract_style_fingerprint(messages: list[str]) -> dict:
    """从真实聊天消息列表提取风格指纹（纯统计，可复算）。

    Returns:
        dict: 风格指纹，主要字段：
          sample_count / avg_msg_len / median_msg_len
          top_openings  (开头常用语, top10)
          top_endings   (结尾常用语, top10)
          top_bigrams / top_trigrams  (口癖 n-gram, top15)
          particles     (语气词频次, dict)
          emoji_count / top_emojis
          punct         (标点频次 dict)
          question_ratio / exclaim_ratio
          source_clean  (原始条数 -> 清洗后条数)
    """
    raw = list(messages or [])
    clean = _clean_messages(raw)
    n = len(clean)

    if n == 0:
        return {
            "sample_count": 0,
            "raw_count": len(raw),
            "avg_msg_len": 0.0,
            "median_msg_len": 0.0,
            "top_openings": [], "top_endings": [],
            "top_bigrams": [], "top_trigrams": [],
            "particles": {}, "emoji_count": 0, "top_emojis": [],
            "punct": {}, "question_ratio": 0.0, "exclaim_ratio": 0.0,
        }

    # ---- 长度 ----
    lengths = sorted(len(t) for t in clean)
    avg_len = round(sum(lengths) / n, 1)
    median_len = lengths[n // 2]

    # ---- 开头 / 结尾常用语（取首尾 2 个汉字）----
    openings = Counter()
    endings = Counter()
    for t in clean:
        m = _CJK_RUN_RE.search(t)
        if m:
            head = m.group(0)[:2]
            if len(head) >= 2:
                openings[head] += 1
        # 结尾：取整串末尾 2 个可见字符（含标点语气）
        tail = re.sub(r"\s+$", "", t)[-2:]
        if len(t) >= 2:
            endings[tail] += 1

    # ---- 中文 n-gram 口癖（2/3 字组合频次，无分词依赖）----
    bigrams: Counter = Counter()
    trigrams: Counter = Counter()
    for t in clean:
        for run in _CJK_RUN_RE.findall(t):
            if len(run) >= 2:
                for i in range(len(run) - 1):
                    bigrams[run[i:i + 2]] += 1
            if len(run) >= 3:
                for i in range(len(run) - 2):
                    trigrams[run[i:i + 3]] += 1

    # ---- 语气词粒子 ----
    particles: Counter = Counter()
    for t in clean:
        for p in _PARTICLES:
            c = t.count(p)
            if c:
                particles[p] += c

    # ---- emoji ----
    emoji_counter: Counter = Counter()
    emoji_total = 0
    for t in clean:
        for e in _EMOJI_RE.findall(t):
            emoji_counter[e] += 1
            emoji_total += 1

    # ---- 标点习惯 ----
    punct: Counter = Counter()
    for t in clean:
        for ch in t:
            if ch in "。，！？～~!?,.;；…—-、":
                punct[ch] += 1

    # ---- 疑问 / 感叹比例 ----
    q = sum(1 for t in clean if ("？" in t or "?" in t or t.endswith("吗") or "吗" in t))
    e = sum(1 for t in clean if ("！" in t or "!" in t))

    return {
        "sample_count": n,
        "raw_count": len(raw),
        "avg_msg_len": avg_len,
        "median_msg_len": median_len,
        "top_openings": openings.most_common(10),
        "top_endings": endings.most_common(10),
        "top_bigrams": bigrams.most_common(15),
        "top_trigrams": trigrams.most_common(15),
        "particles": dict(particles.most_common(12)),
        "emoji_count": emoji_total,
        "top_emojis": emoji_counter.most_common(10),
        "punct": dict(punct.most_common(12)),
        "question_ratio": round(q / n, 3),
        "exclaim_ratio": round(e / n, 3),
    }


def fingerprint_to_prompt_block(fp: dict) -> str:
    """把风格指纹渲染成给 LLM 看的约束块（只列真实统计事实，不写推断性格）。"""
    if not fp or fp.get("sample_count", 0) == 0:
        return "【风格指纹】无足够真实样本，保持简短口语即可。"

    def _fmt_pairs(pairs, sep="/"):
        if not pairs:
            return "（样本中未出现）"
        return sep.join(f"{w}({c})" for w, c in pairs)

    lines = [
        "【说话风格指纹（从本人真实聊天样本统计得出，必须严格模仿）】",
        f"- 样本量：{fp['sample_count']} 条真实消息；平均每条 {fp['avg_msg_len']} 字（中位 {fp['median_msg_len']} 字）",
        f"- 高频口癖词组：{_fmt_pairs(fp['top_trigrams'][:8])}",
        f"- 常用词搭配：{_fmt_pairs(fp['top_bigrams'][:10])}",
        f"- 开头常用语：{_fmt_pairs(fp['top_openings'][:6])}",
        f"- 结尾常用语：{_fmt_pairs(fp['top_endings'][:6])}",
        f"- 语气词：{_fmt_pairs(list(fp['particles'].items())[:8])}",
        f"- emoji 使用：共出现 {fp['emoji_count']} 次；常用 {_fmt_pairs(fp['top_emojis'][:6])}",
        f"- 标点习惯：{_fmt_pairs(list(fp['punct'].items())[:8])}",
        f"- 疑问句占比 {fp['question_ratio']:.0%}，感叹句占比 {fp['exclaim_ratio']:.0%}",
        "- 要求：只用上面这些真实出现过的词汇/语气/emoji/标点组合造句，不要发明样本里没有的口头禅。",
    ]
    return "\n".join(lines)


# --------------------------------------------------------------------------- #
# 二、画像简述（复用 personality_strategy，不重写人格分析）
# --------------------------------------------------------------------------- #

def persona_brief(persona: Optional[dict]) -> str:
    """从画像 dict 提取一段可注入 prompt 的性格底色简述。无画像时返回空串。"""
    if not persona:
        return ""
    try:
        from services import personality_strategy as ps
        feat = ps.extract_features(persona)
        tend = ps.primary_tendency(persona)
    except Exception as e:  # 画像模块不可用不阻塞模拟
        logger.debug("personality_strategy 调用失败：%s", e)
        return ""

    bits = []
    a = (persona.get("attachment") or {}) if isinstance(persona, dict) else {}
    if isinstance(a, dict):
        at = a.get("primary_type") or a.get("type")
        if at:
            bits.append(f"依恋类型：{at}")
    if tend:
        bits.append(f"主要人格倾向：{tend.get('label', '')}（得分 {tend.get('score', '')}）")
    emo = (persona.get("emotion_pattern") or {}) if isinstance(persona, dict) else {}
    if isinstance(emo, dict):
        if emo.get("volatility"):
            bits.append(f"情绪波动：{emo.get('volatility')}")
        if emo.get("pattern"):
            bits.append(f"情绪基调：{emo.get('pattern')}")
    comm = (persona.get("communication") or {}) if isinstance(persona, dict) else {}
    if isinstance(comm, dict):
        cstyle = comm.get("style") or comm.get("primary")
        if cstyle:
            bits.append(f"沟通模式：{cstyle}")
    return "【性格底色（来自画像）】" + "；".join(bits) if bits else ""


# --------------------------------------------------------------------------- #
# 三、本地真实特征兜底（LLM 全挂时使用，只用真实统计素材 + 场景本身）
# --------------------------------------------------------------------------- #

def _scenario_gist(scenario: str) -> str:
    """从场景描述里抠出核心中文短语，避免整段照抄；剥掉引导性人称前缀。"""
    if not scenario:
        return "这个事"
    s = re.sub(r"\s+", " ", scenario).strip()
    # 取第一个分句（，。；！？：: 附近）
    parts = re.split(r"[，。；！？!?,;：:]", s)
    g = next((p.strip() for p in parts if len(p.strip()) >= 3), s)
    # 剥掉场景叙述里的引导人称（你跟她说/她说/她问你/你说…），避免兜底句视角错乱
    g = re.sub(r"^(你跟她说|她跟你说|他跟你说|你告诉她|你说|她说|他说|她问你|他问你|她|他|你)", "", g)
    return g[:24]


def local_feature_fallback(fp: dict, scenario: str, role_label: str) -> str:
    """LLM 全不可用时的人设一致兜底：真实开口/结尾/emoji/语气词 + 场景核心。

    不编造任何性格细节，只把样本里真实出现过的语言素材拼到场景上。
    """
    gist = _scenario_gist(scenario)
    openings = [w for w, _ in (fp.get("top_openings") or [])][:3]
    endings = [w for w, _ in (fp.get("top_endings") or [])][:4]
    emojis = [w for w, _ in (fp.get("top_emojis") or [])][:3]
    particles = list((fp.get("particles") or {}).keys())[:4]

    opening = openings[0] if openings else ""
    ending = endings[0] if endings else ""
    emoji = emojis[0] if emojis else ""
    particle = particles[0] if particles else ""

    # 按样本真实句式组织：开口 + 场景核心 + 语气粒子 + 结尾 + emoji
    body = f"{opening}{gist}{particle}".strip()
    # 若结尾常用语本身就是语气词（呀/嘛/吧），不再重复加 particle
    if ending and ending[-1:] not in (particle or ""):
        body += ending
    if emoji:
        body += emoji
    # 兜底裁剪：平均句长附近
    limit = max(8, min(40, int(fp.get("avg_msg_len") or 15)))
    if len(body) > limit:
        body = body[:limit]
    logger.info("本地特征兜底生成（%s）：%s", role_label, body)
    return body


# --------------------------------------------------------------------------- #
# 四、主体：人物模拟器
# --------------------------------------------------------------------------- #

_UNSET = object()   # 哨兵：未注入 vs 显式传入 None（显式 None = 禁用 LLM，纯本地兜底）


class PersonaSimulator:
    """双向人物说话方式模拟：对方口吻 / 用户本人口吻。

    用法：
        sim = PersonaSimulator()
        out = sim.simulate_other(scenario="他说今天加班不陪你吃晚饭",
                                 samples_other=[...真实对方消息...],
                                 persona=analyzer.analyze(pid))
        print(out["text"], "->", out["path"])
    """

    def __init__(self, llm=_UNSET):
        # 允许外部注入已构造的网关（测试/复用）；显式传 llm=None 表示禁用 LLM、纯本地兜底。
        self._llm = llm

    def _get_llm(self):
        if self._llm is not _UNSET:
            # 显式注入（含 None=禁用）：不再懒加载网关
            return self._llm
        try:
            from services.config_service import ConfigService
            from services.llm_gateway import LLMGateway
            self._llm = LLMGateway(config=ConfigService())
        except Exception as e:
            logger.warning("LLMGateway 初始化失败，仅本地兜底可用：%s", e)
            self._llm = None
        return self._llm

    # ---- 核心生成 ----
    def simulate(self,
                 role_label: str,
                 samples: list[str],
                 scenario: str,
                 persona: Optional[dict] = None,
                 temperature: float = 0.85,
                 max_tokens: int = 224) -> dict:
        """模拟某个人在给定场景下会说的话。

        Args:
            role_label: "对方" / "用户本人"，仅用于日志与标注。
            samples: 该角色的真实聊天消息列表。
            scenario: 要回复的场景描述（发生了什么 / 对方说了什么）。
            persona: 可选，PersonaAnalyzer().analyze() 返回的画像。
            temperature / max_tokens: 透传给 LLM。

        Returns:
            dict: {
              "text": 生成文本,
              "path": "llm:<last_layer>" 或 "local_feature_fallback",
              "fingerprint": 真实统计指纹,
              "scenario": 场景原文,
              "role": 角色标签,
            }
        """
        fp = extract_style_fingerprint(samples)
        fp_block = fingerprint_to_prompt_block(fp)
        brief = persona_brief(persona)

        system_prompt = (
            "你是语言风格模拟引擎（数字分身模块）。任务：只输出被模拟对象本人在微信里"
            "会说出的原话，不要解释、不要旁白、不要称呼第三方、不要输出任何分析过程。\n"
            f"{fp_block}\n"
            f"{brief}\n"
            "输出要求：1~3 句口语化微信消息，长度贴合该对象的平均句长，"
            "严格模仿上面指纹里真实出现过的词和语气。"
        )
        user_prompt = f"场景：{scenario}\n请直接以该对象的口吻回复（只输出回复正文）："

        result = ""
        layer = "none"
        llm = self._get_llm()
        if llm is not None:
            try:
                result = llm.chat(
                    system_prompt=system_prompt,
                    user_prompt=user_prompt,
                    complexity="l2",
                    temperature=temperature,
                    max_tokens=max_tokens,
                    allow_rule_fallback=False,   # 数字分身：拒绝通用助手口吻兜底
                    tier="simulate",
                ) or ""
                layer = getattr(llm, "last_layer", "unknown")
            except Exception as e:
                logger.warning("LLM 生成异常，转本地兜底：%s", e)
                result = ""
                layer = "error"

        result = (result or "").strip().strip('"').strip()
        if result:
            path = f"llm:{layer}"
        else:
            result = local_feature_fallback(fp, scenario, role_label)
            path = "local_feature_fallback"

        return {
            "text": result,
            "path": path,
            "fingerprint": fp,
            "scenario": scenario,
            "role": role_label,
        }

    # ---- 两个对外方向 ----
    def simulate_other(self, scenario: str, samples_other: list[str],
                       persona: Optional[dict] = None, **kw) -> dict:
        """模拟对方人设会怎么说。persona 建议由 PersonaAnalyzer().analyze(person_id) 得到。"""
        return self.simulate("对方", samples_other, scenario, persona=persona, **kw)

    def simulate_user(self, scenario: str, samples_user: list[str],
                      user_profile: Optional[dict] = None, **kw) -> dict:
        """模拟用户本人会怎么说。"""
        return self.simulate("用户本人", samples_user, scenario, persona=user_profile, **kw)
