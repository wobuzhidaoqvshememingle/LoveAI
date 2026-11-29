# -*- coding: utf-8 -*-
"""G09 F3：F-D 画像/记忆/人物/会话诊断/代聊上下文/奖章/照片/财务/经期心情/冷启动下沉。

本文件由 app/service_facade.py 委托壳调用；行为与原类方法逐字等价（AST 体比对）。
"""
import json
import os
import re
import uuid
import logging
from typing import Any, Optional

from services import role_guard
from services import degraded_events

logger = logging.getLogger(__name__)


# === person_crud_group ===
def list_persons(facade, role: str = "task_object") -> dict:
    """返回人物列表。

    R-0263/R-0264：默认只返 task_object；corpus/test 须显式传 role='corpus'/'test'
    才读取（只读对话数据，本入口只 SELECT，禁止回写 emotion/relation_metrics/profile/tasks）。
    迁移前（无 data_role 列）退回 is_active=1 旧规则；非 task_object 入口返回空。
    """
    try:
        if not facade._db:
            return {"ok": True, "data": []}
        if role not in ("task_object", "corpus", "test"):
            return {"ok": False, "error": f"unknown_role:{role}"}
        if role_guard.has_role_column(facade._db):
            rows = facade._db.fetch_all(
                "SELECT * FROM persons WHERE data_role = :role ORDER BY updated_at DESC",
                {"role": role},
            )
        elif role == "task_object":
            rows = facade._db.fetch_all(
                "SELECT * FROM persons WHERE is_active = 1 ORDER BY updated_at DESC"
            )
        else:
            rows = []
        active_id = facade._get_active_person_id()
        return {"ok": True, "data": {"persons": rows, "active_person_id": active_id}}
    except Exception as e:
        logger.exception("list_persons 失败")
        return {"ok": False, "error": str(e)}


def get_person(facade, person_id: str) -> dict:
    """返回单个对象详情。"""
    try:
        if not person_id:
            return {"ok": False, "error": "person_id 不能为空"}
        row = facade._db.fetch_one("SELECT * FROM persons WHERE id = :id", {"id": person_id})
        if not row:
            return {"ok": False, "error": "对象不存在"}
        return {"ok": True, "data": row}
    except Exception as e:
        logger.exception("get_person 失败: id=%s", person_id)
        return {"ok": False, "error": str(e)}


def create_person(facade, data_json: str) -> dict:
    """创建新对象。data_json 为人物字段的 JSON 字符串。"""
    try:
        data = json.loads(data_json) if data_json else {}
        # R-0266 多对象闸：off 且已有 task_object 时拒绝，错误码 multi_object_off，
        # 不得静默放行（策略判定在 services.multi_object_policy）
        try:
            from services.multi_object_policy import can_add_task_object
            _allowed, _reason = can_add_task_object(facade._config, facade._db)
            if not _allowed:
                return {"ok": False, "error_code": "multi_object_off",
                        "error": _reason or "多对象已关闭，当前只允许一个任务对象"}
        except Exception as _ge:
            logger.warning("create_person 多对象闸检查失败（放行一次）: %s", _ge)
        person_id = data.get("id") or f"person_{uuid.uuid4().hex[:12]}"
        facade._db.execute(
            """INSERT INTO persons
               (id, nickname, wechat_nickname, gender, birthday, occupation,
                relationship_stage, soul_path, portrait_path, user_perspective_gender, is_active, data_role)
               VALUES (:id, :nickname, :wechat_nickname, :gender, :birthday, :occupation,
                       :relationship_stage, :soul_path, :portrait_path, :user_perspective_gender, 1, 'task_object')""",
            {
                "id": person_id,
                "nickname": data.get("nickname", ""),
                "wechat_nickname": data.get("wechat_nickname", ""),
                "gender": data.get("gender", "unknown"),
                "birthday": data.get("birthday", ""),
                "occupation": data.get("occupation", ""),
                "relationship_stage": data.get("relationship_stage", 0),
                "soul_path": data.get("soul_path", ""),
                "portrait_path": data.get("portrait_path", ""),
                "user_perspective_gender": data.get("user_perspective_gender", ""),
            },
        )
        # 初始化好感度默认值
        facade._db.execute(
            """INSERT OR IGNORE INTO current_affection (person_id, scores_json, total_score)
               VALUES (:pid, :scores, 50.0)""",
            {"pid": person_id, "scores": json.dumps({}, ensure_ascii=False)},
        )
        logger.info("创建对象: %s (%s)", person_id, data.get("nickname"))
        # H2/H4：手动建人后同样唤醒桥接网（星图 add_node + PROFILE_UPDATED）
        try:
            facade._graph_ensure_node(person_id, nickname=data.get("nickname", ""))
            from services.event_bus import PROFILE_UPDATED
            facade._emit_event(PROFILE_UPDATED, {
                "person_id": person_id, "layer": "manual_create",
                "evidence_count": 0})
        except Exception as _e:
                logger.warning("create_person 降级吞异常: %s", _e)
        return {"ok": True, "data": {"id": person_id}}
    except Exception as e:
        logger.exception("create_person 失败")
        return {"ok": False, "error": str(e)}


def update_person(facade, person_id: str, data_json: str) -> dict:
    """更新对象字段。"""
    try:
        if not person_id:
            return {"ok": False, "error": "person_id 不能为空"}
        data = json.loads(data_json) if data_json else {}
        allowed = {"nickname", "wechat_nickname", "gender", "birthday", "occupation",
                   "relationship_stage", "soul_path", "portrait_path", "user_perspective_gender"}
        sets = []
        params: dict[str, Any] = {"id": person_id}
        for k, v in data.items():
            if k in allowed:
                sets.append(f"{k} = :{k}")
                params[k] = v
        if not sets:
            return {"ok": False, "error": "没有可更新的字段"}
        sets.append("updated_at = datetime('now')")
        sql = f"UPDATE persons SET {', '.join(sets)} WHERE id = :id"
        facade._db.execute(sql, params)
        return {"ok": True, "data": {"id": person_id, "updated": list(data.keys())}}
    except Exception as e:
        logger.exception("update_person 失败: id=%s", person_id)
        return {"ok": False, "error": str(e)}


def update_person_profile(facade, person_id: str, data) -> dict:
    """人物档案页保存：基本信息 + 心理学侧写 + SOUL 文本。

    data 为 JS 传入的对象（QVariant→dict），字段：
    name/gender/age/occupation/note/mbti/big_five/attachment/comm_style/soul_text。
    persons 表缺少的列在此防御性 ALTER 补齐；soul_text 同时 best-effort 写入
    数字分身的 SOUL.md。
    """
    try:
        pid = person_id or facade._get_active_person_id()
        if not pid:
            return {"ok": False, "error": "没有可保存的对象"}
        if isinstance(data, str):
            data = json.loads(data)
        if not isinstance(data, dict):
            return {"ok": False, "error": "档案数据格式错误"}

        # 防御性补列（SQLite 无 ADD COLUMN IF NOT EXISTS，重复添加会报错，忽略即可）
        extra_cols = {
            "age": "INTEGER", "note": "TEXT", "mbti": "TEXT",
            "big_five": "TEXT", "attachment": "TEXT",
            "comm_style": "TEXT", "soul_text": "TEXT",
        }
        for col, decl in extra_cols.items():
            try:
                facade._db.execute(f"ALTER TABLE persons ADD COLUMN {col} {decl}", {})
            except Exception as _e:
                # 列已存在属预期（重复添加报错忽略）；非重复列异常留痕
                if "duplicate column" not in str(_e).lower():
                    logger.warning("ALTER TABLE persons 补列 %s 失败: %s", col, _e)

        field_map = {
            "name": "nickname", "gender": "gender", "age": "age",
            "occupation": "occupation", "note": "note", "mbti": "mbti",
            "big_five": "big_five", "attachment": "attachment",
            "comm_style": "comm_style", "soul_text": "soul_text",
        }
        sets = []
        params: dict[str, Any] = {"id": pid}
        for js_key, col in field_map.items():
            if js_key in data and data[js_key] is not None:
                sets.append(f"{col} = :{col}")
                params[col] = data[js_key]
        if sets:
            sets.append("updated_at = datetime('now')")
            facade._db.execute(
                f"UPDATE persons SET {', '.join(sets)} WHERE id = :id", params
            )

        # best-effort：SOUL 文本写入数字分身 SOUL.md
        soul_text = data.get("soul_text")
        if soul_text:
            try:
                from services import runtime_paths as _rp
                soul_dir = os.path.join(_rp.writable_data_dir(), "persons", pid)
                os.makedirs(soul_dir, exist_ok=True)
                soul_path = os.path.join(soul_dir, "SOUL.md")
                with open(soul_path, "w", encoding="utf-8") as fh:
                    fh.write(str(soul_text))
                # F-R2-12：DB 只存相对路径（相对 writable_data_dir），读取点再解析回绝对，
                # 避免写死 F:\ 绝对路径在目录迁移/打包后失效。
                soul_rel = os.path.join("persons", pid, "SOUL.md")
                facade._db.execute(
                    "UPDATE persons SET soul_path = :p WHERE id = :id",
                    {"p": soul_rel, "id": pid},
                )
            except Exception:
                logger.exception("写入 SOUL.md 失败（不影响档案保存）")

        return {"ok": True, "data": {"id": pid}}
    except Exception as e:
        logger.exception("update_person_profile 失败: id=%s", person_id)
        return {"ok": False, "error": str(e)}


