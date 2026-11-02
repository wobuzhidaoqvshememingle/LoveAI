# -*- coding: utf-8 -*-
"""
LoveAI 感受反应链 + 身份连续性 · 回复管线端到端冒烟（2026-10-28）
=================================================================
独立临时 state_path，不污染生产 .state。复刻 app/service_facade.py
_run_analysis 里接好的拼装逻辑：
  1. 用户消息进来 -> define_affect -> record_reaction(pid, reading, tmp)
  2. 拼装 system_prompt：身份块【我是谁】置顶 -> 当前情绪状态块 -> 原 prompt
跑法： .venv\\Scripts\\python.exe scripts\\smoke_affect_pipeline_20261028.py
"""
import os
import sys
import tempfile

sys.stdout.reconfigure(encoding="utf-8")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
sys.path.insert(0, ROOT)

from services.affect_definer import define_affect, record_reaction, current_reaction  # noqa: E402
from services.identity_state import IdentityState  # noqa: E402

PID = "smoke_pid"
USER_MSG = "他又忘了我们的纪念日，答应过的事又做不到，我真的气死了！"

_tmp = tempfile.mkdtemp(prefix="loveai_smoke_")
REACT_STATE = os.path.join(_tmp, "affect_reactions.json")
IDENTITY_DIR = os.path.join(_tmp, "identity")
os.makedirs(IDENTITY_DIR, exist_ok=True)

# ---------- 1. 用户消息进来：判定 + 落短期连锁状态（复刻 0.5 步） ----------
reading = define_affect(USER_MSG)
print(f"[1] define_affect -> tag={reading.tag} intensity={reading.intensity} reason={reading.attribution}")
rec_eff = record_reaction(PID, reading, state_path=REACT_STATE)
print(f"[2] record_reaction -> active={rec_eff['active']} tone={rec_eff['tone']} "
      f"reply_length={rec_eff['reply_length']} turns_remaining={rec_eff['turns_remaining']}")

# ---------- 2. 拼装 system_prompt（复刻 service_facade 注入段，逐行一致） ----------
ORIGINAL_PROMPT = "你是恋爱关系分析专家。请对以下聊天记录进行结构化分析，严格按照8个模块输出JSON格式。"

identity = IdentityState(IDENTITY_DIR)  # 临时 identity_state.json，不碰生产
identity.set_persona(PID, "温柔学姐小满", "暧昧中")
identity.record_turn(PID, "聊纪念日那天")

_inject_parts = []
# (a) 身份块置顶
_id_block = identity.inject(PID)
if _id_block:
    _inject_parts.append(_id_block)
# (b) 当前情绪块（只调一次 current_reaction）
_eff = current_reaction(PID, state_path=REACT_STATE)
if _eff and _eff.get("active"):
    _tone_map = {"colder": "偏冷", "gentle": "偏温柔",
                 "livelier": "偏活泼", "cautious": "偏谨慎",
                 "relaxed": "放松"}
    _len_map = {"shorter": "偏短"}
    _tone = _tone_map.get(_eff.get("tone"))
    _length = _len_map.get(_eff.get("reply_length"))
    if _tone or _length:
        _style_bits = []
        if _tone:
            _style_bits.append("语气" + _tone)
        if _length:
            _style_bits.append("回复" + _length)
        _inject_parts.append(
            f"[当前情绪状态] {_eff.get('tag')}（强度{_eff.get('intensity')}）\n"
            f"回复风格：{'、'.join(_style_bits)}"
            f"（接下来{_eff.get('turns_remaining')}轮保持）"
        )
system_prompt = ("\n".join(_inject_parts) + "\n" + ORIGINAL_PROMPT) if _inject_parts else ORIGINAL_PROMPT

print("\n========== 最终 system_prompt 原样打印 ==========")
print(system_prompt)
print("===============================================\n")

# ---------- 3. 断言 ----------
checks = {
    "含【我是谁】": "【我是谁】" in system_prompt,
    "含 [当前情绪状态] angry（强度7）": "[当前情绪状态] angry（强度7）" in system_prompt,
    "含 偏冷": "偏冷" in system_prompt,
    "含 偏短": "偏短" in system_prompt,
}
for k, v in checks.items():
    print(f"[{'PASS' if v else 'FAIL'}] {k}")
if not all(checks.values()):
    sys.exit(1)
print("SMOKE ALL PASS")
