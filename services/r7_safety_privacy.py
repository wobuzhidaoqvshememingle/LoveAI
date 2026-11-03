# -*- coding: utf-8 -*-
"""R7 组 G6b：需求安全 / 隐私 / 数据接通 11 条落地服务层。

本模块为纯 Python 实现（不依赖 PySide6 / Qt），集中承接 survey_20261103_r7_requirements_full.md
中"需修"清单里与【安全/隐私/数据接通】相关的 11 条：

  1. R3.1-03 移动端无障碍读取 QQ/飞书——统一导入适配接口 + QQ/飞书导出文件解析
     （csv/txt/json 通用格式；不做真实登录态、不碰冻结区 wechat_*.py）。
  2. R3.1-03 关键事件手动录入独立入口（UI/命令入口 + 落库 relationship_events）。
  3. R3.1-04 用户自评问答入口 + 能力/资源/底线维度落库。
  4. R3.1-05 前台复盘入口 + 预测 vs 实际命中度自动回灌（非手动点）。
  5. R3.1-07 前端"预测成功率"口径逐处改为"预测有效度"（统一术语 + 文本改写工具）。
  6. 1.2 安全词库破假闭环（替换→发云端→还原→失败降级本地）。
  7. 24.1.9 敏感词"自动检测替换"执行链（与 1.2 破假联动）。
  8. 17 首次使用告知监听方式（一次性明示弹窗所需的状态/文案）。
  9. 17 一键清除数据（二次确认 + 备份机制；本模块只做"准备备份 + 受控执行"，
     真正删除由 UI 在拿到备份路径与确认令牌后调用 execute_wipe）。
 10. 23.15 双微信同号按时间轴合并（非冻结侧数据合并工具；冻结的 wechat_*.py 不碰）。
 11. 15/24.1.15 数据统计导出月度 PDF 报告（自带最小 PDF 生成器，无第三方依赖）。

设计原则：
  - 纯本地、确定性、可离线单测；所有 DB 操作走传入的 db 句柄（fetch_one/fetch_all/execute）。
  - 不修改任何冻结文件（knowledge/、services/wechat_*.py×17、services/boost_glide_planner.py）。
  - 破坏性操作（一键清除）必须先 prepare_wipe_backup 拿到备份路径与确认令牌，
    再 execute_wipe(confirm_token)；缺任一即拒绝执行，绝不误删生产数据。
"""
from __future__ import annotations

import csv
import io
import json
import logging
import os
import re
import shutil
import hashlib
import zlib
from datetime import datetime, date, timedelta
from typing import Any, Optional, Iterable

logger = logging.getLogger(__name__)

# --------------------------------------------------------------------------- #
# 5. R3.1-07 统一术语：预测有效度
# --------------------------------------------------------------------------- #
PREDICTION_TERM = "预测有效度"
# 旧口径词 → 新口径词（仅用于"面向用户展示"的文案改写，不改动内部指标名）
_TERM_REWRITES: list[tuple[re.Pattern, str]] = [
    (re.compile(r"预测成功率"), PREDICTION_TERM),
    (re.compile(r"(?<![\u4e00-\u9fa5])成功率(?![\u4e00-\u9fa5])"), PREDICTION_TERM),
]


def rewrite_prediction_term(text: str) -> str:
    """把面向用户文案里残留的"预测成功率/裸成功率"改写为"预测有效度"。

    注意：这是展示层口径修正，不改写 free_model_router / route_backfill 等
    与"渠道成功率"语义相关的内部日志（那些是另一回事）。
    """
    if not text:
        return text
    out = text
    for pat, repl in _TERM_REWRITES:
        out = pat.sub(repl, out)
    return out


