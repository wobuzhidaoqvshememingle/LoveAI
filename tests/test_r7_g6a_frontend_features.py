# -*- coding: utf-8 -*-
"""R7 组G6a 需求前端/桌宠接通 —— 单测（headless，不启动 GUI / E2E 只读）。

覆盖 11 条需求的"补全后"行为：
  item1  桌宠第 6 表情（angry 独立脸）—— 静态源码断言
  item2  回复建议三分支后续剧本 + 教程库检索源接通
  item3  数字分身续演入口（存在性冒烟）
  item4  自我成长咨询 + 单人/双人（存在性冒烟）
  item5  分身校准：反例库最近 3 条注入 + 准确率档案视图
  item6  冷启动 5 关键问题 + 「训练中」标注
  item7  英雄墙（存在性冒烟）
  item8  预置技能 5 个逐项补齐
  item9  后果概率三档（开心60/无所谓30/生气10）计算
  item10 「无设备练习」放权任务
  item11 「现在该怎么办」行动面板（策略1+任务3+话术3+风险1）
"""
from __future__ import annotations

import os
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


# --------------------------------------------------------------------------- #
# item8：预置技能 5 个
# --------------------------------------------------------------------------- #
def test_item8_preset_skills_five():
    from services.script_library import (
        list_preset_skills, get_preset_skill, SCENES, pick_scripts,
    )
    skills = list_preset_skills()
    ids = [s["skill_id"] for s in skills]
    # 5 个预置技能齐全
    assert ids == ["invite", "fight_repair", "cold_read",
                   "get_back_together", "date_planning"]
    # 每个技能都挂到一个有话术的场景
    for s in skills:
        assert s["scene"] in SCENES, f"技能 {s['name']} 场景缺失"
        assert len(SCENES[s["scene"]]) >= 8, f"技能 {s['name']} 话术过少"
        assert s["steps"], f"技能 {s['name']} 无引导步骤"
    # 新增的三个场景可被 pick_scripts 取出
    for scene in ("冷读", "约会策划", "分手复合"):
        assert len(pick_scripts(scene, k=2)) == 2
    assert get_preset_skill("invite")["name"] == "邀约"
    assert get_preset_skill("__nope__") is None


# --------------------------------------------------------------------------- #
# item9：后果概率三档
# --------------------------------------------------------------------------- #
def test_item9_consequence_three_tier_prior():
    from services.next_step_predictor import consequence_three_tier
    # 样本不足 → 默认先验 60/30/10
    out = consequence_three_tier({}, n_samples=0)
    assert out["source"] == "prior"
    assert out["happy"] == pytest.approx(0.60)
    assert out["neutral"] == pytest.approx(0.30)
    assert out["angry"] == pytest.approx(0.10)
    assert out["pct"] == {"开心": 60.0, "无所谓": 30.0, "生气": 10.0}


def test_item9_consequence_three_tier_samples():
    from services.next_step_predictor import consequence_three_tier
    # 80 次抽样：Y1/Y2=40 开心, Y3=20 无所谓, 其余=20 生气
    buckets = {"Y1": 25, "Y2": 15, "Y3": 20, "Y4": 8, "Y5": 6, "Y6": 4, "Y7": 2}
    out = consequence_three_tier(buckets, n_samples=80)
    assert out["source"] == "samples"
    assert out["happy"] == pytest.approx(40 / 80)
    assert out["neutral"] == pytest.approx(20 / 80)
    assert out["angry"] == pytest.approx(20 / 80)
    # 三档严格和=1.0
    assert round(out["happy"] + out["neutral"] + out["angry"], 4) == 1.0


