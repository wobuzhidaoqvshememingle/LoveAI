# -*- coding: utf-8 -*-
"""
聊天记录导入器（不依赖微信密钥的数据进门路径）

支持把用户手动粘贴/导出的聊天记录解析成结构化消息，写入 chat_messages 表，
随后 PersonaAnalyzer.analyze(person_id) 即可直接跑五层侧写。

支持格式：
  1. 纯文本标记行：  我: 内容  /  对方: 内容  /  她: / 他: / 你:
  2. 带时间戳：      2024-01-01 12:00 昵称: 内容
  3. 微信导出风格：   昵称 12:00\n内容（空行分隔）
  4. JSON 数组：     [{"speaker":"me"|"other","content":"...","time":"..."}]
  5. CSV：           speaker,time,content
"""
from __future__ import annotations

import csv
import io
import json
import logging
import os
import re
from datetime import date, datetime, timedelta
from typing import Optional

logger = logging.getLogger(__name__)

# 说话人别名 → direction
_ME_ALIASES = {"我", "自己", "me", "i", "my", "本人", "咱", "老子"}
_OTHER_ALIASES = {"对方", "她", "他", "你", "ta", "other", "target", "目标", "对象"}

# 时间戳识别（兼容微信导出「昵称/时间/内容分行」）：
#  - 纯时间行（无后续文字）："2026-10-05 00:00:03" / "12:00"
#  - 时间在前、昵称在后："12:00 蛋卷" / "2026-10-05 00:00:03 蛋卷"
#  - 昵称在前、时间在后："蛋卷 12:00" / "蛋卷 2026-10-05 00:00:03"
# group1=日期, group2=时间(HH:MM[:SS])；TAIL 多 group3=尾随昵称；NICK_TS group1=昵称
_TS_DATE = r"(\d{4}[-/]\d{1,2}[-/]\d{1,2})"
_TS_TIME = r"(\d{1,2}:\d{2}(?::\d{2})?)"
_WX_TS_ONLY = re.compile(rf"^(?:{_TS_DATE}\s+)?{_TS_TIME}\s*$")
_WX_TS_TAIL = re.compile(rf"^(?:{_TS_DATE}\s+)?{_TS_TIME}\s+(.+)$")
_WX_NICK_TS = re.compile(rf"^([^\s:：]{{1,20}})\s+(?:{_TS_DATE}\s+)?{_TS_TIME}\s*$")


# ------------------------------------------------------------------ #
# P0-2/P0-3: 导入后画像提取（occupation/birthday 正则 + 6层 + 家庭）
# 原则：只做字面提取，提取不到就留 None，绝不臆造。
# ------------------------------------------------------------------ #

# 职业关键词模式（只在"对方说的话"里找——描述她自己）
_OCCUPATION_PATTERNS = [
    re.compile(r"我是做([^，。！？\s]{1,12}?)的"),
    re.compile(r"我的工作是([^，。！？\s]{1,20})"),
    re.compile(r"我在([^，。！？\s]{1,15}?)上班"),
    re.compile(r"我在([^，。！？\s]{1,15}?)工作"),
    re.compile(r"我干([^，。！？\s]{1,12}?)的"),
    re.compile(r"我是([\u4e00-\u9fa5]{1,8}?(?:师|员|工程师|经理|医生|老师|护士|会计|律师|设计师|程序员|运营|编辑|记者|警察|军人|公务员))"),
]

# ------------------------------------------------------------------ #
# r1 (2026-11-03): 隐式职业信号（保守召回，防误报）
# 原则：
#   - 只在 received（对方自述）里找；显式模式全部 miss 后才启用。
#   - 必须是"我"自述；排除第三人称（我爸/我妈/他/她/客户/老师…）。
#   - 排除问句、排除孤立碎片（"上班呗"/"要上班"这种无机构/无身份的泛词）。
#   - 工作作息词（加班/开会/出差/打卡/同事/领导/老板/客户/项目/工资）
#     仅作邻近增强，不单独判职业。
# ------------------------------------------------------------------ #

# 学生/在校自述（高置信：直接自报身份）
# 注意：「我在上课」单独出现才算身份；「我在上课的时候/上课的…」是场景描述，不算。
_STUDENT_SELF_PATTERNS = [
    re.compile(r"我在(?:上学|读书|自习|考研|考公|考编|专升本|专插本)"),
    re.compile(r"我在上课(?![的时间])"),  # 否定前瞻：后面不跟 的/时/间
    re.compile(r"我是(?:一|个|名)?(学生|大学生|本科生|专科生|研究生|博士生|应届生)"),
    re.compile(r"我(?:的)?(?:专升本|专插本|考研)(?:是|在|要|准备|网)"),
]