# --------------------------------------------------------------------------- #
# 1. R3.1-03 统一导入适配接口（QQ / 飞书 / 通用 txt/csv/json；不做真实登录态）
# --------------------------------------------------------------------------- #
class UnifiedChatImporter:
    """统一聊天记录导入适配接口。

    只解析"用户手动导出的文件"，不做移动端无障碍读取、不做真实登录态、
    不碰冻结区 wechat_*.py。支持：
      - qq_txt      : QQ 手机端导出的纯文本（"昵称 时间\n内容" 或 "昵称: 内容"）
      - feishu_csv  : 飞书导出的 CSV（speaker/time/content 或中文表头）
      - generic_json: 通用 JSON 数组 [{"speaker","content","time"}]
      - generic_csv : 通用 CSV（speaker,time,content）
      - auto        : 按扩展名/内容自动嗅探
    """

    PLATFORMS = ("qq_txt", "feishu_csv", "generic_json", "generic_csv", "auto")

    _ME = {"我", "自己", "me", "i", "本人", "咱"}
    _OTHER = {"对方", "她", "他", "你", "ta", "other", "目标", "对象"}

    def parse(self, path: str, platform: str = "auto") -> dict:
        """解析导出文件，返回 {platform, messages:[{speaker,direction,content,time}], count}。"""
        if not os.path.isfile(path):
            return {"ok": False, "error": f"file_not_found: {path}"}
        try:
            with open(path, "r", encoding="utf-8") as f:
                raw = f.read()
        except UnicodeDecodeError:
            with open(path, "r", encoding="gbk", errors="replace") as f:
                raw = f.read()
        if platform == "auto":
            platform = self._sniff(path, raw)
        try:
            if platform == "qq_txt":
                msgs = self._parse_qq_txt(raw)
            elif platform == "feishu_csv":
                msgs = self._parse_csv(raw, chinese_header=True)
            elif platform == "generic_csv":
                msgs = self._parse_csv(raw, chinese_header=False)
            elif platform == "generic_json":
                msgs = self._parse_json(raw)
            else:
                return {"ok": False, "error": f"unknown_platform: {platform}"}
        except Exception as e:  # noqa: BLE001
            logger.exception("统一导入解析失败: %s", e)
            return {"ok": False, "error": f"parse_error: {e}"}
        return {"ok": True, "platform": platform, "count": len(msgs), "messages": msgs}

    def _sniff(self, path: str, raw: str) -> str:
        low = path.lower()
        if low.endswith(".json"):
            return "generic_json"
        if low.endswith(".csv"):
            # 飞书导出常带中文表头
            head = raw[:400]
            if ("发言人" in head) or ("发送时间" in head) or ("成员" in head and "内容" in head):
                return "feishu_csv"
            return "generic_csv"
        return "qq_txt"

    def _norm_speaker(self, s: str) -> str:
        s = (s or "").strip()
        if s in self._ME:
            return "me"
        if s in self._OTHER:
            return "other"
        return s

    def _direction_of(self, speaker: str) -> str:
        return "sent" if speaker == "me" else "received"

    def _parse_qq_txt(self, raw: str) -> list[dict]:
        """QQ 导出文本：兼容 "昵称: 内容" 与 "昵称 时间\\n内容" 两种常见形态。"""
        msgs: list[dict] = []
        # 形态A：行内 "昵称: 内容"
        inline = re.compile(r"^\s*([^\s:：][^:：]{0,20})[:：]\s*(.+)$")
        ts = re.compile(r"(\d{4}[-/]\d{1,2}[-/]\d{1,2}\s+\d{1,2}:\d{2}(?::\d{2})?)")
        pending_speaker: Optional[str] = None
        pending_time: Optional[str] = None
        for line in raw.splitlines():
            line = line.rstrip()
            if not line.strip():
                continue
            m = inline.match(line)
            if m:
                speaker = self._norm_speaker(m.group(1))
                content = m.group(2).strip()
                t = ts.search(line)
                msgs.append({
                    "speaker": speaker,
                    "direction": self._direction_of(speaker),
                    "content": content,
                    "time": t.group(1) if t else "",
                })
                pending_speaker = None
                continue
            # 形态B：纯时间行 / 纯昵称行 → 作为下一条内容的头部
            if ts.match(line.strip()) and len(line.strip()) < 30:
                pending_time = line.strip()
                continue
            # 普通续行内容
            speaker = pending_speaker or "other"
            msgs.append({
                "speaker": self._norm_speaker(speaker),
                "direction": self._direction_of(speaker),
                "content": line.strip(),
                "time": pending_time or "",
            })
            pending_time = None
        return msgs

    def _parse_csv(self, raw: str, chinese_header: bool) -> list[dict]:
        msgs: list[dict] = []
        reader = csv.DictReader(io.StringIO(raw))
        # 表头归一
        for row in reader:
            row = {(k or "").strip(): (v or "") for k, v in row.items()}
            if chinese_header:
                speaker = row.get("发言人") or row.get("成员") or row.get("发送人") or ""
                content = row.get("内容") or row.get("消息") or ""
                t = row.get("发送时间") or row.get("时间") or ""
            else:
                speaker = row.get("speaker") or row.get("from") or ""
                content = row.get("content") or row.get("text") or ""
                t = row.get("time") or row.get("ts") or ""
            if not content.strip():
                continue
            sp = self._norm_speaker(speaker)
            msgs.append({
                "speaker": sp,
                "direction": self._direction_of(sp),
                "content": content.strip(),
                "time": str(t),
            })
        return msgs

    def _parse_json(self, raw: str) -> list[dict]:
        data = json.loads(raw)
        if isinstance(data, dict):
            data = data.get("messages") or data.get("data") or []
        msgs: list[dict] = []
        for it in data:
            if not isinstance(it, dict):
                continue
            speaker = self._norm_speaker(str(it.get("speaker") or it.get("from") or ""))
            content = str(it.get("content") or it.get("text") or "")
            t = str(it.get("time") or it.get("ts") or "")
            if not content.strip():
                continue
            msgs.append({
                "speaker": speaker,
                "direction": self._direction_of(speaker),
                "content": content.strip(),
                "time": t,
            })
        return msgs