def generate_person_profile(facade, person_id: str) -> dict:
    """从聊天记录自动生成人物档案（SOUL.md + personality.json）。

    读取该人物最近50条聊天记录作为样本，调用 LLM 生成：
    - SOUL.md：人格描述、说话风格、行为模式
    - personality.json：16维人格数值

    Args:
        person_id: 人物ID

    Returns:
        {ok, soul, personality, message_count}
    """
    try:
        db = facade.services.get("db")
        if not db:
            return {"ok": False, "error": "数据库未初始化"}

        person = db.fetch_one("SELECT * FROM persons WHERE id=:id", {"id": person_id})
        if not person:
            return {"ok": False, "error": f"人物不存在: {person_id}"}

        # 读取最近50条聊天记录作为样本
        messages = db.fetch_all(
            "SELECT direction, content, created_at FROM chat_messages "
            "WHERE person_id=:pid AND msg_type='text' ORDER BY id DESC LIMIT 50",
            {"pid": person_id}
        )
        if not messages:
            return {"ok": False, "error": "该人物暂无聊天记录，请先导入聊天记录"}

        # 拼装聊天样本
        samples = []
        for m in reversed(messages):
            sender = "对方" if m["direction"] == "received" else "我"
            samples.append(f"[{m['created_at']}] {sender}: {m['content']}")
        chat_samples = "\n".join(samples)

        # 创建 digital_twin 并生成档案
        factory = facade.services.get("digital_twin_factory")
        if not factory:
            return {"ok": False, "error": "数字分身服务未初始化"}

        twin = factory(person_id)
        if not twin:
            return {"ok": False, "error": "数字分身创建失败"}

        basic_info = {
            "nickname": person.get("nickname", ""),
            "gender": person.get("gender", ""),
            "occupation": person.get("occupation", ""),
            "age": "",
        }

        result = twin.generate_profile(basic_info, chat_samples=chat_samples)
        logger.info("生成人物档案 %s: soul=%d字, personality keys=%d, 样本=%d条",
                    person_id, len(result.get("soul", "")),
                    len(result.get("personality", {})), len(messages))

        return {"ok": True, "data": {
            "soul": result.get("soul", ""),
            "personality": result.get("personality", {}),
            "message_count": len(messages),
        }}
    except Exception as e:
        logger.exception("generate_person_profile 失败: id=%s", person_id)
        return {"ok": False, "error": str(e)}


def delete_person(facade, person_id: str) -> dict:
    """软删除对象（is_active=0）。"""
    try:
        if not person_id:
            return {"ok": False, "error": "person_id 不能为空"}
        facade._db.execute(
            "UPDATE persons SET is_active = 0, updated_at = datetime('now') WHERE id = :id",
            {"id": person_id},
        )
        # 如果删的是当前激活对象，清空激活态
        if facade._get_active_person_id() == person_id:
            facade._db.execute("DELETE FROM settings WHERE key = 'active_person_id'")
        return {"ok": True, "data": {"id": person_id}}
    except Exception as e:
        logger.exception("delete_person 失败: id=%s", person_id)
        return {"ok": False, "error": str(e)}


def switch_person(facade, person_id: str) -> dict:
    """切换当前对象，触发 person_switched 信号。"""
    try:
        if not person_id:
            return {"ok": False, "error": "person_id 不能为空"}
        row = facade._db.fetch_one("SELECT * FROM persons WHERE id = :id AND is_active = 1",
                                 {"id": person_id})
        if not row:
            return {"ok": False, "error": "对象不存在或已删除"}
        facade._set_active_person_id(person_id)
        # F-R2-1：切人成功后重置 game_system 全局单例，
        # 下次 get_game_system() 会按新的 active_person_id 重新 load_from_db，
        # 避免 llm_gateway 注入的 get_dialogue_context() 仍是旧人分数。
        try:
            from services.game_system import reset_game_system as _reset_game_system
            _reset_game_system()
        except Exception:
            logger.warning("switch_person 重置 game_system 单例失败（忽略）", exc_info=True)
        payload = {"person_id": person_id, "nickname": row.get("nickname", "")}
        facade.signals.person_switched.emit(payload)
        logger.info("切换对象 -> %s (%s)", person_id, row.get("nickname"))
        return {"ok": True, "data": payload}
    except Exception as e:
        logger.exception("switch_person 失败: id=%s", person_id)
        return {"ok": False, "error": str(e)}


def get_active_person(facade) -> dict:
    """返回当前激活对象的完整信息。"""
    try:
        pid = facade._get_active_person_id()
        if not pid:
            return {"ok": True, "data": {"person": None}}
        row = facade._db.fetch_one("SELECT * FROM persons WHERE id = :id", {"id": pid})
        return {"ok": True, "data": {"person": row, "active_person_id": pid}}
    except Exception as e:
        logger.exception("get_active_person 失败")
        return {"ok": False, "error": str(e)}


def _get_active_person_id(facade) -> str | None:
    """从 settings 表读取当前激活的 person_id。"""
    if not facade._db:
        return None
    row = facade._db.fetch_one(
        "SELECT value FROM settings WHERE key = 'active_person_id'"
    )
    return row["value"] if row else None


def _set_active_person_id(facade, person_id: str) -> None:
    """写入当前激活的 person_id 到 settings 表。"""
    if not facade._db:
        return
    facade._db.execute(
        "INSERT OR REPLACE INTO settings (key, value, updated_at) VALUES ('active_person_id', :v, datetime('now'))",
        {"v": person_id},
    )



# === session_diag_group ===
def get_self_study_log(facade, limit: int = 10) -> dict:
    """R7-G7g：self_study_log 最新 N 条（人物档案页只读面板数据源）。
    fail-soft：表不存在/空表/异常 → ok=True 且 data=[]（UI 显示"暂无自学记录"）。
    """
    try:
        if facade._db is None:
            return {"ok": True, "data": []}
        rows = facade._db.fetch_all(
            "SELECT created_at, gap_type, gap_detail, search_query,"
            " search_results_json, summary, confidence, used_count"
            " FROM self_study_log ORDER BY id DESC LIMIT :lim",
            {"lim": int(limit)})
        out = []
        for r in rows:
            try:
                res = json.loads(r["search_results_json"] or "[]")
            except (json.JSONDecodeError, TypeError):
                res = []
            out.append({
                "created_at": r["created_at"],
                "gap_type": r["gap_type"],
                "gap_detail": r["gap_detail"],
                "search_query": r["search_query"],
                "summary": r["summary"],
                "confidence": r["confidence"],
                "used_count": r["used_count"],
                "results": res if isinstance(res, list) else [],
            })
        return {"ok": True, "data": out}
    except Exception:
        logger.exception("get_self_study_log 失败 limit=%s", limit)
        return {"ok": True, "data": []}


def get_chat_messages(facade, person_id: str, limit: int = 50) -> dict:
    """获取指定人物的最近聊天记录（按时间倒序）。

    Args:
        person_id: 人物ID
        limit: 返回条数，默认50

    Returns:
        消息列表，每条包含 id/person_id/direction/content/created_at
    """
    try:
        pid = person_id or facade._get_active_person_id()
        if not pid:
            return {"ok": True, "data": {"messages": [], "count": 0}}
        db = facade.services.get("db")
        if not db:
            return {"ok": False, "error": "数据库未初始化"}
        rows = db.fetch_all(
            "SELECT id, person_id, direction, content, msg_type, created_at "
            "FROM chat_messages WHERE person_id = :pid "
            "ORDER BY created_at DESC LIMIT :lim",
            {"pid": pid, "lim": int(limit)}
        )
        messages = []
        for r in rows:
            messages.append({
                "id": r["id"],
                "person_id": r["person_id"],
                "direction": r["direction"],
                "content": r["content"],
                "msg_type": r["msg_type"],
                "created_at": r["created_at"],
            })
        # 倒序返回（最新的在最后，符合聊天阅读习惯）
        messages.reverse()
        return {"ok": True, "data": {"messages": messages, "count": len(messages)}}
    except Exception as e:
        logger.exception("get_chat_messages 失败")
        return {"ok": False, "error": str(e)}


def summarize_conversation(facade, person_id: str = "", limit: int = 2000,
                           window: str = "all") -> dict:
    """历史对话 AI 总结：把某个联系人的长期记录压成一份关系总览。

    与 analyze_chat（只吃「当前这一段」）不同，这里读的是库里已有的长期历史：
    分段 → 每段摘要 → 跨段合并。没有可用 LLM 时降级成统计摘要并标 degraded。

    Returns:
        {"ok": bool, "data": {person_id, degraded, stats, stages, summary}, "error": ...}
    """
    try:
        pid = person_id or facade._get_active_person_id() or ""
        if not pid:
            return {"ok": False, "error": "未选择联系人（person_id 为空）"}
        db = facade.services.get("db")
        if db is None:
            return {"ok": False, "error": "数据库未初始化"}
        llm = facade.services.get("llm")
        from services.conversation_summary import summarize_conversation as _sum
        res = _sum(db=db, llm_gateway=llm, person_id=pid, limit=limit,
                   window=window)
        if not res.get("ok"):
            return {"ok": False, "error": res.get("error") or "总结失败"}
        # 摘要层回填：总结不只落 conversation_summaries，也压一条进记忆 summary 层，
        # 供后续对话读取侧按保留率/预算注入，而不是每次重读全部聊天记录。
        try:
            mem = facade.services.get("memory")
            if mem is not None and hasattr(mem, "add_summary"):
                def _clip(value, limit: int = 70) -> str:
                    if isinstance(value, list):
                        value = "；".join(str(x) for x in value if str(x).strip())
                    text = " ".join(str(value or "").split())
                    return text[:limit]
                bits = []
                arc = _clip(res.get("arc") or "、".join(res.get("nodes") or []))
                if arc:
                    bits.append("脉络：" + arc)
                for key, label in (("current", "现状"), ("change", "变化")):
                    val = _clip(res.get(key))
                    if val:
                        bits.append(f"{label}：{val}")
                risks = _clip(res.get("risks"))
                if risks:
                    bits.append("风险：" + risks)
                nxt = _clip(res.get("next"))
                if nxt:
                    bits.append("下一步：" + nxt)
                if bits:
                    mem.add_summary(pid, "；".join(bits)[:300], importance=0.7)
        except Exception:
            logger.debug("摘要层回填失败（不影响总结主流程）", exc_info=True)
        return {"ok": True, "data": res}
    except Exception as e:
        logger.exception("summarize_conversation 失败")
        return {"ok": False, "error": str(e)}


