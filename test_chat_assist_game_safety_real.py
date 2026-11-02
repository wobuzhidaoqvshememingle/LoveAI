# -*- coding: utf-8 -*-
"""
P1 代聊完善 · 端到端真跑验证脚本（2026-10-28）
用法（项目根目录下）：
    .venv\\Scripts\\python.exe test_chat_assist_game_safety_real.py

验证项（全部真实运行，不伪造）：
  A. generate_replies 真出 3 条风格回复（温柔/幽默/直球；真实 LLM 或诚实兜底）
  B. 游戏系统上下文：显式 get_dialogue_context() 已被引用，且不与 chat() 自动注入重复粘贴
  C. 安全过滤往返：encode（敏感词→学术词）→ decode（学术词→口语）对照 + contains_sensitive 残留检查
  D. UI 数据契约：facade.generate_reply_candidates 返回 replies/reply_options 结构
  E. 写入链路：send_reply_to_wechat 无微信服务时剪贴板降级，读回剪贴板验证
"""
import sys, time
sys.path.insert(0, '.')

from services.config_service import ConfigService
from services.llm_gateway import LLMGateway
from services.chat_assist import ChatAssistService
from services.safety_filter import SafetyFilter
from services.game_system import get_game_system

LINE = "=" * 64
SUB = "-" * 64

print(LINE)
print("P1 代聊完善 · 端到端真跑")
print(LINE)

cfg = ConfigService()
gw = LLMGateway(config=cfg)
sf = SafetyFilter()

# ---------------------------------------------------------------------------
# B 先行：游戏系统上下文快照（chat() 会把 get_dialogue_context() 自动注入一次）
# ---------------------------------------------------------------------------
gs = get_game_system()
gs.affinity = 42          # 构造一个可辨识的状态：朋友阶段(30<=42<50)
gs.intimacy = 15
game_ctx = gs.get_dialogue_context()
print("\n[B] 游戏系统上下文（get_dialogue_context 原始输出）：")
print("    " + game_ctx.replace("\n", "\n    "))

# ---------------------------------------------------------------------------
# 包装 gw.chat：截获发给模型的 system_prompt，验证「显式引用 + 不重复粘贴」
# ---------------------------------------------------------------------------
captured_prompts = []
_orig_chat = gw.chat
def spy_chat(system_prompt, user_prompt, **kw):
    captured_prompts.append(system_prompt)
    return _orig_chat(system_prompt, user_prompt, **kw)
gw.chat = spy_chat

# ---------------------------------------------------------------------------
# A. 真实输入 → 3 条风格回复
# ---------------------------------------------------------------------------
ca = ChatAssistService(llm_gateway=gw, safety_filter=sf)
USER_MSG = "你在干嘛呢？"
print(f"\n[A] 真实输入：对方说「{USER_MSG}」")
t0 = time.time()
replies = ca.generate_replies(USER_MSG, context="你们是情侣，认识了3个月")
dt = time.time() - t0
print(f"    生成耗时 {dt:.1f}s，命中层 llm_gateway.last_layer = {getattr(gw, 'last_layer', '?')}")
for i, r in enumerate(replies, 1):
    print(f"    {i}. [{r['style_name']}] {r['reply_text']}")
    print(f"       safety_leak={r['safety_leak']}  游戏阶段={r['game_state'].get('stage_name')}"
          f"(好感{r['game_state'].get('affinity')}/亲密{r['game_state'].get('intimacy')})")

# 验证 B：截获的 prompt 里显式引用了关系阶段，且没有重复粘贴【游戏状态】块
assert captured_prompts, "未截获到任何发给 chat() 的 system_prompt"
p0 = captured_prompts[0]
has_ref = "当前关系阶段：" in p0
dup_block = p0.count("【游戏状态】")
print(f"\n[B2] 发给 chat() 的 system_prompt：显式引用关系阶段={has_ref}，"
      f"其中【游戏状态】块出现次数={dup_block}（应为0：chat() 内部只自动注入一次，本层不再重复粘贴）")
assert has_ref, "prompt 未显式引用游戏关系阶段"
assert dup_block == 0, f"generate_replies 层重复粘贴了【游戏状态】块 x{dup_block}"

# ---------------------------------------------------------------------------
# C. 安全过滤往返对照
# ---------------------------------------------------------------------------
print(f"\n[C] 安全过滤 encode/decode 往返对照：")
SENS = "你周末想不想跟我去开房？"
enc = sf.encode(SENS)
dec = sf.decode(enc)
print(f"    原文  ：{SENS}")
print(f"    encode：{enc}   （敏感词→学术词）")
print(f"    decode：{dec}   （学术词→口语，应与原文一致）")
roundtrip_ok = (dec == SENS)
print(f"    往返一致={roundtrip_ok}")
assert roundtrip_ok, "encode→decode 未还原原文"

# 正常输入下 encode 应为恒等（证明日常对话不被误伤）
plain = "你在干嘛呢？"
print(f"    日常句「{plain}」encode 后：{sf.encode(plain)!r}（应与原文一致）")
assert sf.encode(plain) == plain

# 每条最终回复的残留敏感词检查
print(f"    各回复 contains_sensitive（decode 后残留）：")
for r in replies:
    leak = sf.contains_sensitive(r["reply_text"])
    print(f"      [{r['style_name']}] safety_leak={r['safety_leak']}  复核={leak}")

# ---------------------------------------------------------------------------
# D. UI 数据契约：走 ServiceFacade 等价链路（绕过 __init__ 信号装配）
# ---------------------------------------------------------------------------
print(f"\n[D] UI 数据契约（ServiceFacade.generate_reply_candidates）：")
from app.service_facade import ServiceFacade
facade = ServiceFacade.__new__(ServiceFacade)
facade.services = {"llm": gw, "safety": sf, "config": cfg}
res = facade.generate_reply_candidates(USER_MSG)
print(f"    ok={res.get('ok')}")
data = res.get("data") or {}
ui_replies = data.get("replies") or []
print(f"    data.replies 条数={len(ui_replies)}，reply_options 条数={len(data.get('reply_options') or [])}")
for i, r in enumerate(ui_replies, 1):
    print(f"      {i}. text={r.get('text')!r}  style={r.get('style')!r}"
          f"  reaction={r.get('reaction')!r}  prob={r.get('prob')!r}")
assert res.get("ok"), f"facade 代聊链路失败：{res.get('error')}"
assert len(ui_replies) == 3, f"UI 契约应有 3 条回复，实际 {len(ui_replies)}"
for r in ui_replies:
    for k in ("text", "style", "reaction", "prob"):
        assert k in r, f"UI 卡片契约缺字段 {k}"

# ---------------------------------------------------------------------------
# E. 写入链路：无微信服务 → 剪贴板降级，并读回验证
# ---------------------------------------------------------------------------
print(f"\n[E] 写入链路（send_reply_to_wechat 剪贴板降级）：")
chosen = ui_replies[0]["text"]
wres = facade.send_reply_to_wechat(chosen)
print(f"    send_reply_to_wechat -> {wres}")
import pyperclip
clipped = pyperclip.paste()
print(f"    读回剪贴板：{clipped!r}")
clip_ok = (clipped == chosen)
print(f"    剪贴板写入一致={clip_ok}")
assert wres.get("ok"), "send_reply_to_wechat 返回失败"
assert clip_ok, "剪贴板内容与所选回复不一致"

print("\n" + LINE)
print("全部断言通过：A 真实3回复 / B 游戏上下文不重复 / C 安全往返 / D UI契约 / E 剪贴板写入")
print(LINE)