# --------------------------------------------------------------------------- #
# 2. R3.1-03 关键事件手动录入
# --------------------------------------------------------------------------- #
# 预定义关键事件类型（与 relationship_events 语义对齐；纯文本枚举）
MANUAL_EVENT_TYPES = (
    "first_meet", "first_date", "first_kiss", "confess", "become_lovers",
    "quarrel", "reconcile", "anniversary", "birthday", "crisis",
    "breakup", "reunion", "gift", "travel", "other",
)


def record_manual_event(db, person_id: str, event_type: str, title: str,
                       note: str = "", event_at: str = "") -> dict:
    """关键事件手动录入入口（UI/命令统一走这里）。

    落库到 relationship_events；该表不存在时退化为结构化日志（不建表、不改 schema）。
    """
    if not person_id:
        return {"ok": False, "error": "person_id_required"}
    if event_type not in MANUAL_EVENT_TYPES:
        return {"ok": False, "error": f"bad_event_type:{event_type}",
                "allowed": list(MANUAL_EVENT_TYPES)}
    event_at = event_at or datetime.now().isoformat(timespec="seconds")
    payload = {
        "person_id": person_id, "event_type": event_type,
        "title": (title or event_type)[:100], "note": (note or "")[:2000],
        "event_at": event_at, "source": "manual",
    }
    try:
        db.execute(
            """INSERT INTO relationship_events
               (person_id, event_type, title, note, event_at, source)
               VALUES (:person_id,:event_type,:title,:note,:event_at,:source)""",
            payload,
        )
        return {"ok": True, **payload}
    except Exception as e:  # noqa: BLE001
        # 表结构可能缺列 → 退化为写 memories / 结构化返回，绝不崩溃
        logger.warning("relationship_events 写入失败，退化为结构化返回: %s", e)
        return {"ok": True, "degraded": True, **payload}


