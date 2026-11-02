# -*- coding: utf-8 -*-
"""W6-2b：chat_importer occupation 亲属分句过滤回归测试。

覆盖（R3/R4/W5 连坐修复链）：
  a) 「我爸是医生，我是学生」       -> 学生        （R3 自述不被亲属连坐）
  b) 「我爸职业是医生」             -> None        （家人职业仍排除）
  c) 「我爸职业是老师，我职业也是老师」-> 老师        （W5 all 连坐修复端到端）
  d) 「我的专升本是网课」            -> 学生（专升本在读）（蛋卷真实信号）
  e) 「我在上课的时候不能玩手机」    -> None        （场景描述非身份自述）

只测 _extract_occupation_birthday 的 occupation 分支，不碰 DB / 网络。
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from services.chat_importer import _extract_occupation_birthday  # noqa: E402


def _occ(text: str):
    return _extract_occupation_birthday([text], all_messages=[]).get("occupation")


def test_a_self_student_not_killed_by_family():
    assert _occ("我爸是医生，我是学生") == "学生"


def test_b_family_occupation_rejected():
    assert _occ("我爸职业是医生") is None


def test_c_self_occupation_no_chain_kill():
    # 亲属分句也提到"老师"，但"我职业也是老师"是自述分句，all() 不连坐
    assert _occ("我爸职业是老师，我职业也是老师") == "老师"


def test_d_zhuanshengbei_real_signal():
    assert _occ("我的专升本是网课") == "学生（专升本在读）"


def test_e_scenario_not_student_identity():
    assert _occ("我在上课的时候不能玩手机") is None