def index_chat_records(facade, person_id: str = "") -> dict:
    """工单A：把 loveai.db.chat_messages 灌入独立 FTS 索引（chat_search.db）。

    触发点：启动后台播种（app\application.py chat-index-seed）之外，
    可由 UI/控制台手动重灌；幂等，连跑行数不增长。
    """
    try:
        rag = facade._rag
        if rag is None:
            return {"ok": False, "error": "RAG服务未初始化"}
        db = facade.services.get("db")
        src = getattr(db, "db_path", None) if db is not None else None
        n = rag.index_chat_messages(source_db_path=src or None,
                                    person_id=person_id or None)
        return {"ok": True, "data": {"indexed": n}}
    except Exception as e:
        logger.exception("index_chat_records 失败")
        return {"ok": False, "error": str(e)}


def list_conversation_summaries(facade, person_id: str = "", limit: int = 20) -> dict:
    """回看：列出已落库的对话总结（按人可过滤，倒序）。

    工单A：总结落 conversation_summaries 表后，由本方法提供回看列表。
    """
    try:
        db = facade.services.get("db")
        if db is None:
            return {"ok": False, "error": "数据库未初始化"}
        from services.conversation_summary import list_conversation_summaries as _list
        pid = person_id or facade._get_active_person_id() or None
        rows = _list(db=db, person_id=pid, limit=limit)
        return {"ok": True, "data": {"summaries": rows, "count": len(rows)}}
    except Exception as e:
        logger.exception("list_conversation_summaries 失败")
        return {"ok": False, "error": str(e)}


def get_conversation_summary(facade, summary_id: int) -> dict:
    """回看：取单份对话总结全文（含 stages/stats/full_json）。"""
    try:
        db = facade.services.get("db")
        if db is None:
            return {"ok": False, "error": "数据库未初始化"}
        from services.conversation_summary import get_conversation_summary as _get
        row = _get(db=db, summary_id=summary_id)
        if row is None:
            return {"ok": False, "error": "总结不存在"}
        return {"ok": True, "data": row}
    except Exception as e:
        logger.exception("get_conversation_summary 失败")
        return {"ok": False, "error": str(e)}


def get_diagnostic_report(facade, person_id: str) -> dict:
    """前台查看 18 部分人物诊断报告（缓存优先；数据不足时后端返回 insufficient，
    前端做「未校准/待观察」兜底，不报错、不做去留建议）。"""
    try:
        from services import diagnostic_report as _dr
        pid = person_id or facade._get_active_person_id()
        if not pid:
            return {"ok": False, "error": "未选择对象"}
        db = facade.services.get("db")
        report = _dr.get_or_generate_report(pid, db=db)
        return {"ok": True, "data": report}
    except Exception as e:
        logger.exception("get_diagnostic_report 失败: id=%s", person_id)
        return {"ok": False, "error": str(e)}



# === behavior_group ===
def _behavior_db_path(facade) -> str:
    """行为层所需的 DB 路径：优先 DB 对象属性，退回 data/loveai.db。"""
    db_path = getattr(facade._db(), "db_path", None) or getattr(facade._db(), "_path", None)
    if not db_path:
        try:
            db_path = os.path.join(facade._root(), "data", "loveai.db")
        except Exception:
            db_path = "data/loveai.db"
    return db_path


def get_behavior_summary(facade, person_id: str = "", days: int = 30) -> dict:
    """G15 行为层：最近 N 天客观行为汇总 + 前后半段趋势。薄封装 BehaviorLayer。"""
    try:
        if not person_id:
            person_id = facade._get_active_person_id() or ""
        if not person_id:
            return {"ok": True, "data": None}
        from services.behavior_layer import BehaviorLayer
        bl = BehaviorLayer(db_path=facade._behavior_db_path())
        summary = bl.get_summary(person_id, days=days)
        trend = bl.get_trend(person_id, days=days * 2)
        if "error" in summary:
            return {"ok": True, "data": None}
        return {"ok": True, "data": {"summary": summary, "trend": trend}}
    except Exception as e:
        logger.exception("get_behavior_summary 失败")
        return {"ok": False, "error": str(e)}


def get_behavior_calibration(facade, person_id: str = "") -> dict:
    """G15 意义层：语言层好感度 vs 行为层交叉验证（校准系数+矛盾点+证据链）。"""
    try:
        if not person_id:
            person_id = facade._get_active_person_id() or ""
        if not person_id:
            return {"ok": True, "data": None}
        score = None
        if facade._affection_engine:
            try:
                scores = facade._affection_engine.get_current(person_id)
                score = facade._affection_engine.get_total(scores)
            except Exception:
                score = None
        if score is None:
            return {"ok": True, "data": None}
        from services.behavior_calibrator import BehaviorCalibrator
        bc = BehaviorCalibrator(db_path=facade._behavior_db_path())
        result = bc.calibrate(person_id, affection_score=float(score))
        return {"ok": True, "data": result}
    except Exception as e:
        logger.exception("get_behavior_calibration 失败")
        return {"ok": False, "error": str(e)}


def rebuild_rag_index(facade, knowledge_dir: str) -> dict:
    """重建知识库向量索引。"""
    try:
        if not facade._rag:
            return {"ok": False, "error": "RAG服务未初始化"}
        count = facade._rag.index_knowledge(knowledge_dir or None)
        return {"ok": True, "data": {"indexed": count}}
    except Exception as e:
        logger.exception("rebuild_rag_index 失败")
        return {"ok": False, "error": str(e)}



# === chat_assist_group ===
def _load_contact_profile(facade, person_id: str) -> Optional[dict]:
    """P1-5: 读取 data/persons/<pid>/persona_profile.json 作为 contact_profile。

    任何失败（文件不存在 / JSON 坏 / 没 pid）都返回 None，不抛异常。
    """
    if not person_id:
        return None
    try:
        path = os.path.join(facade._root, "data", "persons", person_id, "persona_profile.json")
        if not os.path.isfile(path):
            # 兜底：personality.json
            path2 = os.path.join(facade._root, "data", "persons", person_id, "personality.json")
            if not os.path.isfile(path2):
                logger.warning("[P1-5] persona_profile.json 不存在: %s", path)
                return None
            path = path2
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, dict):
            # 2026-11-20 审计修复：六层侧写此前只有 from_events 零件，
            # 生产零调用方。这里在 contact_profile 真读入六层摘要，
            # 随代聊/复杂度发布链路进入提示词；失败只降级不加字段。
            try:
                from services.storyline_service import load_six_layer_profile
                prof, _layer_map = load_six_layer_profile(facade._db, person_id)
                data = dict(data)
                data["six_layer"] = prof.summary()
            except Exception as e:  # noqa: BLE001
                logger.warning("[P1-5] 六层侧写回读跳过 pid=%s: %s", person_id, e)
            logger.warning("[P1-5] contact_profile 加载成功 pid=%s keys=%s",
                         person_id, list(data.keys())[:8])
            return data
        return None
    except Exception as e:
        logger.warning("[P1-5] 读 contact_profile 失败（降级 None）：%s", e)
        return None


RECENT_DIALOGUE_LIMIT = 40
RECENT_DIALOGUE_MAX_CHARS = 1500

_PARTNER_DIALOGUE_RE = re.compile(r"^\s*\[对方\]\s*(.*)$")
_SELF_DIALOGUE_RE = re.compile(r"^\s*\[我\]\s*(.*)$")


def _extract_partner_dialogue(context_text: str) -> str:
    """从完整 context 中抽出「对方最近发言」，供分诊专用。

    生产 context 的拼装顺序是：最近聊天 → StyleLearner 风格块 → 长期记忆
    （→ 可选 persona 指纹）。分诊只能看最近聊天里对方说的话，不能把用户
    自己的风格块/长期记忆/人物指纹当成对方情绪，也不能把「[我]」的难受
    算到对方头上。

    没有 ``[我]/[对方]`` 标签时返回空串：未知来源的整段 context 不做分诊，
    由调用方显式传空串，避免误扫风格/记忆块；``generate_replies`` 的旧调用
    不传 triage_context 时才回退到完整 context。
    """
    raw = context_text or ""
    lines = [ln.strip() for ln in raw.splitlines() if ln.strip()]
    if not lines:
        return ""
    has_labels = any(_PARTNER_DIALOGUE_RE.match(ln) or _SELF_DIALOGUE_RE.match(ln)
                     for ln in lines)
    if not has_labels:
        return ""
    partner_lines: list[str] = []
    for line in lines:
        m = _PARTNER_DIALOGUE_RE.match(line)
        if m:
            content = (m.group(1) or "").strip()
            if content:
                partner_lines.append(content)
    return "\n".join(partner_lines[-20:])