# --------------------------------------------------------------------------- #
# item5：反例库最近 3 条注入 + 准确率档案视图
# --------------------------------------------------------------------------- #
def test_item5_counterexamples_last_three():
    from services.calibration_runner import collect_counterexamples
    preds = [
        {"person_id": "p1", "user_message": "m1", "main_class": "Y1",
         "confidence": 0.8, "synth_actual": "Y1", "synth_actual_emotion": "开心",
         "hit": 1},   # 对
        {"person_id": "p1", "user_message": "m2", "main_class": "Y1",
         "confidence": 0.7, "synth_actual": "Y5", "synth_actual_emotion": "愤怒",
         "hit": 0},  # 反例1
        {"person_id": "p2", "user_message": "m3", "main_class": "Y2",
         "confidence": 0.6, "synth_actual": "Y4", "synth_actual_emotion": "冷淡",
         "hit": 0},  # 反例2
        {"person_id": "p2", "user_message": "m4", "main_class": "Y1",
         "confidence": 0.9, "synth_actual": "Y6", "synth_actual_emotion": "",
         "hit": 0},  # 反例3
        {"person_id": "p3", "user_message": "m5", "main_class": "Y1",
         "confidence": 0.9, "synth_actual": "Y3", "synth_actual_emotion": "平静",
         "hit": 0},  # 反例4（只取最近3条）
    ]
    ce = collect_counterexamples(preds, k=3)
    assert len(ce) == 3
    # 最近 3 条 = m2? 不，按顺序最后3条反例 = m3/m4/m5
    assert [c["user_message"] for c in ce] == ["m3", "m4", "m5"]
    assert ce[0]["predicted"]["y"] == "Y2"
    assert ce[0]["actual"]["y"] == "Y4"


def test_item5_calibration_archive_view():
    from services.calibration_runner import build_calibration_archive_view
    result = {
        "aggregate": {"hit_rate": 0.6, "ece": 0.12, "calib_factor": 0.95,
                      "n": 10, "recalibration_suggestion": "ok"},
        "per_scenario": [
            {"person_id": "p", "user_message": "a", "main_class": "Y1",
             "synth_actual": "Y1", "confidence": 0.8, "hit": 1},
            {"person_id": "p", "user_message": "b", "main_class": "Y1",
             "synth_actual": "Y5", "confidence": 0.7, "hit": 0},
        ],
        "banner": "合成",
    }
    view = build_calibration_archive_view(result)
    assert view["hit_rate"] == 0.6
    assert view["ece_line"] in ("steady", "watch", "recalibrate")
    assert len(view["counterexamples"]) == 1  # 只有 b 是反例


# --------------------------------------------------------------------------- #
# item6：冷启动 5 关键问题 + 训练中标注
# --------------------------------------------------------------------------- #
def test_item6_cold_start_five_questions():
    from services.cold_start import (
        list_cold_start_questions, cold_start_readiness, REQUIRED_ANSWERS,
    )
    qs = list_cold_start_questions()
    assert REQUIRED_ANSWERS == 5
    assert len(qs) == 5
    for q in qs:
        assert q["options"], f"问题 {q['key']} 无选项"
    # 0/5 → 训练中
    r0 = cold_start_readiness({})
    assert r0["status"] == "training" and r0["label"] == "训练中"
    assert r0["remaining"] == 5
    # 4/5 → 仍训练中，给下一个问题
    partial = {q["key"]: "x" for q in qs[:4]}
    r4 = cold_start_readiness(partial)
    assert r4["status"] == "training" and r4["remaining"] == 1
    assert r4["next"]["key"] == qs[4]["key"]
    # 5/5 → 已就绪
    full = {q["key"]: "x" for q in qs}
    r5 = cold_start_readiness(full)
    assert r5["status"] == "ready" and r5["label"] == "已就绪"
    assert r5["next"] is None


# --------------------------------------------------------------------------- #
# item10：无设备练习放权任务
# --------------------------------------------------------------------------- #
def test_item10_device_free_practice():
    from services.user_ability import (
        build_device_free_practice_task, list_device_free_practice_kinds,
    )
    kinds = list_device_free_practice_kinds()
    assert len(kinds) >= 3
    t = build_device_free_practice_task("twin_rehearse", scene="吵架", minutes=10)
    assert t["needs_device"] is False
    assert t["can_delegate_offline"] is True
    assert t["task_type"] == "device_free_practice"
    assert "吵架" in t["title"]
    # 未知 kind 回落 script_rehearse，不炸
    t2 = build_device_free_practice_task("___nope___")
    assert t2["kind"] == "script_rehearse"