# 职场隐式自述（必须抓到具体机构/职业名词；不抓泛词）
_IMPLICIT_WORK_PATTERNS = [
    re.compile(r"我在([\u4e00-\u9fa5A-Za-z]{2,15}?)(?:公司|单位|工厂|厂|集团|机构|医院|学校|律所|事务所)(?:上班|工作|干活)"),
    re.compile(r"我干([\u4e00-\u9fa5]{2,10}?)(?:这行|这一行)"),
    re.compile(r"做([\u4e00-\u9fa5]{2,10}?)(?:这行|这一行)(?:的)?"),
    re.compile(r"职业是([\u4e00-\u9fa5]{2,15})"),
]

# 句子里出现这些词时，命中值大概率不是"她"的职业（第三人称/他人指代）
_OCC_EXCLUDE_WORDS = (
    "我爸", "我妈", "我弟", "我姐", "我哥", "我妹", "我爷", "我奶",
    "我老公", "我对象", "我朋友", "我同学", "他", "她", "他们", "她们",
    "客户", "老师", "医生", "老板", "领导", "同事",
)

# 亲属主体词：句子里出现这些，说明在说家人/他人的职业，不是蛋卷本人自述。
# 即便句子含"我"（如「我爸职业是医生」）也要排除，防止把家人职业安到蛋卷头上。
_FAMILY_SUBJECT_WORDS = (
    "我爸", "我妈", "我老公", "我老婆", "我对象", "我哥", "我姐",
    "我弟", "我妹", "我儿子", "我女儿", "我爷爷", "我奶奶", "我家人",
)

# 工作作息辅助词（仅用于邻近增强，不单独判职业）
_WORK_SCENE_WORDS = (
    "加班", "开会", "出差", "打卡", "同事", "领导", "老板", "客户",
    "项目", "工资", "返工", "送货", "订单",
)


def _occupation_candidate_ok(text: str, captured: str) -> bool:
    """保守过滤：剔除明显误报。返回 True 表示候选可用。"""
    if not captured:
        return False
    c = captured.strip()
    # 泛词/碎片：太短或无实义
    if len(c) < 2:
        return False
    if c in ("上班", "工作", "干活", "做事", "上班呗", "呗", "嘛", "啊", "呢"):
        return False
    # 问句（句尾带？/?）不算自述
    stripped = text.strip()
    if stripped.endswith(("?", "？")):
        return False
    # 亲属主体：词级/分句级判断——仅当候选词出现的每一个分句都绑亲属主体才排除。
    # 「我爸职业是医生」→排除"医生"；「我爸是医生，我是学生」里"学生"在自述分句→保留；
    # 「我爸和我妈都是老师，我也是老师」虽亲属分句也提到"老师"，但"我也是老师"是自述
    # 分句，不能用 any() 被亲属分句连坐丢弃——用 all()：只要有一个自述分句含候选就保留。
    fam_words = [w for w in _FAMILY_SUBJECT_WORDS if w in text]
    if fam_words:
        clauses = [cl for cl in re.split(r"[，。,；;、!！?？\n]+", text) if cl]
        cand_clauses = [cl for cl in clauses if c in cl]
        if cand_clauses and all(any(w in cl for w in fam_words) for cl in cand_clauses):
            return False
    # 第三人称：整句在说别人的工作，不是她自己
    # 注意：仅当句子里同时出现第三人称词 AND 没有"我"主语时才排除
    if "我" not in text:
        for w in _OCC_EXCLUDE_WORDS:
            if w in text:
                return False
    return True

# 生日关键词（用于上下文推断，不只是硬匹配）
_BIRTHDAY_HARD_PATTERNS = [
    re.compile(r"我生日是\s*(\d{1,2}月\d{1,2}[日号])"),
    re.compile(r"我(\d{1,2})月(\d{1,2})[日号]生日"),
    re.compile(r"(\d{1,2})月(\d{1,2})[日号]是我生日"),
    re.compile(r"我生日(\d{1,2})月(\d{1,2})[日号]"),
]


def _parse_date(created_at: str):
    """从 created_at 字符串里解析出 (year, month, day)。"""
    if not created_at:
        return None
    s = str(created_at).strip()
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d", "%Y/%m/%d %H:%M:%S", "%Y/%m/%d"):
        try:
            from datetime import datetime as _dt
            dt = _dt.strptime(s[:len(fmt) + 5], fmt)
            return (dt.year, dt.month, dt.day)
        except Exception:
            continue
    # 兜底：正则提取
    m = re.match(r"(\d{4})[-/](\d{1,2})[-/](\d{1,2})", s)
    if m:
        return (int(m.group(1)), int(m.group(2)), int(m.group(3)))
    return None