def _build_chat_assist_context(facade, person_id: str, chat_text: str) -> str:
    """P1-5: 组装传给 generate_replies 的 context 字符串。

    拼装来源（任何一段失败都只 warning，不炸主链路）：
      1) 最近聊天记录 + 7 天情绪趋势：复用 facade._get_recent_context(pid, limit=40)
      2) 用户本人说话风格：facade._style_learner.build_style_context()
      3) 长期记忆召回（MemoryRecaller）：从 facade._memory.get_memories(pid) 拉条目，
         按 chat_text 关键词召回 k=3 条拼进上下文。

    Returns: 拼好的字符串；最坏情况返回 ""。
    """
    parts: list = []
    pid = person_id or ""

    # 1) 最近聊天记录（现成方法，内含 7 天情绪趋势）
    #    原话窗口 10→40：实测 10 条时整段提示词 1656 字里只有 68 字真实原话（4%），
    #    40 条时约 352 字（17%），预算 8000 token 只用 1499，仍有余量。
    try:
        if pid:
            recent = facade._get_recent_context(person_id=pid, limit=RECENT_DIALOGUE_LIMIT)
            if recent:
                if len(recent) > RECENT_DIALOGUE_MAX_CHARS:
                    tail = recent[-RECENT_DIALOGUE_MAX_CHARS:]
                    nl = tail.find("\n")
                    if 0 <= nl < len(tail) - 1:
                        tail = tail[nl + 1:]
                    recent = "…\n" + tail
                parts.append(recent)
    except Exception as e:
        logger.warning("[P1-5] 取最近聊天失败（跳过）：%s", e)

    # 2) 用户本人说话风格（StyleLearner）
    try:
        if facade._style_learner is not None:
            style_block = facade._style_learner.build_style_context()
            if style_block:
                parts.append(style_block)
    except Exception as e:
        logger.warning("[P1-5] StyleLearner 接入失败（跳过）：%s", e)

    # 3) 长期记忆召回：优先读取侧分层记忆门（稳定层→摘要→向量层，总预算）；
    #    MemoryRecaller 仅作兼容兜底。
    try:
        if pid and facade._memory is not None:
            mem_block = ""
            layered_ok = False
            layered = getattr(facade._memory, "build_layered_memory_context", None)
            if callable(layered):
                try:
                    candidate = layered(pid, query=chat_text, purpose="chat_assist")
                    if isinstance(candidate, str):
                        layered_ok = True
                        mem_block = candidate.strip()
                except Exception:
                    logger.debug("[P1-5] 分层记忆读取门失败，回退 MemoryRecaller",
                                 exc_info=True)
            if not layered_ok:
                from services.memory_recall import MemoryRecaller  # lazy
                rows = facade._memory.get_memories(pid, active_only=True)
                if rows:
                    bucket_map = {
                        "preference": "user_profile",
                        "personality": "user_profile",
                        "relationship": "episodic",
                        "behavior": "procedural",
                    }
                    entries = []
                    for r in rows:
                        txt = (r.get("content") or "").strip() if isinstance(r, dict) else ""
                        if not txt:
                            continue
                        cat = (r.get("category") or "") if isinstance(r, dict) else ""
                        entries.append({
                            "text": txt,
                            "tags": [cat] if cat else [],
                            "bucket": bucket_map.get(cat, "semantic"),
                        })
                    if entries:
                        recaller = MemoryRecaller()
                        hit = recaller.recall(chat_text or "", {"entries": entries}, k=3)
                        mem_block = recaller.render_prompt_block(hit)
            if mem_block and mem_block.strip():
                parts.append(mem_block)
    except Exception as e:
        logger.warning("[P1-5] MemoryRecaller 接入失败（跳过）：%s", e)

    return "\n\n".join(p for p in parts if p)


def _chat_assist_to_overlay(facade, chat_text: str, person_id: str = "") -> dict:
    """把 chat_assist 的 3 条风格回复转成悬浮窗 _ReplyCard 数据契约。

    Returns:
        {replies: [...], game_state: {...}, delay_suggestion: {...}, predicted: {...}, fight_detected: bool}
        任何异常静默返回空结构，绝不阻塞分析主流程。
    """
    result = {
        "replies": [], "game_state": {}, "delay_suggestion": {},
        "predicted": {}, "fight_detected": False,
        # 分诊结论：skip 时 UI 用来显示“这轮建议不回”，而不是误报生成失败
        "reply_triage": {}, "no_reply": False, "skip_reason": "",
        # P2-3: 限时任务触发结果（命中时填 task dict，未命中为 []）
        "limited_task_fired": [],
        "limited_task_expired": [],
    }
    try:
        llm = facade._llm
        if not llm:
            return result
        from services.chat_assist import ChatAssistService
        svc = ChatAssistService(
            llm_gateway=llm,
            safety_filter=facade._safety,
            # P2-3: 注入 Application 构造的 TaskEngine 实例（facade.services["task_engine"]，
            # 由 app/application.py 745-750 用真实 db+affection 构造），让 current_task
            # 真正带上进行中任务而非恒空。
            task_engine=facade.services.get("task_engine"),
        )

        # P1-5: 不再写死 context="" / contact_profile=None，按 person_id 真接
        #   - 最近聊天记录 + 情绪趋势
        #   - persona_profile.json（联系人画像）
        #   - StyleLearner（用户本人说话风格）
        #   - MemoryRecaller（与该人相关的长期记忆）
        pid = person_id or facade._get_active_person_id() or ""
        try:
            ctx_str = facade._build_chat_assist_context(pid, chat_text or "")
        except Exception as e:
            logger.warning("[P1-5] 组装 context 失败（降级空串）：%s", e)
            ctx_str = ""
        # 分诊专用上下文：只保留 [对方] 最近发言；风格块/记忆块/人物指纹
        # 仍完整留在 ctx_str 里供模型生成，但不参与「对方是否难受」的判断。
        triage_ctx = _extract_partner_dialogue(ctx_str)
        try:
            contact = facade._load_contact_profile(pid)
        except Exception as e:
            logger.warning("[P1-5] 加载 contact_profile 失败（降级 None）：%s", e)
            contact = None

        # P0-①（D1-1 修复）：LOVEAI_PERSONA_SIM=1 时，从真实聊天记录统计对方
        #   说话风格指纹并注入 context，让 3 条风格回复贴近对方真实口癖/句式/emoji。
        #   门控默认关；纯 Python 统计（不调 LLM、不联网）；任何异常静默回退原 ctx_str。
        if os.environ.get("LOVEAI_PERSONA_SIM", "").strip().lower() in ("1", "true", "on", "yes"):
            try:
                from services.persona_simulator import (
                    extract_style_fingerprint, fingerprint_to_prompt_block,
                )
                _sim_lines = [ln.strip() for ln in (chat_text or "").splitlines() if ln.strip()]
                _fp = extract_style_fingerprint(_sim_lines)
                if _fp.get("sample_count", 0) > 0:
                    _fp_block = fingerprint_to_prompt_block(_fp)
                    ctx_str = (ctx_str + "\n\n" + _fp_block) if ctx_str else _fp_block
                    result["persona_style"] = {
                        "sample_count": _fp.get("sample_count"),
                        "avg_msg_len": _fp.get("avg_msg_len"),
                        "injected": True,
                    }
            except Exception as _e:
                logger.warning("[P0-1] persona_simulator 风格指纹注入失败（不阻塞）：%s", _e)

        replies_data = svc.generate_replies(
            user_message=chat_text or "",
            context=ctx_str or "",
            contact_profile=contact,
            person_id=pid,
            triage_context=triage_ctx,
        )

        # P2-3: 限时任务联动——代聊生成回复后，顺手跑一次 TaskEngine 的
        #   ① generate_limited_task(pid, chat_text)：关键词命中则新建限时任务
        #   ② check_limited_task_expiry(pid)：把已过期任务标 missed
        # 两条都包 try/except，绝不阻塞主回复。结果塞进 overlay 契约，UI 可展示。
        try:
            te_local = facade.services.get("task_engine")
            if te_local and pid:
                try:
                    _lt = te_local.generate_limited_task(pid, chat_text or "")
                    if isinstance(_lt, dict):
                        result["limited_task_fired"] = [_lt]
                except Exception as _e:
                    logger.warning("[P2-3] 限时任务触发失败：%s", _e)
                try:
                    # fixH3：原写法 te_local.check_limited_task_expiry(pid) 在
                    #   TaskEngine 缺该方法时 AttributeError 被下面 except 吞掉，
                    #   过期检查生产中从未执行。改为 getattr 防御调用 + 缺失时
                    #   显式 warning（不再静默）。方法本身已在 TaskEngine 主类实现。
                    _expiry_fn = getattr(te_local, "check_limited_task_expiry", None)
                    if callable(_expiry_fn):
                        _expired = _expiry_fn(pid) or []
                    else:
                        logger.warning("[P2-3] task_engine 缺 check_limited_task_expiry 方法，跳过过期检查")
                        _expired = []
                    if isinstance(_expired, list):
                        result["limited_task_expired"] = _expired
                except Exception as _e:
                    logger.warning("[P2-3] 限时任务过期检查失败：%s", _e)
                # D3-1：LOVEAI_TASK_REMINDER=1 时，限时任务触发/过期 → task_reminder
                #   信号 → tray 气泡（tray 仍受用户设置 notification.task_reminder 二次过滤）。
                #   门控默认关；try/except 失败静默，不阻塞主回复。
                if os.environ.get("LOVEAI_TASK_REMINDER", "").strip().lower() in ("1", "true", "on", "yes"):
                    try:
                        _fired = result.get("limited_task_fired") or []
                        if isinstance(_fired, list) and _fired and isinstance(_fired[0], dict):
                            _ft = _fired[0]
                            _ftitle = str(_ft.get("title") or "新的限时任务")
                            facade.signals.task_reminder.emit({
                                "text": f"新限时任务：{_ftitle}",
                                "title": _ftitle,
                                "kind": "limited_task_fired",
                                "person_id": pid,
                                "task_id": _ft.get("id", ""),
                            })
                        _exp = result.get("limited_task_expired") or []
                        for _t in (_exp if isinstance(_exp, list) else []):
                            if isinstance(_t, dict):
                                _tt = str(_t.get("title") or "限时任务")
                                facade.signals.task_reminder.emit({
                                    "text": f"限时任务已过期：{_tt}",
                                    "title": _tt,
                                    "kind": "limited_task_expired",
                                    "person_id": pid,
                                    "task_id": _t.get("id", ""),
                                })
                    except Exception as _e:
                        logger.warning("[D3-1] task_reminder emit 失败（不阻塞）：%s", _e)
        except Exception as _e:
            logger.warning("[P2-3] task_engine 联动异常（静默）：%s", _e)

        # 兼容新旧格式：新格式返回 dict，旧格式返回 list
        if isinstance(replies_data, dict):
            replies_list = replies_data.get("replies", [])
            result["delay_suggestion"] = replies_data.get("delay_suggestion", {})
            result["reply_triage"] = replies_data.get("reply_triage", {}) or {}
            result["game_state"] = replies_data.get("replies", [{}])[0].get("game_state", {}) if replies_list else {}
            if not replies_list and result["reply_triage"].get("reply_policy") == "skip":
                result["no_reply"] = True
                result["skip_reason"] = str(result["reply_triage"].get("reason") or "")
        else:
            replies_list = replies_data

        out = []
        for r in replies_list:
            txt = (r.get("reply_text") or r.get("text") or "").strip()
            if not txt:
                continue
            # P1-4：chat_assist 输出 outcome_prob/risk_level，但旧 UI 契约读 reaction/prob，
            #       这里双向补齐——既透传原始字段，又把旧契约字段填上，避免恒空。
            #       （outcome_prob 在 chat_assist 里已是中文描述串，不是 0-1 小数，无需 ×100）
            # D6-2（2026-11-11）：reaction 槽原先拿 risk_level 顶替 → UI 渲染成
            #   「对方反应：极低」语义错乱（风险等级≠对方反应）。chat_assist 从不产出
            #   reaction，但 outcome_prob 本身就是真实的对方反应预测串
            #   （"经验：对方70%会正常回复 / 关系不变"，chat_assist:923 已诚实标注经验值）。
            #   改为：reaction ← outcome_prob（真数据）；risk_level 归自己的字段，不再互相顶替。
            #   prob 只放真·数值概率（chat_assist 无此产出 → 留空，UI 既有守卫自动跳过），
            #   不再把长描述串塞进"概率"位制造伪精度。
            out.append({
                "text": txt,
                "reply": txt,
                "style": r.get("style_name", r.get("style", "")),
                "reaction": r.get("reaction") or r.get("outcome_prob") or "",
                "prob": str(r.get("prob") or ""),
                "outcome_prob": r.get("outcome_prob", ""),
                # B3（20261119）：逐条真实概率字段透传（数值位 + 样本量 + 降级注记）
                "success_rate": r.get("success_rate"),
                "ci_low": r.get("ci_low"),
                "ci_high": r.get("ci_high"),
                "sample_size": r.get("sample_size", 0),
                "outcomes": r.get("outcomes", []),
                "empirical": r.get("empirical", False),
                "prob_source": r.get("prob_source", ""),
                "prob_note": r.get("prob_note", ""),
                "risk_level": r.get("risk_level", ""),
                "needs_review": r.get("needs_review", False),
                # C69（2026-11-12）：群体层结论透传给悬浮卡
                #   population_risk = low/mid/high；population_hint = 一句人话误读提示
                "population_risk": r.get("population_risk", ""),
                "population_hint": r.get("population_hint", ""),
                # §4.3.1（20261125）：后续分支剧本透传——三分支（积极/含糊/冷淡），
                # 每支带 goal；冷淡支带 trigger_task="关系降温修复"。
                # 之前这里白名单直接丢弃，chat_assist 明明生成了 UI 也收不到。
                "followup_script": r.get("followup_script") or {},
                "branches": r.get("branches") or [],
                # §4.3.1：来源标注透传（文本来源 + 剧本来源），UI 要能看出
                # 这句话是模型写的、还是离线示例/重试捞回来的；剧本是模板还是检索。
                "source": r.get("source", ""),
                "branch_source": r.get("branch_source", ""),
            })
        result["replies"] = out[:3]

        # 接入 game_system 状态
        try:
            from services.game_system import get_game_system
            gs = get_game_system()
            result["game_state"] = {
                "stage": gs.get_stage(),
                "stage_name": gs.get_stage_name(),
                "affinity": gs.affinity,
                "intimacy": gs.intimacy,
                "current_event": (gs.get_current_event() or {}).get("name"),
            }
        except Exception as _e:
                logger.warning("_chat_assist_to_overlay 降级吞异常: %s", _e)

        # 接入吵架记录（历史记录数，不是实时检测）
        try:
            from services.fight_record_service import FightRecordService
            fight_svc = FightRecordService()
            fights = fight_svc.list_fights(person_id if person_id else None)
            result["fight_history_count"] = len(fights) if fights else 0
        except Exception:
            result["fight_history_count"] = 0

        # 接入预测下一步（P1-5：原无参调用必抛 TypeError 被静默吞，predicted 恒空。
        #       按 NextStepPredictor 真实签名构造 opponent_persona / observed_history /
        #       candidate_script 三个必填参数；任何一步失败都给最小可用 dummy，不抛。）
        try:
            from services.next_step_predictor import NextStepPredictor
            # 1) opponent_persona：从已加载的 contact_profile 抽关键字段；None 则空 dict
            try:
                opponent_persona = dict(contact) if isinstance(contact, dict) else {}
            except Exception:
                opponent_persona = {}
            # 2) observed_history：从 db 拉最近 10 条 chat_messages，转 who/text/ts 格式
            observed_history: list = []
            try:
                if facade._db and pid:
                    _rows = facade._db.fetch_all(
                        "SELECT direction, content, created_at FROM chat_messages "
                        "WHERE person_id=:pid ORDER BY id DESC LIMIT 10",
                        {"pid": pid},
                    ) or []
                    for _row in reversed(_rows):  # 时间正序喂给预测器
                        _dir = str(_row.get("direction", "") or "")
                        observed_history.append({
                            "who": "me" if _dir in ("sent", "me", "out") else "her",
                            "text": str(_row.get("content", "") or ""),
                            "ts": str(_row.get("created_at", "") or ""),
                        })
            except Exception as _he:
                logger.warning("[P1-5] 拉 observed_history 失败（降级空列表）：%s", _he)
                observed_history = []
            # 3) candidate_script：本轮 chat_text 作为待评估脚本
            # G11：读取侧只读大结算落库值；未结算 → None 三态，不拿 0 顶。
            try:
                from services.impact_settlement import read_settled
                _settled_b = read_settled(facade._db, pid)
                if _settled_b["status"] == "settled":
                    _mainline_impact_b = _settled_b["value"]
                    _mainline_impact_b_status = "settled"
                else:
                    _mainline_impact_b = None
                    _mainline_impact_b_status = "not_settled"
            except Exception as _ie_b:
                degraded_events.record("compass", _ie_b,
                                       detail="[P1-5] mainline_impact 读取失败（未结算）")
                _mainline_impact_b = None
                _mainline_impact_b_status = "not_settled"
            candidate_script = {
                "title": "本轮回复",
                "message": chat_text or "",
                "mainline_impact": _mainline_impact_b,
                "mainline_impact_status": _mainline_impact_b_status,
                "reward": {},
            }
            try:
                predictor = NextStepPredictor(opponent_persona=opponent_persona)
                # C69（2026-11-12）：把本轮群体层结论带进预测——同一句话在
                # "她社交圈"里的读法会参与 report 的方向/候选选择，而不是只有
                # 预测器单对手视角。取不到（旧数据/异常）→ None，保持旧行为。
                _pop = None
                try:
                    _wd = replies_data.get("_wiring_debug") if isinstance(replies_data, dict) else None
                    _pop = ((_wd or {}).get("adversarial_log") or {}).get("population")
                except Exception:
                    _pop = None
                pred = predictor.predict(
                    observed_history=observed_history,
                    candidate_script=candidate_script,
                    population=_pop if isinstance(_pop, dict) else None,
                )
            except Exception as _pe:
                logger.warning("[P1-5] predictor.predict 调用失败：%s", _pe)
                pred = {}
            result["predicted"] = pred if isinstance(pred, dict) else {}
        except Exception as e:
            logger.warning("[P1-5] 预测下一步失败：%s", e)
            result["predicted"] = {}

        return result
    except Exception as e:
        logger.warning("代聊回复接入 UI 失败（静默）：%s", e)
        return result


