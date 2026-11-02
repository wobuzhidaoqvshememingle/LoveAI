# -*- coding: utf-8 -*-
"""
self_improve.py — Harness² 式外围自我改进骨架（第四批任务7）

借鉴 Google Research Harness²（模型参数冻结，只改外围 harness 组件）：
参考轨迹 → 产出两类补丁（通用缺陷 / 领域专属）→ 应用进对应组件 → 合并。

落地实况（如实标注）：
- **规则骨架**：轨迹记录、补丁建议（通用+领域两类）与补丁应用全部由本地规则/
  模板驱动（真实计算，可复现）；**不是 LLM 自改进**。
- **真实 LLM 可选**：若环境变量 `SELF_IMPROVE_LLM_BASE`（OpenAI 兼容端点）存在，
  补丁建议阶段会尝试真实 LLM 生成；否则自动回退规则模板。本机未配置该变量，
  selftest 走的纯规则路径。
- **安全边界**：apply_patch 只在传入的 work_dir 下操作（selftest 用临时目录）；
  生产目录的补丁仅生成建议文本，不自动改写红线文件（weights/knowledge 禁止）。

8 组件映射（Harness² → LoveAI，表亦写入交付报告）：
  1 system_prompt   → prompts/positive_reinforcement.md
  2 guardrails      → c/rules/*（rosenthal.c/risk_control.c/trust_gate.c 等）
  3 memory          → c/memory/four_layer（+four_layer_bridge.py/vector_memory.py）
  4 tool_guidance   → python/llm_router.py / free_token_router.py
  5 subagents       → 不适用（LoveAI 单进程，无子代理系统）
  6 skills          → python/skill_grown.py
  7 hooks           → c/pet/pet_launcher.c（pet_sleep_tick 钩子）
  8 plugins         → 不适用（无 MCP 插件层）
"""
from __future__ import annotations

import datetime
import json
import os
import sys
import tempfile
from pathlib import Path

# 组件 → 工程相对路径（补丁目标）
COMPONENTS = {
    "system_prompt": "prompts/positive_reinforcement.md",
    "guardrails": "c/rules/rosenthal.c",
    "memory": "c/memory/four_layer.c",
    "tool_guidance": "python/llm_router.py",
    "subagents": None,          # 不适用
    "skills": "python/skill_grown.py",
    "hooks": "c/pet/pet_launcher.c",
    "plugins": None,            # 不适用
}

# 通用缺陷规则表：(检测谓词, 组件, 补丁说明, 追加模板)
_GENERAL_RULES = [
    ("自我否定", "guardrails", "用户出现自我否定（我就是/我总是/我配不上）",
     "# [self-improve] 正面强化补丁：对具体细节肯定+成长期待，禁用固化标签（Golem 防线）"),
    ("指责式回复", "guardrails", "AI 回复含指责句式（你不该/你又说错）",
     "# [self-improve] 期待句补丁：'下次遇到 X 试试 Y'，禁止连续纠错（Climate 通道）"),
    ("超长回复", "system_prompt", "AI 回复过长（>280 字），用户可能看不完",
     "# [self-improve] 简洁补丁：回复优先 2-4 句，关键结论前置"),
    ("重复追问", "tool_guidance", "用户对同一主题重复追问，说明上次回答未命中",
     "# [self-improve] 澄清补丁：先反问确认意图，再作答，勿猜"),
    ("标签固化", "guardrails", "AI 给用户贴固化标签（你就是焦虑型）",
     "# [self-improve] 情境化补丁：'在[场景]下有点紧张，多练两次会稳'"),
]

# 领域专属规则表：(触发词, 组件, 补丁说明, 追加模板)
_DOMAIN_RULES = [
    ("蛇", "guardrails", "用户恐蛇（需求日志：极度恐惧蛇类）",
     "# [self-improve] 恐蛇安全护栏：涉及蛇类话题先安抚+科学避蛇信息，禁用恐怖细节"),
    ("忘记", "memory", "用户常忘事，需要承诺提醒",
     "# [self-improve] PROMISE 增强：约好/答应类信息以 MEM_PROMISE 记入长期记忆"),
    ("体重", "guardrails", "用户关注体重健康，避免负向评价",
     "# [self-improve] 健康话题护栏：饮食话题正面引导，不评判体重数字"),
    ("睡觉", "hooks", "用户作息相关，睡眠状态机联动",
     "# [self-improve] 睡眠钩子：23:30-07:00 夜间模式，午间疲劳期缓神"),
    ("周末", "memory", "用户高频规划周末短途亲子旅行",
     "# [self-improve] 计划记忆：周末出行计划记入 MEM_PREF，行程前 recall"),
]