def _extract_birthday_smart(messages: list[dict]) -> dict:
    """聪明版生日提取：区分说话人 + 上下文关联 + 相对时间推断 + 交叉验证。

    输入 messages: [{"direction": "sent"/"received", "content": "...", "created_at": "..."}]
    direction=received 表示对方（蛋卷）说的话，sent 表示用户说的话。

    策略：
    1. 收集所有生日信号（生日快乐/生日礼物/这个月生日/X号过生日/明天我生日）
    2. 按说话人分类：received=关于蛋卷的或蛋卷说的，sent=关于用户的或用户说的
    3. 交叉验证：多条信号指向同一个日期 → 高置信度
    """
    # 收集所有生日相关消息
    birthday_msgs = []
    for m in messages:
        content = m.get("content", "") or m.get("text", "") or ""
        if "生日" not in content:
            continue
        dt = _parse_date(m.get("created_at", ""))
        birthday_msgs.append({
            "direction": m.get("direction", ""),
            "content": content,
            "date": dt,
            "created_at": m.get("created_at", ""),
        })

    if not birthday_msgs:
        return {"birthday": None, "birthday_evidence": None,
                "user_birthday": None, "user_birthday_evidence": None}

    # --- 收集信号 ---
    # 蛋卷生日信号：来自 received（蛋卷说自己生日）或 sent（用户提到蛋卷生日）
    danjuan_signals = []  # {type, month, day, evidence}
    user_signals = []

    for m in birthday_msgs:
        content = m["content"]
        direction = m["direction"]
        dt = m["date"]
        if not dt:
            continue
        year, month, day = dt
        evidence = f"[{m['created_at']}] {('蛋卷' if direction=='received' else '用户')}说: {content[:60]}"

        # 跳过第三人称（祝他/祝她生日）
        if "祝他" in content or "祝她" in content:
            continue

        # 信号1："明天我生日" → 第二天就是生日
        # 用 date+timedelta(days=1) 精确进位，杜绝 31号溢出/13月无效日期/12月不回卷
        if "明天我生日" in content or "明天就生日" in content:
            try:
                tomorrow = date(year, month, day) + timedelta(days=1)
                next_month, next_day = tomorrow.month, tomorrow.day
            except Exception:
                next_month, next_day = month, day + 1
            if direction == "received":
                danjuan_signals.append({"type": "tomorrow", "month": next_month, "day": next_day, "evidence": evidence})
            else:
                user_signals.append({"type": "tomorrow", "month": next_month, "day": next_day, "evidence": evidence})

        # 信号2："生日快乐"（独立短句，不是句子碎片）→ 今天就是生日
        if content.strip() in ("生日快乐", "生日快乐！", "生日快乐呀", "生日快乐~", "生日快乐🎂"):
            if direction == "received":
                # 蛋卷对用户说生日快乐 → 用户生日
                user_signals.append({"type": "wish", "month": month, "day": day, "evidence": evidence})
            else:
                # 用户对蛋卷说生日快乐 → 蛋卷生日
                danjuan_signals.append({"type": "wish", "month": month, "day": day, "evidence": evidence})

        # 信号3："我这个月生日" / "我下个月生日"
        if "我这个月生日" in content:
            if direction == "received":
                danjuan_signals.append({"type": "this_month", "month": month, "day": None, "evidence": evidence})
            else:
                user_signals.append({"type": "this_month", "month": month, "day": None, "evidence": evidence})
        if "我下个月生日" in content:
            nm = month + 1 if month < 12 else 1
            if direction == "received":
                danjuan_signals.append({"type": "next_month", "month": nm, "day": None, "evidence": evidence})
            else:
                user_signals.append({"type": "next_month", "month": nm, "day": None, "evidence": evidence})

        # 信号4："你生日" → 提到对方的生日。
        # 无具体月日时填充发送上下文月份（day=None），使其进入月份候选决策，
        # 不再因 month is None 被 month_signals 过滤掉（零贡献 bug）。
        if "你生日" in content or "你的生日" in content:
            if direction == "received":
                # 蛋卷说"你生日" → 用户生日
                user_signals.append({"type": "mention_other", "month": month, "day": None, "evidence": evidence})
            else:
                # 用户说"你生日" → 蛋卷生日
                danjuan_signals.append({"type": "mention_other", "month": month, "day": None, "evidence": evidence})

        # 信号5："我X号过生日"。
        # 月份不能直接用发送月份：若 X 号已过发送日（target_day < 发送日），生日在下个月；
        # 并处理 12 月→1 月回绕（结合"我这个月生日"等信号由决策层交叉验证）。
        day_match = re.search(r"我\s*(\d{1,2})\s*号过生日", content)
        if day_match:
            target_day = int(day_match.group(1))
            if target_day < day:
                inferred_month = month + 1
                if inferred_month > 12:
                    inferred_month = 1
            else:
                inferred_month = month
            if direction == "received":
                danjuan_signals.append({"type": "day_only", "month": inferred_month, "day": target_day, "evidence": evidence})
            else:
                user_signals.append({"type": "day_only", "month": inferred_month, "day": target_day, "evidence": evidence})

    # --- 决策：蛋卷生日 ---
    danjuan_birthday = None
    danjuan_evidence = None

    # 优先找有具体月日的信号（wish/tomorrow/day_only）
    dated_signals = [s for s in danjuan_signals if s["day"] is not None]
    if dated_signals:
        # 取最具体的（优先 wish/tomorrow，因为那是实际发生的生日）
        exact = [s for s in dated_signals if s["type"] in ("wish", "tomorrow")]
        if exact:
            s = exact[0]
            danjuan_birthday = f"{s['month']}月{s['day']}号"
            danjuan_evidence = s["evidence"]
        else:
            s = dated_signals[0]
            danjuan_birthday = f"{s['month']}月{s['day']}号（推断）"
            danjuan_evidence = s["evidence"]
    else:
        # 只有月份信号
        month_signals = [s for s in danjuan_signals if s["month"] is not None and s["day"] is None]
        if month_signals:
            s = month_signals[-1]  # 取最近的
            danjuan_birthday = f"{s['month']}月（具体日期未提及）"
            danjuan_evidence = s["evidence"]

    # --- 决策：用户生日 ---
    user_birthday = None
    user_evidence = None

    dated_signals = [s for s in user_signals if s["day"] is not None]
    if dated_signals:
        # 优先找"明天我生日"+"生日快乐"配对的（高置信度）
        exact = [s for s in dated_signals if s["type"] in ("wish", "tomorrow")]
        if exact:
            # 取最新的（最近一次生日）
            s = exact[-1]
            user_birthday = f"{s['month']}月{s['day']}号"
            user_evidence = s["evidence"]
        else:
            s = dated_signals[0]
            user_birthday = f"{s['month']}月{s['day']}号（推断）"
            user_evidence = s["evidence"]
    else:
        month_signals = [s for s in user_signals if s["month"] is not None and s["day"] is None]
        if month_signals:
            s = month_signals[-1]
            user_birthday = f"{s['month']}月（具体日期未提及）"
            user_evidence = s["evidence"]

    return {"birthday": danjuan_birthday, "birthday_evidence": danjuan_evidence,
            "user_birthday": user_birthday, "user_birthday_evidence": user_evidence}