def _normalize_predicted_for_ui(pred: dict) -> dict:
    if not isinstance(pred, dict) or not pred:
        return {}
    out = dict(pred)  # 保留原始富结构，向后兼容
    try:
        feas = pred.get("feasibility") or {}
        rate = feas.get("overall_success_rate")
        if isinstance(rate, (int, float)):
            out["success_rate"] = f"{rate * 100:.1f}%"
            lo, hi = feas.get("ci95_low"), feas.get("ci95_high")
            if isinstance(lo, (int, float)) and isinstance(hi, (int, float)):
                out["confidence"] = f"Wilson95%CI [{lo * 100:.1f}%, {hi * 100:.1f}%]"
            else:
                out["confidence"] = ""
        parts = []
        good = (pred.get("good_outcomes") or {}).get("summary")
        bad = (pred.get("bad_outcomes") or {}).get("summary")
        stage = (pred.get("current_situation") or {}).get("stage_label")
        if good:
            parts.append(str(good))
        if bad:
            parts.append(str(bad))
        if stage:
            parts.append(f"当前局面：{stage}")
        out["advice"] = " ｜ ".join(parts)
    except Exception:
        logger.warning("predicted 归一失败（返回原始结构）", exc_info=True)
    return out


def generate_reply_candidates(facade, chat_text: str, person_id: str = "") -> dict:
    """代聊公开 API：生成 温柔/幽默/直球 3 条风格回复 + 游戏状态 + 预测 + 吵架检测。

    返回悬浮窗卡片直接消费的数据契约：
        data.replies       = [{text, reply, style, reaction, prob, needs_review}, ...]
        data.reply_options = [str, ...]
        data.game_state    = {stage, stage_name, affinity, intimacy, current_event}
        data.delay_suggestion = {min_sec, max_sec, label, reason}
        data.predicted    = {success_rate, confidence, advice, ...原始嵌套键}
                            （fix D6-1：已按 _normalize_predicted_for_ui 归一）
        data.fight_detected = bool
        data.reply_triage   = {reply_policy, timing, reason, signals, ...}
                              skip 时 ok=True / replies=[] / no_reply=True，
                              UI 显示“这轮建议不回”，不当作生成故障。
    """
    try:
        if not chat_text or not chat_text.strip():
            return {"ok": False, "error": "chat_text 不能为空"}
        overlay_data = facade._chat_assist_to_overlay(chat_text, person_id)
        triage = overlay_data.get("reply_triage") or {}
        if not overlay_data.get("replies"):
            # 分诊 skip 是“建议不回”，不是“服务不可用”。两者必须分开：
            # 前者 ok=True + 空候选 + 原因；后者才是故障。
            if overlay_data.get("no_reply") or triage.get("reply_policy") == "skip":
                return {"ok": True, "data": {
                    "replies": [],
                    "reply_options": [],
                    "game_state": overlay_data.get("game_state", {}),
                    "delay_suggestion": overlay_data.get("delay_suggestion", {}),
                    "predicted": facade._normalize_predicted_for_ui(overlay_data.get("predicted", {})),
                    "fight_detected": overlay_data.get("fight_detected", False),
                    "reply_triage": triage,
                    "no_reply": True,
                    "skip_reason": overlay_data.get("skip_reason") or triage.get("reason", ""),
                    # P2-3: 限时任务触发/过期
                    "limited_task_fired": overlay_data.get("limited_task_fired", []),
                    "limited_task_expired": overlay_data.get("limited_task_expired", []),
                }}
            return {"ok": False,
                    "error": "代聊服务暂不可用（LLM 未接入或全部降级失败）"}
        return {"ok": True, "data": {
            "replies": overlay_data["replies"],
            "reply_options": [r["text"] for r in overlay_data["replies"]],
            "game_state": overlay_data.get("game_state", {}),
            "delay_suggestion": overlay_data.get("delay_suggestion", {}),
            "predicted": facade._normalize_predicted_for_ui(overlay_data.get("predicted", {})),
            "fight_detected": overlay_data.get("fight_detected", False),
            "reply_triage": triage,
            # P2-3: 限时任务触发/过期
            "limited_task_fired": overlay_data.get("limited_task_fired", []),
            "limited_task_expired": overlay_data.get("limited_task_expired", []),
        }}
    except Exception as e:
        logger.exception("generate_reply_candidates 失败")
        return {"ok": False, "error": str(e)}



