# -*- coding: utf-8 -*-
"""
LoveAI v2.0 - 聊天风格增强器（chat_style_enhancer）单元测试

覆盖：
  1. 基础块永远非空（None / 空 dict / active=False / 全空参数），且含【聊天风格要求】
  2. 8 个情绪 tag 各带对应语气词 / emoji 提示（查表命中）
  3. persona 口头禅关键词匹配（温柔学姐 / 傲娇女友 / 默认口癖）
  4. 空 effect / 空 persona / 脏输入不崩
  5. 反AI腔关键词都在基础块里
"""
import os
import sys
import unittest

_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from services.chat_style_enhancer import build_style_block  # noqa: E402


def _eff(tag: str, intensity: int = 6) -> dict:
    """造一个 active=True 的 effect 样例（对齐 current_reaction 字段）。"""
    return {
        "active": True,
        "tag": tag,
        "intensity": intensity,
        "tone": None,
        "reply_length": None,
        "turns_remaining": 3,
    }


class TestBaseBlock(unittest.TestCase):
    """基础块：任何输入都非空、含标题、反AI腔关键词齐全。"""

    def test_always_non_empty(self):
        for eff in (None, {}, {"active": False}, {"active": False, "tag": "angry"}):
            out = build_style_block(eff)
            self.assertTrue(out.strip(), f"空串: eff={eff}")
            self.assertIn("【聊天风格要求】", out)

    def test_no_args_at_all(self):
        out = build_style_block()
        self.assertTrue(out.strip())
        self.assertIn("【聊天风格要求】", out)

    def test_anti_ai_keywords_present(self):
        """反AI腔黑名单词必须在基础块里（作为被删对象出现）。"""
        out = build_style_block()
        for kw in ("首先", "其次", "此外", "综上所述", "赋能", "闭环", "格局",
                   "在当今时代", "不是A而是B", "希望对你有帮助"):
            self.assertIn(kw, out, f"缺反AI腔关键词: {kw}")

    def test_mixed_emotion_line_present(self):
        out = build_style_block(_eff("happy", 8))
        self.assertIn("混着", out)


class TestEmotionTags(unittest.TestCase):
    """8 个 tag 各带对应语气词 / emoji 提示。"""

    def test_all_eight_tags(self):
        anchors = {
            "angry": "😤",
            "happy": "🥰",
            "sad": "😔",
            "anxious": "😰",
            "safe": "😊",
            "disappointed": "不主动找话",
            "surprised": "😳",
            "neutral": "普通闲聊",
        }
        for tag, anchor in anchors.items():
            out = build_style_block(_eff(tag, 6))
            self.assertIn("【聊天风格要求】", out, tag)
            self.assertIn(anchor, out, f"tag={tag} 缺锚点 {anchor}")

    def test_angry_wording(self):
        out = build_style_block(_eff("angry", 7))
        self.assertIn("我真服了", out)

    def test_happy_wording(self):
        out = build_style_block(_eff("happy", 8))
        self.assertIn("绝了", out)

    def test_sad_wording(self):
        out = build_style_block(_eff("sad", 6))
        self.assertIn("唉", out)

    def test_anxious_wording(self):
        out = build_style_block(_eff("anxious", 6))
        self.assertIn("怎么办", out)

    def test_disappointed_wording(self):
        out = build_style_block(_eff("disappointed", 6))
        self.assertIn("行吧", out)

    def test_surprised_wording(self):
        out = build_style_block(_eff("surprised", 7))
        self.assertIn("真假的", out)

    def test_inactive_effect_falls_back_neutral(self):
        """effect 存在但 active=False → 中性档，不带任何 tag 专属 emoji。"""
        out = build_style_block({"active": False, "tag": "angry", "intensity": 9})
        self.assertIn("普通闲聊", out)
        self.assertNotIn("😤", out)


class TestPersonaCatchphrase(unittest.TestCase):
    """persona 口头禅关键词匹配。"""

    def test_gentle_xiaoman(self):
        out = build_style_block(_eff("neutral", 1), persona="温柔学姐小满")
        self.assertIn("害", out)
        self.assertIn("就是说", out)

    def test_tsundere_girlfriend(self):
        out = build_style_block(_eff("neutral", 1), persona="傲娇女友")
        self.assertIn("切", out)
        self.assertIn("才不是呢", out)

    def test_genki(self):
        out = build_style_block(_eff("neutral", 1), persona="元气甜妹小桃")
        self.assertIn("冲冲冲", out)

    def test_cold(self):
        out = build_style_block(_eff("neutral", 1), persona="高冷御姐")
        self.assertIn("随便", out)

    def test_default_persona(self):
        out = build_style_block(persona="")
        self.assertIn("emm", out)

    def test_unmatched_persona_falls_back(self):
        out = build_style_block(persona="路人甲")
        self.assertIn("emm", out)


class TestRobustness(unittest.TestCase):
    """空 effect / 空 persona / 脏输入不崩。"""

    def test_none_everything(self):
        out = build_style_block(effect=None, persona=None, relation=None)
        self.assertTrue(out.strip())
        self.assertIn("【聊天风格要求】", out)

    def test_garbage_effect(self):
        out = build_style_block(effect={"garbage": 1})
        self.assertTrue(out.strip())
        out2 = build_style_block(effect="not a dict", persona=123, relation=456)
        self.assertTrue(out2.strip())

    def test_relation_line_only_when_given(self):
        out_no = build_style_block(persona="温柔学姐小满", relation="")
        self.assertNotIn("【关系参照】", out_no)
        out_yes = build_style_block(persona="傲娇女友", relation="恋爱中")
        self.assertIn("恋爱中", out_yes)


if __name__ == "__main__":
    unittest.main()