# --------------------------------------------------------------------------- #
# item2：后续剧本 + 教程库检索源（降级安全）
# --------------------------------------------------------------------------- #
def test_item2_followup_script():
    from services.chat_assist import build_followup_script, _attach_followup_and_tutorials
    out = build_followup_script("周末一起吃饭？", persona_type="回避型")
    assert out["reply"].startswith("周末")
    assert len(out["script"]) == 2
    assert all("if_other" in b and "then_you" in b for b in out["script"])


def test_item2_tutorial_source_guarded():
    from services.chat_assist import retrieve_tutorial_sources, _attach_followup_and_tutorials
    # 空 query → []
    assert retrieve_tutorial_sources("") == []
    # 有 query 但无 DB/引擎 → 降级为 []，不抛异常
    res = retrieve_tutorial_sources("邀约")
    assert isinstance(res, list)
    # 挂载到 replies 列表（降级安全）
    replies = [{"text": "周末一起吃饭？"}]
    _attach_followup_and_tutorials(replies, scene="邀约", persona_type="")
    assert "followup_script" in replies[0]


# --------------------------------------------------------------------------- #
# item1：第 6 种表情（静态源码断言，不启动 GUI）
# --------------------------------------------------------------------------- #
def test_item1_sixth_expression_angry():
    ml = (ROOT / "desktop-pet-electron" / "renderer" / "js" / "model-loader.js").read_text(encoding="utf-8")
    appjs = (ROOT / "desktop-pet-electron" / "renderer" / "js" / "app.js").read_text(encoding="utf-8")
    # Live2D 表情映射里 angry → F05 存在
    assert re.search(r"angry\s*:\s*'F05'", ml), "model-loader 缺少 angry→F05 映射"
    # applyEmotion 的 angry 分支现在真正 setExpression('angry')（不再借 surprised）
    m = re.search(r"case 'angry':(.*?)break;", appjs, re.S)
    assert m and "setExpression('angry')" in m.group(1), \
        "app.js angry 分支未接通独立表情"
    # 可达表情集合：idle/thinking/happy/surprised/sleeping + angry = 6
    reachable = re.findall(r"setExpression\('(\w+)'\)", appjs)
    for need in ("idle", "thinking", "happy", "surprised", "sleeping", "angry"):
        assert need in reachable, f"app.js 缺少可达表情 {need}"


# --------------------------------------------------------------------------- #
# item11：行动面板（策略1+任务3+话术3+风险1）
# --------------------------------------------------------------------------- #
def test_item11_action_panel():
    from services.action_panel import build_action_panel
    orch = {
        "scene": {"name": "暧昧", "confidence": 0.8},
        "personality": {"primary": {"label": "回避型"}},
        "strategy": {"recommended": ["先低压力邀约"], "forbidden": ["逼问"]},
        "tasks": [{"title": "发一条轻松开场"}, {"title": "观察回复节奏"},
                  {"title": "顺势抛邀约"}, {"title": "多余的第四条"}],
        "scripts": None,
        "risk_warnings": ["过快推进可能吓跑对方"],
    }
    ap = build_action_panel(orch, persona={})
    # 一眼可见：策略≥1、任务≤3、话术=3、风险=1
    assert len(ap["strategy"]["recommended"]) >= 1
    assert len(ap["tasks"]) == 3
    assert len(ap["scripts"]) == 3
    assert ap["risk_warning"]
    assert ap["summary"]


# --------------------------------------------------------------------------- #
# item3 / item4 / item7：存在性冒烟（已具备，接线不退化）
# --------------------------------------------------------------------------- #
def test_item3_digital_twin_has_continuation():
    src = (ROOT / "services" / "digital_twin.py").read_text(encoding="utf-8")
    assert re.search(r"续演|max_round|rounds|continue", src, re.I)


def test_item4_consult_growth_and_mode():
    src = (ROOT / "services" / "consult_engine.py").read_text(encoding="utf-8")
    assert "自我成长" in src or "growth" in src.lower()
    # 单/双视角切换：self（自我成长咨询）↔ other（对象视角/私教）
    assert re.search(r"self", src) and re.search(r"other", src)
    assert "def consult(" in src and "mode" in src


def test_item7_hero_wall_present():
    from services.medal_service import MedalService
    assert hasattr(MedalService, "get_hero_wall_data")


# 顶部 import re（静态断言用）
import re  # noqa: E402