# === memory_pref_group ===
def add_memory(facade, memory_type: str, content: str, category: str) -> dict:
    """添加长期记忆。"""
    try:
        if not facade._memory:
            return {"ok": False, "error": "记忆服务未初始化"}
        pid = facade._get_active_person_id() or "global"
        # Dolt 借鉴：手动写记忆前先找会被取代的活跃旧事实，显式接力；
        # 找不到/旧版服务无此方法时保持原路径，不阻塞写入。
        _supersedes = None
        _finder = getattr(facade._memory, "find_contradicting_active", None)
        if callable(_finder):
            try:
                _supersedes = _finder(pid, content)
            except Exception:  # noqa: BLE001
                _supersedes = None
        _kw = {"category": category or "other", "source": "manual"}
        if _supersedes:
            _kw["supersedes_id"] = _supersedes
        return {"ok": True, "data": facade._memory.add_memory(
            pid, memory_type, content, **_kw)}
    except Exception as e:
        logger.exception("add_memory 失败")
        return {"ok": False, "error": str(e)}


def get_memories(facade, memory_type: str) -> dict:
    """获取长期记忆列表。"""
    try:
        if not facade._memory:
            return {"ok": True, "data": []}
        pid = facade._get_active_person_id() or "global"
        return {"ok": True, "data": facade._memory.get_memories(pid, memory_type=memory_type or None)}
    except Exception as e:
        logger.exception("get_memories 失败")
        return {"ok": False, "error": str(e)}


def search_memories(facade, query: str) -> dict:
    """搜索长期记忆。"""
    try:
        if not facade._memory:
            return {"ok": True, "data": []}
        pid = facade._get_active_person_id() or "global"
        return {"ok": True, "data": facade._memory.search_memories(pid, query)}
    except Exception as e:
        logger.exception("search_memories 失败")
        return {"ok": False, "error": str(e)}


def forget_memory(facade, memory_id: int) -> dict:
    """遗忘一条记忆（软删除）。"""
    try:
        if not facade._memory:
            return {"ok": False, "error": "记忆服务未初始化"}
        return {"ok": True, "data": facade._memory.forget_memory(int(memory_id))}
    except Exception as e:
        logger.exception("forget_memory 失败")
        return {"ok": False, "error": str(e)}


def get_memory_stats(facade) -> dict:
    """获取记忆统计。"""
    try:
        if not facade._memory:
            return {"ok": True, "data": {"total": 0}}
        pid = facade._get_active_person_id() or None
        return {"ok": True, "data": facade._memory.get_memory_stats(pid)}
    except Exception as e:
        logger.exception("get_memory_stats 失败")
        return {"ok": False, "error": str(e)}


def get_preferences(facade, person_id: str) -> dict:
    """获取对象的喜恶清单（备忘录），返回 [{type: like/dislike, content}]。"""
    try:
        pid = person_id or facade._get_active_person_id() or None
        if not facade._memory:
            return {"ok": True, "data": []}
        rows = facade._memory.get_memories(pid, memory_type="fact", category="preference")
        dislike_words = ("讨厌", "不喜欢", "厌恶", "反感", "恶心", "恨", "不想要")
        prefs = []
        for r in rows or []:
            content = r.get("content", "") if isinstance(r, dict) else str(r)
            ptype = "dislike" if any(w in content for w in dislike_words) else "like"
            prefs.append({"type": ptype, "content": content})
        return {"ok": True, "data": prefs}
    except Exception as e:
        logger.exception("get_preferences 失败")
        return {"ok": False, "error": str(e)}


def add_preference(facade, person_id: str, text: str) -> dict:
    """手动新增一条喜恶记录。"""
    try:
        pid = person_id or facade._get_active_person_id() or None
        if not facade._memory:
            return {"ok": False, "error": "记忆服务未初始化"}
        new_id = facade._memory.add_memory(pid, "fact", text, category="preference", source="manual")
        return {"ok": True, "data": {"id": new_id}}
    except Exception as e:
        logger.exception("add_preference 失败")
        return {"ok": False, "error": str(e)}


def learn_speech_style(facade, use_cloud: bool = True) -> dict:
    """立即重新学习用户本人说话风格。"""
    try:
        if not facade._style_learner:
            return {"ok": False, "error": "风格学习服务未初始化"}
        r = facade._style_learner.learn_now(use_cloud=bool(use_cloud))
        return {"ok": True, "data": r}
    except Exception as e:
        logger.exception("learn_speech_style 失败")
        return {"ok": False, "error": str(e)}


def get_speech_style(facade) -> dict:
    """读取本地说话风格档案。"""
    try:
        if not facade._style_learner:
            return {"ok": True, "data": None}
        return {"ok": True, "data": facade._style_learner.get_profile()}
    except Exception as e:
        logger.exception("get_speech_style 失败")
        return {"ok": False, "error": str(e)}



# === medal_group ===
def get_all_medals(facade, person_id: str) -> dict:
    """获取所有勋章（含解锁状态）。"""
    try:
        if not facade._medal:
            return {"ok": True, "data": []}
        pid = person_id or facade._get_active_person_id() or None
        medals = facade._medal.get_all_medals(pid)
        return {"ok": True, "data": medals}
    except Exception as e:
        logger.exception("get_all_medals 失败")
        return {"ok": False, "error": str(e)}


def get_unlocked_medals(facade, person_id: str) -> dict:
    """获取已解锁勋章列表。"""
    try:
        if not facade._medal:
            return {"ok": True, "data": []}
        pid = person_id or facade._get_active_person_id() or ""
        medals = facade._medal.get_unlocked_medals(pid)
        return {"ok": True, "data": medals}
    except Exception as e:
        logger.exception("get_unlocked_medals 失败")
        return {"ok": False, "error": str(e)}


def get_medal_stats(facade, person_id: str) -> dict:
    """获取勋章统计。"""
    try:
        if not facade._medal:
            return {"ok": True, "data": {"total": 25, "unlocked": 0}}
        pid = person_id or facade._get_active_person_id() or ""
        stats = facade._medal.get_medal_stats(pid)
        return {"ok": True, "data": stats}
    except Exception as e:
        logger.exception("get_medal_stats 失败")
        return {"ok": False, "error": str(e)}


def get_hero_wall_data(facade, person_id: str) -> dict:
    """获取英雄墙数据。"""
    try:
        if not facade._medal:
            return {"ok": False, "error": "勋章服务未初始化"}
        pid = person_id or facade._get_active_person_id() or ""
        data = facade._medal.get_hero_wall_data(pid)
        return {"ok": True, "data": data}
    except Exception as e:
        logger.exception("get_hero_wall_data 失败")
        return {"ok": False, "error": str(e)}


def award_medal(facade, person_id: str, medal_id: str) -> dict:
    """手动授予勋章。"""
    try:
        if not facade._medal:
            return {"ok": False, "error": "勋章服务未初始化"}
        pid = person_id or facade._get_active_person_id() or ""
        awarded = facade._medal.award_medal(pid, medal_id)
        return {"ok": True, "data": {"awarded": awarded}}
    except Exception as e:
        logger.exception("award_medal 失败")
        return {"ok": False, "error": str(e)}



# === photo_portrait_group ===
def upload_photo(facade, person_id: str, photo_path: str, photo_type: str) -> dict:
    """上传人物照片。"""
    try:
        if not facade._portrait:
            return {"ok": False, "error": "画像服务未初始化"}
        pid = person_id or facade._get_active_person_id() or ""
        result = facade._portrait.upload_photo(pid, photo_path, photo_type or "profile")
        return {"ok": True, "data": result}
    except Exception as e:
        logger.exception("upload_photo 失败")
        return {"ok": False, "error": str(e)}


def get_photos(facade, person_id: str, photo_type: str) -> dict:
    """获取人物照片列表。"""
    try:
        if not facade._portrait:
            return {"ok": True, "data": []}
        pid = person_id or facade._get_active_person_id() or ""
        photos = facade._portrait.get_photos(pid, photo_type or None)
        return {"ok": True, "data": photos}
    except Exception as e:
        logger.exception("get_photos 失败")
        return {"ok": False, "error": str(e)}


def set_profile_photo(facade, person_id: str, photo_id: int) -> dict:
    """设置头像照片。"""
    try:
        if not facade._portrait:
            return {"ok": False, "error": "画像服务未初始化"}
        pid = person_id or facade._get_active_person_id() or ""
        ok = facade._portrait.set_profile_photo(pid, int(photo_id))
        return {"ok": True, "data": {"set": ok}}
    except Exception as e:
        logger.exception("set_profile_photo 失败")
        return {"ok": False, "error": str(e)}