def _infer_gender(texts: list[str]) -> str | None:
    """R7：从聊天证据保守推断性别。返回 'female'/'male'，证据不足返回 None（不写库，避免误报）。"""
    blob = " ".join(t for t in texts if t)
    if not blob:
        return None
    female_kw = ("口红", "化妆", "美甲", "姨妈", "裙子", "包包", "美发")
    male_kw = ("兄弟", "哥们", "游戏", "球赛", "球鞋", "开车")
    f = sum(blob.count(k) for k in female_kw)
    m = sum(blob.count(k) for k in male_kw)
    if f >= 2 and f > m:
        return "female"
    if m >= 2 and m > f:
        return "male"
    return None


def _extract_occupation_birthday(received_texts: list[str], all_messages: list[dict] = None) -> dict:
    """从聊天记录里提取 occupation / birthday。

    兼容两种调用：
    - 旧版：只传 received_texts（list[str]）——只做硬正则匹配
    - 新版：传 all_messages（list[dict]，含 direction + content + created_at）——聪明版生日推断

    r1 (2026-11-03)：显式模式 miss 后，追加保守隐式信号（学生自述 / 职场隐式自述），
    提高召回但不误报；辅助场景词不单独判职业。
    """
    occ = None
    occ_ev = None
    bd = None
    bd_ev = None

    # 旧版硬匹配（occupation 仍然只靠正则）
    for text in received_texts:
        if not text:
            continue
        if occ is None:
            for pat in _OCCUPATION_PATTERNS:
                m = pat.search(text)
                if m:
                    occ = m.group(1).strip()
                    occ_ev = text[:80]
                    break
        if bd is None:
            for pat in _BIRTHDAY_HARD_PATTERNS:
                m = pat.search(text)
                if m:
                    if m.lastindex and m.lastindex >= 2:
                        bd = f"{m.group(1)}月{m.group(2)}号"
                    else:
                        bd = m.group(1).strip()
                    bd_ev = text[:80]
                    break
        if occ and bd:
            break

    # r1：隐式信号（显式模式 miss 才启用；保守过滤；只看 received）
    if occ is None:
        for text in received_texts:
            if not text:
                continue
            hit = None
            # 1) 学生/在校自述（高置信）
            for pat in _STUDENT_SELF_PATTERNS:
                m = pat.search(text)
                if m:
                    captured = m.group(0)
                    if _occupation_candidate_ok(text, captured):
                        # 归一成"学生（专升本在读）"/"学生"
                        if "专升本" in text or "专插本" in captured or "专插本" in text:
                            hit = "学生（专升本在读）"
                        elif "考研" in captured:
                            hit = "学生（考研备考）"
                        elif "考公" in captured or "考编" in captured:
                            hit = "学生（考公考编）"
                        else:
                            hit = "学生"
                        break
            # 2) 职场隐式自述（保守：必须抓到具体名词）
            if hit is None:
                for pat in _IMPLICIT_WORK_PATTERNS:
                    m = pat.search(text)
                    if m:
                        captured = m.group(1).strip()
                        if _occupation_candidate_ok(text, captured):
                            hit = captured
                            break
            if hit is not None:
                occ = hit
                occ_ev = text[:80]
                break

    # 新版聪明版生日推断（如果传了 all_messages）
    user_bd = None
    user_bd_ev = None
    if all_messages:
        smart = _extract_birthday_smart(all_messages)
        if smart.get("birthday") and not bd:
            bd = smart["birthday"]
            bd_ev = smart.get("birthday_evidence")
        # user_birthday（用户本人的生日）此前被丢弃，现透出并落库
        user_bd = smart.get("user_birthday")
        user_bd_ev = smart.get("user_birthday_evidence")

    return {"occupation": occ, "birthday": bd,
            "occupation_evidence": occ_ev, "birthday_evidence": bd_ev,
            "user_birthday": user_bd, "user_birthday_evidence": user_bd_ev}


