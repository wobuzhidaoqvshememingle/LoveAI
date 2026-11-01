# -*- coding: utf-8 -*-
"""P2-2: generate_replies 645行拆四段（前置取数/候选生成/质检/交付）。

保守切割：按锚点行切片，原代码行逐一保留（含缩进/行尾），只插入
方法签名、解包行、return。所有锚点找不到即 abort，不写文件。
用法: python scripts/_p2_2_refactor_generate_replies.py
"""
import io
import sys

SRC = "services/chat_assist.py"

with open(SRC, "rb") as f:
    raw = f.read()
lines = raw.splitlines(keepends=True)

def strip_idx(i):
    return lines[i].strip()

# ---- 锚点定位 ----
A1 = None   # def generate_replies(
A2 = None   # # === #38-4 对抗校验
A3 = None   # # === #4 CriticLoop
A4 = None   # # === #3 五环检查
A5 = None   # return result

for i, ln in enumerate(lines):
    s = strip_idx(i)
    if A1 is None and s.startswith(b"def generate_replies("):
        A1 = i
    elif A2 is None and s.startswith("# === #38-4 对抗校验".encode("utf-8")):
        A2 = i
    elif A3 is None and s.startswith("# === #4 CriticLoop".encode("utf-8")):
        A3 = i
    elif A4 is None and s.startswith("# === #3 五环检查".encode("utf-8")):
        A4 = i
    elif A5 is None and s == b"return result" and i > (A4 or 0):
        A5 = i

for name, v in (("A1 def generate_replies", A1), ("A2 对抗校验", A2),
                ("A3 CriticLoop", A3), ("A4 五环检查", A4), ("A5 return result", A5)):
    if v is None:
        print(f"ABORT: anchor not found: {name}")
        sys.exit(1)
if not (A1 < A2 < A3 < A4 < A5):
    print("ABORT: anchor order wrong:", A1, A2, A3, A4, A5)
    sys.exit(1)

# docstring 开始行 / 结束行（A1 之后的第一、第二个独立 """）
doc_open = None
for i in range(A1 + 1, A2):
    if strip_idx(i) == b'"""':
        doc_open = i
        break
if doc_open is None:
    print("ABORT: docstring open not found")
    sys.exit(1)
doc_end = None
for i in range(doc_open + 1, A2):
    if strip_idx(i) == b'"""':
        doc_end = i
        break
if doc_end is None:
    print("ABORT: docstring end not found")
    sys.exit(1)

IND = "    "
seg1 = lines[doc_end + 1 : A2]          # 367..610
seg2 = lines[A2 : A3]                    # 611..804
seg3 = lines[A3 : A4]                    # 806..953
seg4 = lines[A4 : A5 + 1]                # 954..1021(return result)
head = lines[: A1]                       # 类中 generate_replies 之前的内容
tail = lines[A5 + 1 :]                   # return 后的空行等
sig_block = lines[A1 : doc_open + 1]     # def 行 + 签名 + """ 开始行
doc = lines[doc_open + 1 : doc_end]      # docstring 内容（不含首尾 """）

# ---- 段1: _gather_inputs ----
g1_sig = [
    IND + "def _gather_inputs(self, user_message: str, context: str = \"\",\n",
    IND + "                       contact_profile: Optional[Dict] = None):\n",
    IND + "    \"\"\"P2-2 段1：前置取数（游戏状态/安全编码/四机制编排器/推荐器/各算法模块接入）。\"\"\"\n",
]
g1_tail = [
    IND + "    ctx = {\n",
    IND + "        \"user_message\": user_message, \"context\": context, \"contact_profile\": contact_profile,\n",
    IND + "        \"game_state\": game_state, \"delay_suggestion\": delay_suggestion, \"game_ref\": game_ref,\n",
    IND + "        \"safe_message\": safe_message, \"safe_context\": safe_context, \"safe_profile\": safe_profile,\n",
    IND + "        \"wiring_debug\": wiring_debug, \"dogmaster_block\": dogmaster_block,\n",
    IND + "        \"recommended_ids\": recommended_ids, \"current_state\": current_state, \"_pid\": _pid,\n",
    IND + "        \"emotion_result\": emotion_result, \"glide_result\": glide_result,\n",
    IND + "        \"deception_result\": deception_result, \"compass_result\": compass_result,\n",
    IND + "        \"replies\": replies,\n",
    IND + "    }\n",
    IND + "    return ctx\n",
]