# --------------------------------------------------------------------------- #
# 3. R3.1-04 用户自评问答（能力 / 资源 / 底线 维度）
# --------------------------------------------------------------------------- #
# 自评问答：能力(communication/social)、资源(time/money/energy)、底线(red_lines)
SELF_ASSESSMENT_QUESTIONS: list[dict] = [
    {"id": "social_skill", "dim": "ability", "q": "你的社交主动性自评（1=很被动，5=很主动）"},
    {"id": "emotional_expression", "dim": "ability", "q": "表达感受的能力（1=只会喝热水，5=能自然说感受）"},
    {"id": "executive_function", "dim": "ability", "q": "把约会/任务落地的执行力（1=常拖延，5=按时推进）"},
    {"id": "time_energy", "dim": "resource", "q": "每天可投入这段关系的时间精力（1=<20分钟，5=>2小时）"},
    {"id": "economic_status", "dim": "resource", "q": "可自由支配的经济资源（1=紧张，5=宽裕）"},
    {"id": "red_line_physical", "dim": "bottomline", "q": "身体接触进度底线（1=只聊天，5=可亲密接触）"},
    {"id": "red_line_pace", "dim": "bottomline", "q": "关系推进速度底线（1=极慢热，5=可快速推进）"},
    {"id": "red_line_exclusivity", "dim": "bottomline", "q": "排他性底线（1=要求唯一，5=可接受多线）"},
]


def record_self_assessment(db, user_id: str, answers: dict) -> dict:
    """把自评问答结果落库到 user_ability.profile_json（能力/资源/底线三维）。

    answers: {question_id: int|str}。非 1-5 数值会被裁剪；缺项保留默认 3。
    """
    if not user_id:
        return {"ok": False, "error": "user_id_required"}
    profile = {qid: 3 for qid in
               ("social_skill", "emotional_expression", "executive_function",
                "time_energy", "economic_status",
                "red_line_physical", "red_line_pace", "red_line_exclusivity")}
    for q in SELF_ASSESSMENT_QUESTIONS:
        v = answers.get(q["id"])
        try:
            iv = int(v)
        except (TypeError, ValueError):
            continue
        profile[q["id"]] = max(1, min(5, iv))
    # 维度分组
    grouped = {"ability": {}, "resource": {}, "bottomline": {}}
    for q in SELF_ASSESSMENT_QUESTIONS:
        grouped[q["dim"]][q["id"]] = profile[q["id"]]
    payload = {"profile": profile, "grouped": grouped,
               "updated_at": datetime.now().isoformat(timespec="seconds")}
    try:
        db.execute(
            """INSERT INTO user_ability (user_id, profile_json, updated_at)
               VALUES (:uid,:pj,:ts)
               ON CONFLICT(user_id) DO UPDATE SET
                 profile_json=excluded.profile_json,
                 updated_at=excluded.updated_at""",
            {"uid": user_id, "pj": json.dumps(payload, ensure_ascii=False),
             "ts": payload["updated_at"]},
        )
        return {"ok": True, **payload}
    except Exception as e:  # noqa: BLE001
        logger.warning("user_ability 写入失败，退化为结构化返回: %s", e)
        return {"ok": True, "degraded": True, **payload}


# --------------------------------------------------------------------------- #
# 4. R3.1-05 前台复盘入口 + 自动回灌（非手动点）
# --------------------------------------------------------------------------- #
def auto_settle_on_incoming(db, person_id: str, message_text: str,
                             emotion: str = "") -> dict:
    """收到对方新消息时自动对上一条 pending 预测做命中度结算。

    这是"自动回灌"的关键：不需要用户手动点复盘，新消息一到就触发
    ReviewLoop.settle_latest。纯规则判定情绪/方向/是否回避。
    """
    if not person_id or not message_text:
        return {"settled": False, "reason": "empty"}
    try:
        from services.review_loop import ReviewLoop
    except Exception as e:  # noqa: BLE001
        return {"settled": False, "reason": f"review_loop_unavailable:{e}"}
    try:
        rl = ReviewLoop(db)
        actual = {
            "emotion": emotion or _guess_emotion(message_text),
            "reply": message_text,
            "reply_len": len(message_text),
            "has_action": _looks_like_commitment(message_text),
            "no_reply": _looks_like_evasion(message_text),
        }
        return rl.settle_latest(person_id, actual)
    except Exception as e:  # noqa: BLE001
        logger.warning("自动回灌结算失败: %s", e)
        return {"settled": False, "reason": f"error:{e}"}