class ChatImporter:
    def __init__(self, db):
        self.db = db

    # ------------------------------------------------------------------ #
    # 主入口
    # ------------------------------------------------------------------ #
    def import_text(self, text: str, person_id: str,
                    person_nickname: str = "对方",
                    my_aliases: set = None,
                    other_aliases: set = None) -> dict:
        """解析纯文本聊天记录并入库。返回 {parsed, me, other, skipped}。"""
        msgs = self.parse_text(text, my_aliases, other_aliases)
        return self._save(person_id, person_nickname, msgs)

    def import_json(self, data, person_id: str,
                    person_nickname: str = "对方") -> dict:
        """导入 JSON 数组或 JSON 字符串。元素字段：speaker(me/other), content, time。"""
        if isinstance(data, str):
            data = json.loads(data)
        msgs = []
        for i, item in enumerate(data):
            sp = str(item.get("speaker", "")).lower()
            direction = "sent" if sp in ("me", "my", "i", "自己", "我") else "received"
            ts = item.get("time") or item.get("created_at") or datetime.now().isoformat()
            msgs.append({"direction": direction, "content": str(item.get("content", "")),
                         "created_at": str(ts), "msg_type": item.get("msg_type", "text")})
        return self._save(person_id, person_nickname, msgs)

    def import_file(self, path: str, person_id: str,
                    person_nickname: str = "对方") -> dict:
        """按扩展名自动识别 .txt/.json/.csv。utf-8 解码失败回退 gb18030（GBK 微信导出）。"""
        raw = self._read_text_auto(path)
        if path.lower().endswith(".json"):
            return self.import_json(raw, person_id, person_nickname)
        if path.lower().endswith(".csv"):
            return self.import_csv(raw, person_id, person_nickname)
        return self.import_text(raw, person_id, person_nickname)

    @staticmethod
    def _read_text_auto(path: str) -> str:
        """先 utf-8 严格解码；失败回退 gb18030；再失败用 utf-8+replace 兜底。"""
        try:
            with open(path, "r", encoding="utf-8") as f:
                return f.read()
        except UnicodeDecodeError:
            pass
        try:
            with open(path, "r", encoding="gb18030") as f:
                return f.read()
        except UnicodeDecodeError:
            with open(path, "r", encoding="utf-8", errors="replace") as f:
                return f.read()

    def import_csv(self, text: str, person_id: str,
                   person_nickname: str = "对方") -> dict:
        msgs = []
        reader = csv.DictReader(io.StringIO(text))
        for row in reader:
            sp = str(row.get("speaker", "")).lower()
            direction = "sent" if sp in ("me", "my", "i", "自己", "我") else "received"
            msgs.append({"direction": direction,
                         "content": str(row.get("content", "")),
                         "created_at": str(row.get("time", "") or datetime.now().isoformat()),
                         "msg_type": str(row.get("msg_type", "text"))})
        return self._save(person_id, person_nickname, msgs)

    # ------------------------------------------------------------------ #
    # 纯文本解析
    # ------------------------------------------------------------------ #
    def parse_text(self, text: str,
                   my_aliases: set = None,
                   other_aliases: set = None) -> list[dict]:
        me_set = _ME_ALIASES | (my_aliases or set())
        other_set = _OTHER_ALIASES | (other_aliases or set())

        msgs: list[dict] = []
        cur_direction: Optional[str] = None
        cur_content: list[str] = []
        cur_time = datetime.now().isoformat()

        def flush():
            nonlocal cur_content, cur_direction
            if cur_direction and cur_content:
                body = "\n".join(cur_content).strip()
                if body:
                    msgs.append({"direction": cur_direction, "content": body,
                                 "created_at": cur_time, "msg_type": "text"})
            cur_content = []

        pending_nick: Optional[str] = None  # 微信三行格式：上一行疑似昵称，等下一行时间戳

        def _join_ts(d, t):
            return ((d + " ") if d else "") + t

        for raw_line in text.splitlines():
            line = raw_line.rstrip()
            if not line.strip():
                # 空行：悬置昵称先当内容落下，再切消息
                if pending_nick is not None:
                    if cur_direction is None:
                        cur_direction = "received"
                    cur_content.append(pending_nick)
                    pending_nick = None
                flush()
                cur_direction = None
                continue

            stripped = line.strip()

            # 格式1/2：说话人: 内容  或  时间戳 说话人: 内容
            m = re.match(r"^(?:(\d{4}[-/]\d{1,2}[-/]\d{1,2}\s+\d{1,2}:\d{2}(?::\d{2})?)\s+)?"
                         r"([^:：]{1,20})[:：]\s*(.*)$", line)
            # 守卫：整行是纯时间戳（如 2026-10-05 00:00:03，其冒号会被误当说话人分隔）
            # 则不当冒号格式，交给下方时间戳分支处理。
            if m and not _WX_TS_ONLY.match(stripped):
                if pending_nick is not None:
                    if cur_direction is None:
                        cur_direction = "received"
                    cur_content.append(pending_nick)
                    pending_nick = None
                ts_str, speaker, body = m.group(1), m.group(2).strip(), m.group(3)
                direction = self._classify(speaker, me_set, other_set)
                if direction:
                    flush()
                    cur_direction = direction
                    if ts_str:
                        cur_time = self._norm_ts(ts_str)
                    if body.strip():
                        cur_content = [body.strip()]
                    continue

            # 微信导出：纯时间行（无后续文字）  2026-10-05 00:00:03 / 12:00
            ts_only = _WX_TS_ONLY.match(stripped)
            if ts_only and len(stripped) < 40:
                flush()
                if pending_nick is not None:
                    sp = pending_nick
                    pending_nick = None
                    cur_direction = self._classify(sp, me_set, other_set) or "received"
                # 无上一昵称则保留上一条方向；时间戳完整拼接（修复旧 group 取秒丢时间）
                cur_time = self._norm_ts(_join_ts(ts_only.group(1), ts_only.group(2)))
                continue

            # 微信导出：昵称在前、时间在后   蛋卷 12:00 / 蛋卷 2026-10-05 00:00:03
            nick_ts = _WX_NICK_TS.match(stripped)
            if nick_ts and len(stripped) < 40:
                speaker = nick_ts.group(1).strip()
                known_dir = self._classify(speaker, me_set, other_set)
                has_date = bool(nick_ts.group(2))  # group2=可选日期前缀
                # 严格化：仅当"昵称"是已知联系人，或时间带完整日期时，才认作「昵称 时间」行；
                # 否则像「好的 12:30」这类正文末尾带裸时间的短消息，不当昵称行，落回 content。
                if known_dir or has_date:
                    flush()
                    pending_nick = None
                    cur_direction = known_dir or "received"
                    cur_time = self._norm_ts(_join_ts(nick_ts.group(2), nick_ts.group(3)))
                    continue

            # 微信导出：时间在前、昵称在后（旧格式3，修复 group(2) 取秒丢时间戳 bug）
            ts_tail = _WX_TS_TAIL.match(stripped)
            if ts_tail and len(stripped) < 40:
                flush()
                pending_nick = None
                speaker = ts_tail.group(3).strip()
                cur_direction = self._classify(speaker, me_set, other_set) or "received"
                cur_time = self._norm_ts(_join_ts(ts_tail.group(1), ts_tail.group(2)))
                continue

            # 悬置昵称的下一行不是时间戳 → 它其实是内容，先落下来
            if pending_nick is not None:
                if cur_direction is None:
                    cur_direction = "received"
                cur_content.append(pending_nick)
                pending_nick = None

            # 孤立短行（无冒号/无时间）在消息块开头 → 暂存为疑似昵称，等下一行时间戳
            if (cur_direction is None and len(stripped) <= 20
                    and not re.search(r"\d{1,2}:\d{2}", stripped)
                    and not re.search(r"[:：，。！？?!、]", stripped)):
                pending_nick = stripped
                continue

            # 续行：追加到当前消息
            if cur_direction:
                cur_content.append(stripped)
            else:
                # 无说话人标记的孤立行，默认归为对方
                cur_direction = "received"
                cur_content = [stripped]

        if pending_nick is not None:
            if cur_direction is None:
                cur_direction = "received"
            cur_content.append(pending_nick)
            pending_nick = None
        flush()
        return msgs

    @staticmethod
    def _classify(speaker: str, me_set: set, other_set: set) -> Optional[str]:
        s = speaker.strip().lower()
        if s in {x.lower() for x in me_set}:
            return "sent"
        if s in {x.lower() for x in other_set}:
            return "received"
        return None

    @staticmethod
    def _norm_ts(ts: str) -> str:
        ts = ts.strip().replace("/", "-")
        for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%H:%M:%S", "%H:%M"):
            try:
                dt = datetime.strptime(ts, fmt)
                if dt.year == 1900:
                    dt = dt.replace(year=datetime.now().year)
                return dt.isoformat()
            except ValueError:
                continue
        return datetime.now().isoformat()

    # ------------------------------------------------------------------ #
    # 入库
    # ------------------------------------------------------------------ #
    def _save(self, person_id: str, person_nickname: str,
              msgs: list[dict]) -> dict:
        if not msgs:
            return {"parsed": 0, "me": 0, "other": 0, "skipped": 0}

        # 确保 person 存在（手动导入的联系人默认 is_active=0，仅作数据来源）
        self.db.execute(
            "INSERT OR IGNORE INTO persons (id, nickname, is_active) VALUES (:id, :nickname, 0)",
            {"id": person_id, "nickname": person_nickname})

        inserted = 0
        me_count = other_count = 0
        for m in msgs:
            content = (m.get("content") or "").strip()
            if not content:
                continue
            direction = m.get("direction", "received")
            # 去重：同人同方向同内容即视为重复（聊天记录里同一句话重复出现概率极低）
            existing = self.db.fetch_one(
                "SELECT id FROM chat_messages WHERE person_id=:pid AND content=:content "
                "AND direction=:dir LIMIT 1",
                {"pid": person_id, "content": content, "dir": direction})
            if existing:
                continue
            self.db.execute(
                "INSERT INTO chat_messages (person_id, direction, content, msg_type, created_at) "
                "VALUES (:pid, :dir, :content, :mtype, :ts)",
                {"pid": person_id, "dir": direction, "content": content,
                 "mtype": m.get("msg_type", "text"),
                 "ts": m.get("created_at", "") or datetime.now().isoformat()})
            inserted += 1
            if direction == "sent":
                me_count += 1
            else:
                other_count += 1

        logger.info("导入完成: person=%s 插入=%d (我=%d 对方=%d)",
                    person_id, inserted, me_count, other_count)

        # P0-2/P0-3: 导入完成后自动跑画像提取（6层 + 家庭 + occupation/birthday）
        # 任何异常都不影响导入本身
        persona_summary = {}
        try:
            persona_summary = self._run_post_import_persona(person_id)
        except Exception as e:
            logger.warning("导入后画像提取失败（不影响导入）: person=%s err=%s", person_id, e)

        return {"parsed": len(msgs), "inserted": inserted,
                "me": me_count, "other": other_count,
                "skipped": len(msgs) - inserted,
                "persona_extraction": persona_summary}

    # ------------------------------------------------------------------ #
    # P0-2/P0-3: 导入后画像提取接线
    # ------------------------------------------------------------------ #
    def _run_post_import_persona(self, person_id: str) -> dict:
        """导入完成后跑一遍：
        1. 从 DB 拉这个 person 的全量聊天（按时间排序）
        2. build_persona_6layer（注意它读 m.get("text")，要归一化）
        3. extract_family_context（读 m.get("content")）
        4. occupation/birthday 正则提取（只看 received=对方说的话）
        5. 写 data/persons/<id>/persona_extraction.json
        6. UPDATE persons SET occupation/birthday（仅当原值为 NULL/空 才写，不覆盖已有）
        """
        # 延迟导入，避免循环依赖
        from services.persona_analyzer import (
            build_persona_6layer, extract_family_context)

        # 1. 拉全量消息
        rows = self.db.fetch_all(
            "SELECT direction, content, created_at FROM chat_messages "
            "WHERE person_id=:pid ORDER BY created_at",
            {"pid": person_id}) or []

        # 2. 归一化：build_persona_6layer 读 "text"，extract_family_context 读 "content"
        msgs_norm = []
        received_texts = []
        sent_texts = []
        for r in rows:
            content = r.get("content") or ""
            msgs_norm.append({"text": content, "content": content,
                              "direction": r.get("direction", ""),
                              "created_at": r.get("created_at", "")})
            if r.get("direction") == "received":
                received_texts.append(content)
            elif r.get("direction") == "sent":
                sent_texts.append(content)

        result = {"person_id": person_id, "msg_count": len(rows),
                  "received_count": len(received_texts)}

        # 3. build_persona_6layer（只读前 200 条，函数内部已 slice）
        try:
            six = build_persona_6layer(person_id, msgs_norm)
            result["six_layer"] = six
        except Exception as e:
            result["six_layer_error"] = str(e)

        # 4. extract_family_context
        try:
            fam = extract_family_context(msgs_norm)
            result["family"] = fam
        except Exception as e:
            result["family_error"] = str(e)

        # 5. occupation/birthday 提取（聪明版：传全量消息做上下文推断）
        ob = _extract_occupation_birthday(received_texts, all_messages=msgs_norm)
        result["occupation_birthday"] = ob

        # 6. 写 data/persons/<id>/persona_extraction.json
        try:
            project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            person_dir = os.path.join(project_root, "data", "persons", person_id)
            os.makedirs(person_dir, exist_ok=True)
            out_path = os.path.join(person_dir, "persona_extraction.json")
            with open(out_path, "w", encoding="utf-8") as f:
                json.dump(result, f, ensure_ascii=False, indent=2)
            result["extraction_json"] = out_path
        except Exception as e:
            result["extraction_json_error"] = str(e)

        # 7. UPDATE persons（仅当原值为 NULL/空 才写，不覆盖已有数据）
        try:
            cur = self.db.fetch_one(
                "SELECT occupation, birthday, user_birthday FROM persons WHERE id=:pid",
                {"pid": person_id}) or {}
            new_occ = ob.get("occupation")
            new_bd = ob.get("birthday")
            new_user_bd = ob.get("user_birthday")
            upd_occ = cur.get("occupation") in (None, "")
            upd_bd = cur.get("birthday") in (None, "")
            upd_user_bd = cur.get("user_birthday") in (None, "")
            if new_occ and upd_occ:
                self.db.execute(
                    "UPDATE persons SET occupation=:occ, updated_at=datetime('now') "
                    "WHERE id=:pid", {"occ": new_occ, "pid": person_id})
                result["occupation_written"] = new_occ
            if new_bd and upd_bd:
                self.db.execute(
                    "UPDATE persons SET birthday=:bd, updated_at=datetime('now') "
                    "WHERE id=:pid", {"bd": new_bd, "pid": person_id})
                result["birthday_written"] = new_bd
            if new_user_bd and upd_user_bd:
                self.db.execute(
                    "UPDATE persons SET user_birthday=:ubd, updated_at=datetime('now') "
                    "WHERE id=:pid", {"ubd": new_user_bd, "pid": person_id})
                result["user_birthday_written"] = new_user_bd
        except Exception as e:
            result["update_persons_error"] = str(e)

        # R7: 性别自动识别——对方(received)→persons.gender；用户本人(sent)→user_perspective_gender；仅空才写
        try:
            other_gender = _infer_gender(received_texts)
            user_gender = _infer_gender(sent_texts)
            gcur = self.db.fetch_one(
                "SELECT gender, user_perspective_gender FROM persons WHERE id=:pid",
                {"pid": person_id}) or {}
            if other_gender and gcur.get("gender") in (None, ""):
                self.db.execute(
                    "UPDATE persons SET gender=:g, updated_at=datetime('now') WHERE id=:pid",
                    {"g": other_gender, "pid": person_id})
                result["gender_written"] = other_gender
            if user_gender and gcur.get("user_perspective_gender") in (None, ""):
                self.db.execute(
                    "UPDATE persons SET user_perspective_gender=:g, updated_at=datetime('now') WHERE id=:pid",
                    {"g": user_gender, "pid": person_id})
                result["user_perspective_gender_written"] = user_gender
        except Exception as e:
            result["gender_error"] = str(e)

        logger.info("导入后画像提取: person=%s occ=%s bd=%s",
                    person_id, ob.get("occupation"), ob.get("birthday"))
        return result