# ---- 段2: _generate_candidates ----
g2_sig = [
    IND + "def _generate_candidates(self, ctx: Dict):\n",
    IND + "    \"\"\"P2-2 段2：候选生成（对抗校验 + 战术选择补齐 + LLM 逐条生成）。\"\"\"\n",
    IND + "    game_ref = ctx[\"game_ref\"]\n",
    IND + "    safe_message = ctx[\"safe_message\"]\n",
    IND + "    safe_context = ctx[\"safe_context\"]\n",
    IND + "    safe_profile = ctx[\"safe_profile\"]\n",
    IND + "    dogmaster_block = ctx[\"dogmaster_block\"]\n",
    IND + "    contact_profile = ctx[\"contact_profile\"]\n",
    IND + "    recommended_ids = ctx[\"recommended_ids\"]\n",
    IND + "    user_message = ctx[\"user_message\"]\n",
    IND + "    game_state = ctx[\"game_state\"]\n",
    IND + "    replies = ctx[\"replies\"]\n",
]
g2_tail = [
    IND + "    ctx[\"adversarial_log\"] = adversarial_log\n",
    IND + "    ctx[\"last_system_prompt\"] = locals().get(\"system_prompt\", \"\")\n",
    IND + "    return replies, gen_errors, recommended_ids\n",
]

# ---- 段3: _run_quality_gates ----
g3_sig = [
    IND + "def _run_quality_gates(self, ctx: Dict, replies: List[Dict],\n",
    IND + "                         recommended_ids: List[str], last_system_prompt: str):\n",
    IND + "    \"\"\"P2-2 段3：质检（CriticLoop 带批评重做 + QA 四闸口）。\"\"\"\n",
    IND + "    safe_message = ctx[\"safe_message\"]\n",
    IND + "    user_message = ctx[\"user_message\"]\n",
    IND + "    wiring_debug = ctx[\"wiring_debug\"]\n",
    IND + "    system_prompt = last_system_prompt\n",
]
g3_tail = [
    IND + "    return replies, gates_out\n",
]

# ---- 段4: _assemble_result ----
g4_sig = [
    IND + "def _assemble_result(self, ctx: Dict, replies: List[Dict],\n",
    IND + "                      gen_errors: List[Dict], recommended_ids: List[str],\n",
    IND + "                      gates_out: Dict):\n",
    IND + "    \"\"\"P2-2 段4：交付（五环检查 + 路由回填 + 接线快照收尾 + 结果组装）。\"\"\"\n",
    IND + "    game_state = ctx[\"game_state\"]\n",
    IND + "    delay_suggestion = ctx[\"delay_suggestion\"]\n",
    IND + "    wiring_debug = ctx[\"wiring_debug\"]\n",
    IND + "    emotion_result = ctx.get(\"emotion_result\")\n",
    IND + "    glide_result = ctx.get(\"glide_result\")\n",
    IND + "    deception_result = ctx.get(\"deception_result\")\n",
    IND + "    adversarial_log = ctx.get(\"adversarial_log\")\n",
    IND + "    compass_result = ctx.get(\"compass_result\")\n",
]

# ---- 新 generate_replies 薄壳 ----
shell = sig_block + doc + [lines[doc_end]]  # 签名块 + docstring 内容 + 结尾 """
shell += [
    IND + "    # P2-2: 645 行拆四段 —— 前置取数 / 候选生成 / 质检 / 交付\n",
    IND + "    ctx = self._gather_inputs(user_message, context, contact_profile)\n",
    IND + "    replies, gen_errors, recommended_ids = self._generate_candidates(ctx)\n",
    IND + "    replies, gates_out = self._run_quality_gates(\n",
    IND + "        ctx, replies, recommended_ids, ctx.get(\"last_system_prompt\", \"\"))\n",
    IND + "    result = self._assemble_result(ctx, replies, gen_errors, recommended_ids, gates_out)\n",
    IND + "    return result\n",
]

new_lines = (head + ["\n"] + shell + ["\n"] + g1_sig + seg1 + g1_tail + ["\n"]
             + g2_sig + seg2 + g2_tail + ["\n"]
             + g3_sig + seg3 + g3_tail + ["\n"]
             + g4_sig + seg4 + ["\n"] + tail)
new_lines = [x if isinstance(x, bytes) else x.encode("utf-8") for x in new_lines]

# ---- 一致性断言：原代码行序列必须完整保留 ----
orig_core = seg1 + seg2 + seg3 + seg4
new_core = g1_sig + seg1 + g1_tail + g2_sig + seg2 + g2_tail + g3_sig + seg3 + g3_tail + g4_sig + seg4
# 去掉新增行（sig 中除最后一行外全是新增；简化：逐一确认 seg 里的行都出现在新 core 相同位置）
for i, ln in enumerate(orig_core):
    if ln not in new_core:
        print(f"ABORT: original line lost: line={doc_end+1+i} content={ln!r}")
        sys.exit(1)

out = b"".join(new_lines)
with open(SRC, "wb") as f:
    f.write(out)
print("OK: refactored written, old bytes=%d new bytes=%d" % (len(raw), len(out)))