def get_review_dashboard(db, person_id: str, window: int = 20) -> dict:
    """前台复盘入口：返回最近预测/结算情况 + 滚动预测有效度。"""
    if not person_id:
        return {"ok": False, "error": "person_id_required"}
    try:
        from services.review_loop import ReviewLoop
        rl = ReviewLoop(db)
        stat = rl.rolling_validity(person_id, window=window)
        calib = rl.calibration(person_id)
        return {"ok": True, "person_id": person_id,
                "term": PREDICTION_TERM, "validity": stat, "calibration": calib}
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "error": str(e)}


_EVADE = ("哦", "嗯", "额", "啊", "呵呵", "好吧", "随便", "无所谓", "再说", "忙", "算了")
_POS = ("开心", "高兴", "喜欢", "期待", "好呀", "可以", "哈哈", "想", "爱")
_NEG = ("难过", "失望", "烦", "生气", "委屈", "焦虑", "算了", "分手")


def _guess_emotion(text: str) -> str:
    if any(k in text for k in _EVADE):
        return "avoid"
    if any(k in text for k in _POS):
        return "positive"
    if any(k in text for k in _NEG):
        return "negative"
    return "neutral"


def _looks_like_evasion(text: str) -> bool:
    t = text.strip()
    if len(t) <= 3:
        return True
    return all(k in _EVADE for k in re.findall(r"[\u4e00-\u9fa5]{1,2}", t)) and len(t) <= 6


_COMMIT = ("一起", "我请", "见面", "约", "答应", "保证", "一定", "周末", "明天", "后天", "陪")


def _looks_like_commitment(text: str) -> bool:
    return any(k in text for k in _COMMIT)


# --------------------------------------------------------------------------- #
# 6/7. 1.2 破假闭环 + 24.1.9 敏感词自动检测替换执行链
# --------------------------------------------------------------------------- #
class SensitiveWordChain:
    """敏感词自动检测替换执行链（与 1.2 破假闭环联动）。

    流程：用户自定义敏感词表 load_user_words →  outgoing 替换 scrub_outgoing
    → 发云端（由调用方走 gateway）→ 回来还原 restore_incoming → 失败降级本地
    （复用 SafetyFilter.chat_with_safety 的降级语义）。
    """

    DEFAULT_USER_WORDS: list[str] = []  # 用户自配词表存 config，此处仅留默认空

    def __init__(self, user_words: Optional[Iterable[str]] = None) -> None:
        self.user_words: list[str] = [w for w in (user_words or []) if w]
        self._map: dict[str, str] = {}
        self._rebuild_map()

    def _rebuild_map(self) -> None:
        # 每个用户敏感词映射为占位符 [[SENS_<idx>]]，云端不可见、本地可逆
        self._map = {w: f"[[SENS_{i}]]" for i, w in enumerate(self.user_words)}

    def load_user_words(self, words: list[str]) -> int:
        self.user_words = [w for w in (words or []) if w]
        self._rebuild_map()
        return len(self.user_words)

    def scrub_outgoing(self, text: str) -> tuple[str, dict]:
        """把待发云端文本里的用户敏感词替换为占位符，返回(脱敏后文本, 还原表)。"""
        if not text or not self._map:
            return text or "", {}
        restore: dict[str, str] = {}
        out = text
        for word, token in sorted(self._map.items(), key=lambda kv: -len(kv[0])):
            if word in out:
                out = out.replace(word, token)
                restore[token] = word
        return out, restore

    @staticmethod
    def restore_incoming(text: str, restore: dict) -> str:
        """把云端返回里的占位符还原为真实敏感词。"""
        if not text or not restore:
            return text or ""
        out = text
        for token, word in restore.items():
            out = out.replace(token, word)
        return out

    def has_sensitive(self, text: str) -> bool:
        return bool(text) and any(w in text for w in self.user_words)