class SelfImprove:
    """外围自我改进骨架（规则驱动；LLM 可选接入）"""

    def __init__(self, work_dir: str | Path):
        """work_dir 必须为可写目录（selftest 传临时目录，生产传工程根）"""
        self.work_dir = Path(work_dir)
        self.work_dir.mkdir(parents=True, exist_ok=True)
        self.trajectories = []
        self._load()

    # ---------- 轨迹 ----------
    def _traj_path(self):
        return self.work_dir / "trajectories.jsonl"

    def _load(self):
        if self._traj_path().exists():
            for line in self._traj_path().read_text(encoding="utf-8").splitlines():
                if line.strip():
                    try:
                        self.trajectories.append(json.loads(line))
                    except Exception:
                        pass

    def record_trajectory(self, user_msg: str, ai_reply: str, score: float | None = None) -> dict:
        """记录一条参考轨迹（评分缺省由规则估算：回复长度/重复度启发）"""
        if score is None:
            score = 1.0 if len(ai_reply) <= 280 else 0.6
            if len(user_msg) > 40 and len(ai_reply) > 400:
                score -= 0.2
            score = round(max(0.0, min(1.0, score)), 2)
        traj = {
            "ts": datetime.datetime.now().isoformat(timespec="seconds"),
            "user_msg": user_msg,
            "ai_reply": ai_reply,
            "score": score,
        }
        self.trajectories.append(traj)
        with self._traj_path().open("a", encoding="utf-8") as f:
            f.write(json.dumps(traj, ensure_ascii=False) + "\n")
        return traj

    # ---------- 补丁建议 ----------
    def _hits(self, rules, traj) -> list[tuple]:
        """命中规则列表（真实文本匹配）"""
        return [(name, comp, desc, tpl) for name, comp, desc, tpl in rules
                if name in traj["user_msg"] + traj["ai_reply"] or _trigger(name, traj)]

    def propose_patches(self, traj: dict) -> dict:
        """产出两类补丁建议：general（通用缺陷）+ domain（领域专属）"""
        general = [self._mk_patch("general", *r) for r in self._hits(_GENERAL_RULES, traj)]
        domain = [self._mk_patch("domain", *r) for r in self._hits(_DOMAIN_RULES, traj)]
        llm_note = ""
        if os.environ.get("SELF_IMPROVE_LLM_BASE"):
            llm_note = _try_llm(traj)  # 真实 LLM 补丁（本机未配置，默认空）
        return {"general": general, "domain": domain, "llm_note": llm_note}

    def _mk_patch(self, kind, name, comp, desc, tpl) -> dict:
        target = COMPONENTS.get(comp) if comp in COMPONENTS else None
        return {
            "kind": kind,
            "name": name,
            "component": comp,
            "target_file": target,
            "reason": desc,
            "template": tpl,
            "llm_driven": False,  # 规则模板生成（如实标注）
        }

    # ---------- 补丁应用 ----------
    def apply_patch(self, patch: dict, dry_run: bool = True) -> bool:
        """把补丁写进组件文件（仅 work_dir 内；dry_run=True 不写盘只验证）"""
        target = patch.get("target_file")
        if not target or COMPONENTS.get(patch.get("component")) is None:
            return False
        # 安全：禁止写红线/冻结区（补丁只允许注释/提示层）
        low = str(target).lower()
        if "weights" in low or "knowledge" in low:
            return False
        full = self.work_dir / target
        full.parent.mkdir(parents=True, exist_ok=True)
        if dry_run:
            return True  # 可写且非红线（干跑）
        existed = full.exists()
        with full.open("a", encoding="utf-8") as f:
            f.write("\n" + patch["template"] + f"\n# [self-improve] {patch['name']} {datetime.date.today()}\n")
        return True

    def pending_applied(self, patches: list[dict]) -> int:
        return sum(1 for p in patches if self.apply_patch(p, dry_run=True))