def match_portrait_frame(facade, person_id: str, emotion: str) -> dict:
    """为人物匹配合适的立绘帧。"""
    try:
        if not facade._portrait:
            return {"ok": True, "data": {"frame": None}}
        pid = person_id or facade._get_active_person_id() or ""
        frame = facade._portrait.match_portrait_frame(pid, emotion or "neutral")
        return {"ok": True, "data": {"frame": frame}}
    except Exception as e:
        logger.exception("match_portrait_frame 失败")
        return {"ok": False, "error": str(e)}


def list_available_frames(facade, gender: str) -> dict:
    """列出可用立绘帧（按情绪分组）。"""
    try:
        if not facade._portrait:
            return {"ok": True, "data": {"male": {}, "female": {}}}
        frames = facade._portrait.list_available_frames(gender or None)
        return {"ok": True, "data": frames}
    except Exception as e:
        logger.exception("list_available_frames 失败")
        return {"ok": False, "error": str(e)}


def generate_ai_portrait(facade, person_id: str, character_desc: str = None) -> dict:
    """AI 立绘生成（G7d 接线 portrait_generator）。

    无 ComfyUI/SD 时走 PIL 程序化兜底，始终可出图；生成结果写入 person_photos
    并更新 persons.portrait_path。档案页/设置「生成头像」按钮调用本接口。
    """
    try:
        if not facade._portrait:
            return {"ok": False, "error": "画像服务未初始化"}
        pid = person_id or facade._get_active_person_id() or ""
        out = facade._portrait.ai_generate_portrait(pid, character_desc)
        return {"ok": bool(out.get("ok")), "data": out}
    except Exception as e:
        logger.exception("generate_ai_portrait 失败")
        return {"ok": False, "error": str(e)}



# === finance_group ===
def generate_financial_report(facade, person_id: str) -> dict:
    """生成对方财务分析报告。"""
    try:
        if not facade._financial:
            return {"ok": False, "error": "财务分析未初始化"}
        pid = person_id or facade._get_active_person_id() or ""
        report = facade._financial.generate_report(pid)
        return {"ok": True, "data": report}
    except Exception as e:
        logger.exception("generate_financial_report 失败")
        return {"ok": False, "error": str(e)}


def check_demand_feasibility(facade, person_id: str, item_value: float, item_name: str) -> dict:
    """需求任务前置检查：判断对方能否承担。"""
    try:
        if not facade._financial:
            return {"ok": False, "error": "财务分析未初始化"}
        pid = person_id or facade._get_active_person_id() or ""
        result = facade._financial.check_demand_feasibility(pid, float(item_value), item_name)
        return {"ok": True, "data": result}
    except Exception as e:
        logger.exception("check_demand_feasibility 失败")
        return {"ok": False, "error": str(e)}


def record_expense(facade, person_id: str, amount: float, description: str, direction: str) -> dict:
    """记录一笔付出/消费。"""
    try:
        if not facade._financial:
            return {"ok": False, "error": "财务分析未初始化"}
        pid = person_id or facade._get_active_person_id() or ""
        facade._financial.record_expense(pid, float(amount), description, direction or "sent")
        return {"ok": True, "data": {"recorded": True}}
    except Exception as e:
        logger.exception("record_expense 失败")
        return {"ok": False, "error": str(e)}


def get_expense_summary(facade, person_id: str, days: int) -> dict:
    """获取支出汇总。"""
    try:
        if not facade._financial:
            return {"ok": True, "data": {"total_amount": 0, "count": 0}}
        pid = person_id or facade._get_active_person_id() or ""
        summary = facade._financial.get_expense_summary(pid, days=max(1, int(days or 30)))
        return {"ok": True, "data": summary}
    except Exception as e:
        logger.exception("get_expense_summary 失败")
        return {"ok": False, "error": str(e)}



# === menstrual_mood_group ===
def add_menstrual_cycle(facade, person_id: str, start_date: str,
                        cycle_length: int = 28, period_length: int = 5,
                        symptoms: str = "", notes: str = "") -> str:
    """添加姨妈期记录"""
    try:
        if not facade._cycle:
            return {"ok": False, "error": "生理周期服务未初始化"}
        result = facade._cycle.add_cycle(person_id, start_date, cycle_length,
                                       period_length, symptoms, notes)
        return {"ok": True, "data": result}
    except Exception as e:
        logger.exception("add_menstrual_cycle 失败")
        return {"ok": False, "error": str(e)}


def get_menstrual_cycles(facade, person_id: str) -> dict:
    """获取历史周期记录"""
    try:
        if not facade._cycle:
            return {"ok": False, "error": "生理周期服务未初始化"}
        cycles = facade._cycle.get_cycles(person_id)
        return {"ok": True, "data": {"cycles": cycles}}
    except Exception as e:
        logger.exception("get_menstrual_cycles 失败")
        return {"ok": False, "error": str(e)}


def get_current_cycle_phase(facade, person_id: str) -> dict:
    """获取当前所处周期阶段（姨妈期/卵泡期/排卵期/黄体期）"""
    try:
        if not facade._cycle:
            return {"ok": False, "error": "生理周期服务未初始化"}
        phase = facade._cycle.get_current_phase(person_id)
        if not phase:
            return {"ok": True, "data": {"has_data": False, "message": "暂无周期记录，请先添加姨妈期日期"}}
        return {"ok": True, "data": {"has_data": True, **phase}}
    except Exception as e:
        logger.exception("get_current_cycle_phase 失败")
        return {"ok": False, "error": str(e)}


def predict_cycles(facade, person_id: str) -> dict:
    """预测未来姨妈期和排卵期"""
    try:
        if not facade._cycle:
            return {"ok": False, "error": "生理周期服务未初始化"}
        predictions = facade._cycle.predict_next_cycles(person_id)
        return {"ok": True, "data": {"predictions": predictions}}
    except Exception as e:
        logger.exception("predict_cycles 失败")
        return {"ok": False, "error": str(e)}


def delete_menstrual_cycle(facade, cycle_id: int) -> dict:
    """删除周期记录"""
    try:
        if not facade._cycle:
            return {"ok": False, "error": "生理周期服务未初始化"}
        result = facade._cycle.delete_cycle(cycle_id)
        return {"ok": True, "data": result}
    except Exception as e:
        logger.exception("delete_menstrual_cycle 失败")
        return {"ok": False, "error": str(e)}


def set_mood(facade, person_id: str, mood_tag: str) -> dict:
    """手动设置心情状态"""
    try:
        if not facade._mood:
            return {"ok": False, "error": "心情状态服务未初始化"}
        result = facade._mood.set_mood(person_id, mood_tag, source="manual", duration_hours=4)
        return {"ok": True, "data": result}
    except Exception as e:
        logger.exception("set_mood 失败")
        return {"ok": False, "error": str(e)}


def get_current_mood(facade, person_id: str) -> dict:
    """获取当前心情状态"""
    try:
        if not facade._mood:
            return {"ok": False, "error": "心情状态服务未初始化"}
        mood = facade._mood.get_current_mood(person_id)
        if not mood:
            return {"ok": True, "data": {"has_mood": False, "message": "暂无心情状态"}}
        return {"ok": True, "data": {"has_mood": True, **mood}}
    except Exception as e:
        logger.exception("get_current_mood 失败")
        return {"ok": False, "error": str(e)}


def get_mood_history(facade, person_id: str) -> dict:
    """获取最近7天心情历史"""
    try:
        if not facade._mood:
            return {"ok": False, "error": "心情状态服务未初始化"}
        history = facade._mood.get_mood_history(person_id, days=7)
        return {"ok": True, "data": {"history": history}}
    except Exception as e:
        logger.exception("get_mood_history 失败")
        return {"ok": False, "error": str(e)}


def get_all_mood_tags(facade) -> dict:
    """获取所有可用心情标签"""
    try:
        if not facade._mood:
            return {"ok": False, "error": "心情状态服务未初始化"}
        tags = facade._mood.get_all_mood_tags()
        return {"ok": True, "data": {"tags": tags}}
    except Exception as e:
        logger.exception("get_all_mood_tags 失败")
        return {"ok": False, "error": str(e)}


def get_mood_patterns(facade, person_id: str) -> dict:
    """获取惯例情绪模式"""
    try:
        if not facade._mood:
            return {"ok": False, "error": "心情状态服务未初始化"}
        patterns = facade._mood.get_patterns(person_id)
        return {"ok": True, "data": {"patterns": patterns}}
    except Exception as e:
        logger.exception("get_mood_patterns 失败")
        return {"ok": False, "error": str(e)}


def get_mood_statistics(facade, person_id: str) -> dict:
    """获取心情统计（最近30天）"""
    try:
        if not facade._mood:
            return {"ok": False, "error": "心情状态服务未初始化"}
        stats = facade._mood.get_mood_statistics(person_id, days=30)
        return {"ok": True, "data": stats}
    except Exception as e:
        logger.exception("get_mood_statistics 失败")
        return {"ok": False, "error": str(e)}



# === coldstart_group ===
def complete_onboarding(facade) -> dict:
    """标记新手引导完成。"""
    try:
        if facade._config:
            facade._config.set_first_run_done()
        return {"ok": True, "data": {"done": True}}
    except Exception as e:
        logger.exception("complete_onboarding 失败")
        return {"ok": False, "error": str(e)}


def cold_start_questions(facade) -> dict:
    """返回冷启动必问的 5 个关键问题（关系阶段/目标/人格/风险基线/回复节奏）。

    纯标准库、离线可算；UI 可据此渲染 onboarding 问答。
    """
    try:
        from services.cold_start import list_cold_start_questions
        return {"ok": True, "data": {"questions": list_cold_start_questions()}}
    except Exception as e:
        logger.exception("cold_start_questions 失败")
        return {"ok": False, "error": str(e)}