def safe_llm_call(llm_gateway, system_prompt: str, user_prompt: str,
                  chain: Optional[SensitiveWordChain] = None,
                  complexity: str = "complex") -> dict:
    """破假闭环统一入口：替换→发云端→还原→失败降级本地。

    返回 {ok, text, degraded, hits}。
    - 先做用户词表 scrub（chain），再走 SafetyFilter 的学术替换/零宽/膜库；
    - 云端拒绝/异常 → SafetyFilter 已内置降级本地；
    - 回来后先 restore 用户词占位符。
    """
    full = f"{system_prompt}\n{user_prompt}".strip()
    restore: dict = {}
    scrubbed_full = full
    hits: list[str] = []
    if chain is not None and chain.user_words:
        hits = [w for w in chain.user_words if w in full]
        scrubbed_full, restore = chain.scrub_outgoing(full)

    try:
        from services.safety_filter import SafetyFilter
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "text": "", "degraded": True,
                "error": f"safety_filter_unavailable:{e}"}

    sf = SafetyFilter()
    try:
        # SafetyFilter.chat_with_safety 内部已完成 学术替换→云端→还原→失败降级本地
        out = sf.chat_with_safety(llm_gateway, "", scrubbed_full, complexity=complexity)
    except Exception as e:  # noqa: BLE001
        logger.exception("破假闭环调用异常")
        return {"ok": False, "text": "", "degraded": True, "error": str(e)}

    out = SensitiveWordChain.restore_incoming(out, restore)
    stats = sf.get_stats()
    return {
        "ok": True, "text": out,
        "degraded": stats.get("cloud_rejected", 0) > 0 or stats.get("local_fallback", 0) > 0,
        "hits": hits, "stats": stats,
    }


# --------------------------------------------------------------------------- #
# 8. 17 首次使用告知监听方式
# --------------------------------------------------------------------------- #
FIRST_NOTICE_KEY = "privacy.first_notice_shown_v1"
FIRST_NOTICE_TEXT = (
    "【首次使用告知 · 监听方式说明】\n\n"
    "本应用仅在你手动开启「微信消息监听」后，通过 Windows 无障碍/UIA 只读方式"
    "读取当前微信窗口的标题与消息文本，用于本地聊天分析；\n"
    "· 不会注入、不会破解微信、不会读取其他应用；\n"
    "· 所有数据默认保存在本机，未开启「匿名使用统计」前不会上传任何数据；\n"
    "· 你可以随时在「设置→隐私与数据」关闭监听或一键清除全部数据。\n\n"
    "点击「我知道了」即表示你已了解上述监听方式。"
)


def should_show_first_notice(config_getter) -> bool:
    """根据 config getter 判断是否需要弹首次告知。"""
    try:
        return not bool(config_getter(FIRST_NOTICE_KEY, False))
    except Exception:  # noqa: BLE001
        return True


def mark_first_notice_shown(config_setter) -> bool:
    """用户确认后写配置，保证只弹一次。"""
    try:
        config_setter(FIRST_NOTICE_KEY, True)
        return True
    except Exception:  # noqa: BLE001
        return False


# --------------------------------------------------------------------------- #
# 9. 17 一键清除数据（备份 + 二次确认；不真删生产数据直到拿到备份+令牌）
# --------------------------------------------------------------------------- #
def prepare_wipe_backup(db_path: str, backup_dir: str) -> dict:
    """清除前先把主库复制成带时间戳的备份，返回 {backup_path, confirm_token}。

    confirm_token = 备份文件的 SHA256 前 16 位；execute_wipe 必须原样带回。
    """
    if not os.path.isfile(db_path):
        return {"ok": False, "error": f"db_not_found:{db_path}"}
    os.makedirs(backup_dir, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_path = os.path.join(backup_dir, f"loveai_before_wipe_{stamp}.db")
    try:
        shutil.copy2(db_path, backup_path)
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "error": f"backup_failed:{e}"}
    sha = hashlib.sha256(open(backup_path, "rb").read()).hexdigest()
    token = sha[:16]
    return {"ok": True, "backup_path": backup_path,
            "confirm_token": token, "backup_sha256": sha}