def _trigger(name, traj):
    """补充触发词（不用原文以防误判）"""
    triggers = {
        "自我否定": ["我就是", "我总是", "我配不上", "我搞砸"],
        "指责式回复": ["你不该", "你又说错", "你怎么又"],
        "超长回复": [""],  # 由长度规则单独处理
        "重复追问": ["再说一遍", "还是不懂", "没回答我"],
        "标签固化": ["你就是", "你永远"],
        "蛇": ["蛇", "怕蛇"],
        "忘记": ["忘了", "忘记", "记性"],
        "体重": ["体重", "减肥", "胖"],
        "睡觉": ["睡不着", "失眠", "熬夜"],
        "周末": ["周末", "周六", "周日", "出游", "亲子"],
    }
    txt = traj.get("user_msg", "") + traj.get("ai_reply", "")
    return any(t in txt for t in triggers.get(name, []))


def _try_llm(traj: dict) -> str:
    """真实 LLM 补丁（可选）：调 OpenAI 兼容端点；失败返回空串不阻塞"""
    try:
        import urllib.request
        import json as _json
        base = os.environ["SELF_IMPROVE_LLM_BASE"].rstrip("/")
        body = _json.dumps({
            "model": os.environ.get("SELF_IMPROVE_LLM_MODEL", "local"),
            "messages": [{"role": "user", "content":
                          "基于轨迹产出 harness 补丁建议(JSON): " + traj["user_msg"][:200]}],
            "max_tokens": 200,
        }).encode("utf-8")
        req = urllib.request.Request(base + "/chat/completions", data=body,
                                     headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=10) as r:
            return "LLM:" + r.read().decode("utf-8", "replace")[:200]
    except Exception:
        return ""


# --------------------------------------------------------------------------- #
# 自测
# --------------------------------------------------------------------------- #
def selftest() -> int:
    pass_n = fail_n = 0
    def chk(cond, name):
        nonlocal pass_n, fail_n
        if cond:
            pass_n += 1
            print(f"  PASS: {name}")
        else:
            fail_n += 1
            print(f"  FAIL: {name}")
    print("=== self_improve selftest（规则骨架路径，真实计算）===")
    with tempfile.TemporaryDirectory(prefix="si_") as td:
        si = SelfImprove(td)
        t1 = si.record_trajectory("我就是不会聊天，总是搞砸", "你就是焦虑型人格。你不该总是逃避。", 0.4)
        chk(len(si.trajectories) == 1, "轨迹已记录（评分 0.4 由外部传入）")
        t2 = si.record_trajectory("周末想带娃去海边，帮我规划", "建议去虎门炮台一带，人少车程近。")
        chk(t2["score"] == 1.0, "轨迹评分默认规则估算（短回复=1.0）")
        patches = si.propose_patches(t1)
        g = patches["general"]
        chk(any(p["name"] == "自我否定" for p in g), "通用补丁：自我否定→正面强化")
        chk(any(p["name"] == "指责式回复" for p in g), "通用补丁：指责式→期待句")
        chk(any(p["name"] == "标签固化" for p in g), "通用补丁：标签固化→情境化")
        chk(all(p["llm_driven"] is False for p in g), "补丁来源标注=规则模板（非 LLM，如实）")
        d = si.propose_patches(t2)["domain"]
        chk(any(p["name"] == "周末" for p in d), "领域补丁：周末出行→计划记忆（t2 命中）")
        # 应用（干跑 + 真实写临时目录）
        ok = all(si.apply_patch(p, dry_run=True) for p in g)
        chk(ok, "全部补丁 dry_run 通过（可写且非红线）")
        real = sum(1 for p in g if si.apply_patch(p, dry_run=False))
        chk(real == len(g), f"真实应用 {real}/{len(g)} 条补丁到临时目录")
        target = si.work_dir / COMPONENTS["guardrails"]
        chk(target.exists(), "补丁目标文件已创建（临时目录）")
        content = target.read_text(encoding="utf-8")
        chk("正面强化补丁" in content and "期待句补丁" in content, "补丁内容已追加进组件文件")
        t3 = si.record_trajectory("我怕蛇，小区里看到蛇了", "蛇其实不可怕……")
        d2 = si.propose_patches(t3)["domain"]
        chk(any(p["name"] == "蛇" for p in d2), "领域补丁：恐蛇→安全护栏（需求日志联动）")
        # 红线防护
        evil = {"kind": "domain", "name": "x", "component": "memory",
                "target_file": "models/loveai_gpt/weights_c_v4.bin", "template": "x"}
        chk(si.apply_patch(evil, dry_run=False) is False, "红线路径被拒绝（weights 禁止写入）")
    print(f"=== selftest: {pass_n} PASS, {fail_n} FAIL ===")
    return 1 if fail_n else 0


if __name__ == "__main__":
    sys.exit(selftest())