def cold_start_status(facade, answered: dict | None = None) -> dict:
    """冷启动就绪度：已答 <5 → training（训练中角标）；>=5 → ready。

    Args:
        answered: {question_key: 答案}。
    """
    try:
        from services.cold_start import cold_start_readiness
        return {"ok": True, "data": cold_start_readiness(answered or {})}
    except Exception as e:
        logger.exception("cold_start_status 失败")
        return {"ok": False, "error": str(e)}


def next_cold_start_question(facade, answered: dict | None = None) -> dict:
    """按顺序返回下一个待答问题；5 题答完返回 next=None。"""
    try:
        from services.cold_start import next_cold_start_question
        return {"ok": True, "data": {"next": next_cold_start_question(answered or {})}}
    except Exception as e:
        logger.exception("next_cold_start_question 失败")
        return {"ok": False, "error": str(e)}

# === lora_train_group ===
def _train_collector(facade):
    """懒加载训练数据收集器。"""
    return facade.services.get("training_data_collector")


def _train_engine(facade):
    """懒加载LoRA训练引擎。"""
    return facade.services.get("training_engine")


def _train_versions(facade):
    """懒加载模型版本管理器。"""
    return facade.services.get("model_version_manager")


def _maybe_collect_reply_candidates(facade, chat_text, person_id, result):
    """分析产出AI回复候选后，轻量登记为训练样本（失败静默，不阻塞主流程）。"""
    try:
        collector = facade._train_collector
        if collector is None:
            return
        candidates = (result or {}).get("reply_candidates") or \
                     (result or {}).get("data", {}).get("reply_candidates") or []
        if not candidates:
            return
        first = candidates[0] if isinstance(candidates[0], str) \
            else (candidates[0].get("text") or candidates[0].get("reply") or "")
        if first:
            collector.collect_interaction(
                user_msg=chat_text, ai_reply=first,
                feedback_type="used",
                metadata={"person_id": person_id, "source": "analyze_chat",
                          "conversation_id": (result or {}).get("conversation_id")})
    except Exception as e:
        logger.warning("自动收集训练样本失败: %s", e)


def record_reply_interaction(facade, user_msg, ai_reply, feedback="used", metadata=None):
    """记录一条人机交互训练样本（本地，不上传）。"""
    try:
        if facade._train_collector is None:
            return {"ok": False, "reason": "training_data_collector 未初始化"}
        return facade._train_collector.collect_interaction(
            user_msg, ai_reply, feedback_type=feedback, metadata=metadata or {})
    except Exception as e:
        logger.warning("记录训练样本失败: %s", e)
        return {"ok": False, "reason": str(e)}


def record_reply_choice(facade, chosen_reply, all_options, person_id, user_msg):
    """用户从候选里选了一条发送（feedback=used），同时走旧的A/B学习。

    R-0217 双写：先写 ``reply_canon`` 正本（state=sent），再写
    ``training_collector`` 样本；正本写入失败不阻断样本落库（记 warning），
    ``train_engine.ab_learning`` 纯内存调用保留。
    """
    canonical_id = None
    # 1) 正本层：reply_canon（唯一权威）
    try:
        from services import reply_canon
        canon_res = reply_canon.record_choice(
            person_id=person_id or "",
            strategy_id="",
            opponent_msg=user_msg or "",
            chosen_text=chosen_reply or "",
            all_options=all_options,
        )
        canonical_id = canon_res.get("canonical_id")
    except Exception as e:
        logger.warning("reply_canon 正本写入失败（不阻断样本落库）: %s", e)
    # 2) 样本层：training_collector + 旧 A/B 学习
    try:
        if facade._train_collector:
            facade._train_collector.collect_interaction(
                user_msg=user_msg, ai_reply=chosen_reply,
                feedback_type="used",
                metadata={"person_id": person_id, "source": "reply_choice",
                          "all_options": all_options})
        if facade._train_engine:
            facade._train_engine.ab_learning(
                user_choice=chosen_reply, reply_options=all_options,
                subsequent_result="positive")
        return {"ok": True, "canonical_id": canonical_id}
    except Exception as e:
        logger.warning("记录回复选择失败: %s", e)
        return {"ok": False, "reason": str(e)}


def record_user_correction(facade, user_msg, corrected_reply, person_id):
    """用户手动改/重写了一条回复（feedback=corrected）。"""
    try:
        if facade._train_collector is None:
            return {"ok": False, "reason": "training_data_collector 未初始化"}
        return facade._train_collector.collect_interaction(
            user_msg=user_msg, ai_reply=corrected_reply,
            feedback_type="corrected",
            metadata={"person_id": person_id, "modified_reply": corrected_reply,
                      "source": "user_correction"})
    except Exception as e:
        logger.warning("记录用户纠正失败: %s", e)
        return {"ok": False, "reason": str(e)}


def get_training_data_stats(facade):
    """返回训练数据收集统计。"""
    try:
        if facade._train_collector is None:
            return {"ok": False, "reason": "training_data_collector 未初始化"}
        return {"ok": True, "data": facade._train_collector.get_stats()}
    except Exception as e:
        return {"ok": False, "reason": str(e)}


def export_training_dataset(facade, fmt="alpaca"):
    """导出训练数据集，返回文件路径。"""
    try:
        if facade._train_collector is None:
            return {"ok": False, "reason": "training_data_collector 未初始化"}
        path = facade._train_collector.export_dataset(fmt)
        return {"ok": True, "data": {"path": path, "format": fmt}}
    except Exception as e:
        return {"ok": False, "reason": str(e)}


def clear_training_data(facade):
    """清空全部训练数据（UI已二次确认）。"""
    try:
        if facade._train_collector is None:
            return {"ok": False, "reason": "training_data_collector 未初始化"}
        facade._train_collector.clear_data()
        return {"ok": True}
    except Exception as e:
        return {"ok": False, "reason": str(e)}


def start_lora_training(facade, overrides=None):
    """手动/自动触发LoRA训练（后台线程）。"""
    try:
        if facade._train_engine is None:
            return {"ok": False, "reason": "training_engine 未初始化"}
        return facade._train_engine.start_training(overrides or {})
    except Exception as e:
        return {"ok": False, "reason": str(e)}


def get_training_status(facade):
    """训练状态/进度/loss曲线。"""
    try:
        if facade._train_engine is None:
            return {"ok": False, "reason": "training_engine 未初始化"}
        return {"ok": True, "data": facade._train_engine.get_training_status()}
    except Exception as e:
        return {"ok": False, "reason": str(e)}


def cancel_lora_training(facade):
    """取消正在进行的训练。"""
    try:
        if facade._train_engine is None:
            return {"ok": False, "reason": "training_engine 未初始化"}
        facade._train_engine.cancel_training()
        return {"ok": True}
    except Exception as e:
        return {"ok": False, "reason": str(e)}


def list_model_versions(facade):
    """列出所有LoRA模型版本。"""
    try:
        if facade._train_versions is None:
            return {"ok": False, "reason": "model_version_manager 未初始化"}
        return {"ok": True, "data": facade._train_versions.list_versions()}
    except Exception as e:
        return {"ok": False, "reason": str(e)}


def rollback_model_version(facade, version_id):
    """回滚到指定模型版本。"""
    try:
        if facade._train_versions is None:
            return {"ok": False, "reason": "model_version_manager 未初始化"}
        return facade._train_versions.rollback(version_id)
    except Exception as e:
        return {"ok": False, "reason": str(e)}


def check_auto_training_trigger(facade):
    """后台周期检查是否满足自动训练条件。"""
    try:
        if facade._train_engine is None:
            return {"ok": False, "reason": "training_engine 未初始化"}
        return facade._train_engine.check_auto_trigger()
    except Exception as e:
        return {"ok": False, "reason": str(e)}


def get_model_status(facade) -> dict:
    """返回 L1/L2/L3 网关状态、当前 LoRA 适配器与加载情况。"""
    try:
        llm = facade.services.get("llm")
        if llm is None:
            return {"ok": False, "error": "llm 服务未就绪"}
        return {"ok": True, "data": llm.get_status()}
    except Exception as e:
        logger.exception("get_model_status 失败")
        return {"ok": False, "error": str(e)}


def list_lora_adapters(facade) -> dict:
    """列出 models_local/lora/ 下可用的 LoRA 适配器。"""
    try:
        llm = facade.services.get("llm")
        if llm is None:
            return {"ok": False, "error": "llm 服务未就绪"}
        return {"ok": True, "data": {
            "adapters": llm.list_lora_adapters(),
            "current": llm.get_current_lora(),
        }}
    except Exception as e:
        logger.exception("list_lora_adapters 失败")
        return {"ok": False, "error": str(e)}


def select_lora_adapter(facade, name: str) -> dict:
    """切换 LoRA 适配器（L2 已加载时下次调用自动重载）。"""
    try:
        llm = facade.services.get("llm")
        if llm is None:
            return {"ok": False, "error": "llm 服务未就绪"}
        llm.select_lora_adapter(name)
        return {"ok": True, "data": {"current": llm.get_current_lora()}}
    except Exception as e:
        logger.exception("select_lora_adapter 失败")
        return {"ok": False, "error": str(e)}


def mark_good_reply(facade, reply_text: str, context: Any = None, person_id: Any = None) -> dict:
    """用户标记"好的回复"，落入 training_data 表供后续 LoRA 微调。"""
    try:
        llm = facade.services.get("llm")
        if llm is None:
            return {"ok": False, "error": "llm 服务未就绪"}
        rid = llm.mark_good_reply(
            reply_text,
            context=str(context) if context is not None else None,
            person_id=str(person_id) if person_id is not None else None,
        )
        return {"ok": True, "data": {"id": rid}}
    except Exception as e:
        logger.exception("mark_good_reply 失败")
        return {"ok": False, "error": str(e)}


def get_training_stats(facade) -> dict:
    """返回训练数据统计：总数 / 按人物 / 按来源模型分组。"""
    try:
        llm = facade.services.get("llm")
        if llm is None:
            return {"ok": False, "error": "llm 服务未就绪"}
        return {"ok": True, "data": llm.get_training_stats()}
    except Exception as e:
        logger.exception("get_training_stats 失败")
        return {"ok": False, "error": str(e)}