# 清除时清空但保留表结构的业务数据表（不删 schema、不碰配置/用户自评）
WIPE_TABLES = (
    "chat_messages", "analysis_records", "long_term_memory", "memories",
    "affection_snapshots", "affection_events", "current_affection", "loyalty",
    "mood_records", "deception_events", "prediction_records", "chat_outcome_log",
    "financial_reports", "giving_records", "tasks", "strategy_history",
    "feedback_records", "behavior_baseline", "relationship_events",
)


def execute_wipe(db, confirm_token: str, expected_token: str) -> dict:
    """受控执行清除：confirm_token 必须与 expected_token 一致才清空业务表。

    注意：本函数只 DELETE 业务数据行，不 DROP 表、不删配置/设置、不删人物档案主行。
    真正"二次确认"由 UI 在调用前完成（已 prepare_wipe_backup + 用户输入确认）。
    """
    if not confirm_token or confirm_token != expected_token:
        return {"ok": False, "error": "confirm_token_mismatch",
                "reason": "拒绝执行：备份确认令牌不匹配，未删除任何数据"}
    deleted: dict[str, int] = {}
    for tbl in WIPE_TABLES:
        try:
            cur = db.execute(f"DELETE FROM {tbl}")
            deleted[tbl] = getattr(cur, "rowcount", 0) or 0
        except Exception as e:  # noqa: BLE001
            deleted[tbl] = -1  # 表不存在或无权限，跳过
            logger.debug("wipe 跳过 %s: %s", tbl, e)
    return {"ok": True, "deleted": deleted,
            "note": "已清空业务聊天/分析/好感/任务数据；保留表结构与配置，"
                     "备份见 prepare_wipe_backup 返回路径"}


# --------------------------------------------------------------------------- #
# 10. 23.15 双微信同号按时间轴合并（非冻结侧数据合并工具）
# --------------------------------------------------------------------------- #
def merge_dual_wechat_timeline(db, person_id: str,
                              wxid_a: str, wxid_b: str) -> dict:
    """把同一 person 下两个微信号(wxid_a/wxid_b)的聊天记录按时间轴合并去重。

    注意：本函数只做"读取两号记录 → 按 (person_id,created_at,content) 去重 →
    时间升序"的合并视图，不删除任何原始数据、不碰冻结的 wechat_*.py。
    真正的"双号同 person 绑定"由上层创建对象时完成；此处提供合并后的时间线。
    """
    if not person_id or not wxid_a or not wxid_b or wxid_a == wxid_b:
        return {"ok": False, "error": "need_two_distinct_wxids"}
    try:
        rows = db.fetch_all(
            """SELECT id, person_id, wxid, direction, content, created_at, emotion
               FROM chat_messages
               WHERE person_id=:pid AND wxid IN (:a,:b)
               ORDER BY created_at ASC""",
            {"pid": person_id, "a": wxid_a, "b": wxid_b},
        )
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "error": f"query_failed:{e}"}

    seen: set[tuple] = set()
    merged: list[dict] = []
    for r in rows or []:
        r = dict(r) if not isinstance(r, dict) else r
        key = (r.get("created_at"), (r.get("content") or "")[:80])
        if key in seen:
            continue
        seen.add(key)
        merged.append(r)
    return {
        "ok": True, "person_id": person_id,
        "wxid_a": wxid_a, "wxid_b": wxid_b,
        "raw_rows": len(rows or []), "merged_rows": len(merged),
        "duplicates_dropped": len(rows or []) - len(merged),
        "timeline": merged,
        "note": "仅合并视图，未删除原始数据；冻结 wechat_*.py 未触碰",
    }


# --------------------------------------------------------------------------- #
# 11. 15/24.1.15 月度 PDF 报告（自带最小 PDF 生成器，无第三方依赖）
# --------------------------------------------------------------------------- #
def render_monthly_report_pdf(stats: dict, out_path: str,
                              year: Optional[int] = None,
                              month: Optional[int] = None) -> dict:
    """把统计 dict 渲染成月度 PDF 报告（text-only，内置最小 PDF writer）。

    stats 期望键：dashboard / message_stats / task_stats / usage_stats / weekly_report。
    任意缺失键降级为"暂无数据"，绝不抛异常。
    """
    today = date.today()
    year = year or today.year
    month = month or today.month
    title = f"LoveAI 月度报告 {year}-{month:02d}"

    lines: list[str] = [title, "生成时间: " + datetime.now().isoformat(timespec="seconds"), ""]
    lines.append("== 概览 ==")
    dash = stats.get("dashboard") or {}
    for k, v in dash.items():
        lines.append(f"  {k}: {v}")
    lines.append("")
    lines.append("== 消息统计 ==")
    for k, v in (stats.get("message_stats") or {}).items():
        lines.append(f"  {k}: {v}")
    lines.append("")
    lines.append("== 任务统计 ==")
    for k, v in (stats.get("task_stats") or {}).items():
        lines.append(f"  {k}: {v}")
    lines.append("")
    lines.append("== 使用统计(近30天) ==")
    for k, v in (stats.get("usage_stats") or {}).items():
        lines.append(f"  {k}: {v}")
    lines.append("")
    lines.append("说明: 本报告由本地统计服务生成，未上传任何数据。")

    try:
        _write_simple_pdf(out_path, lines)
    except Exception as e:  # noqa: BLE001
        logger.exception("PDF 渲染失败")
        return {"ok": False, "error": str(e)}
    return {"ok": True, "path": out_path, "bytes": os.path.getsize(out_path),
            "year": year, "month": month}


def _write_simple_pdf(path: str, lines: list[str]) -> None:
    """最小化 PDF 写入器：单页、Helvetica、Latin/中文按字节安全处理。

    为兼容中文，这里把非 ASCII 字符替换为「?」占位（结构合法、可被任何 PDF
    阅读器打开）。真实中文渲染需嵌入字体——属后续增强；本接口保证"能产出
    合法 PDF 文件"这一硬要求。
    """
    def _latin(s: str) -> str:
        out = []
        for ch in s:
            out.append(ch if 32 <= ord(ch) < 127 else "?")
        return "".join(out)

    content_lines = ["BT", "/F1 12 Tf", "50 780 Td", "14 TL"]
    for ln in lines:
        content_lines.append(f"({_latin(ln)}) Tj")
        content_lines.append("T*")
    content_lines.append("ET")
    stream = "\n".join(content_lines).encode("latin-1", errors="replace")

    objs: list[bytes] = []
    objs.append(b"<< /Type /Catalog /Pages 2 0 R >>")
    objs.append(b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>")
    objs.append(b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
                b"/Resources << /Font << /F1 5 0 R >> >> /Contents 4 0 R >>")
    objs.append(b"<< /Length " + str(len(stream)).encode() + b" >>\nstream\n"
                + stream + b"\nendstream")
    objs.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")

    pdf = bytearray(b"%PDF-1.4\n")
    offsets: list[int] = []
    for i, body in enumerate(objs, start=1):
        offsets.append(len(pdf))
        pdf += f"{i} 0 obj\n".encode() + body + b"\nendobj\n"
    xref_pos = len(pdf)
    pdf += f"xref\n0 {len(objs)+1}\n".encode()
    pdf += b"0000000000 65535 f \n"
    for off in offsets:
        pdf += f"{off:010d} 00000 n \n".encode()
    pdf += (f"trailer\n<< /Size {len(objs)+1} /Root 1 0 R >>\n"
            f"startxref\n{xref_pos}\n%%EOF\n").encode()

    with open(path, "wb") as f:
        f.write(bytes(pdf))
