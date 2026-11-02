# -*- coding: utf-8 -*-
"""
dual_ai_evolution.py — 双 AI 互问进化
L1 出答案 → 换个 prompt 让 L1 自我挑错（同模型不同角色）；
如果配置了 DEEPSEEK_AUTH，升级到 L3 云端评估。
输出：{improved_answer, self_critique, confidence_delta}
"""
from __future__ import annotations
import os, json, subprocess, sys

CRITIQUE_PROMPT = """你现在是恋爱聊天建议的严格审稿人。下面这条建议是另一个 AI 给的。
请挑刺：
1. 这话会不会显得太舔/太 PUA？
2. 会不会让她反感？
3. 有没有更好的说法？
4. 这条建议的风险等级（低/中/高）？
最后给出：{问题列表, 改进建议, 风险等级, 是否需要推翻重写}

待审稿建议："""

REWRITE_PROMPT = """根据下面的审稿意见，重写这条建议，要口语、短句、高情商：

原建议：{old}
审稿意见：{critique}

重写后："""


def _call_local_l1(prompt: str) -> str:
    """调本地 L1（ollama / 本地 CLI）。环境变量 L1_CMD 指定命令行。"""
    cmd = os.environ.get("L1_CMD")
    if not cmd:
        return f"[未配置 L1_CMD，模拟输出] 审稿：建议OK，风险低"
    try:
        r = subprocess.run(cmd, input=prompt, capture_output=True, text=True,
                           encoding="utf-8", timeout=30)
        return r.stdout.strip()
    except Exception as e:
        return f"[L1 调用失败: {e}]"


def _call_l3_cloud(prompt: str) -> str:
    """调 L3 云端（DeepSeek 等）。复用 cloud_gateway.py。"""
    try:
        sys.path.insert(0, os.path.dirname(__file__))
        from cloud_gateway import cloud_chat
        return cloud_chat(prompt)
    except Exception as e:
        return f"[L3 不可用: {e}]"


def dual_check(answer: str, use_cloud: bool = False) -> dict:
    """
    双 AI 互问：答案 → 审稿 → 重写
    返回 {improved_answer, self_critique, risk_level, need_rewrite}
    """
    critique = _call_local_l1(CRITIQUE_PROMPT + answer)
    if use_cloud and os.environ.get("DEEPSEEK_AUTH"):
        critique += "\n[L3 补充审稿]\n" + _call_l3_cloud(CRITIQUE_PROMPT + answer)
    # 解析风险等级
    risk = "中"
    for level in ["高", "中", "低"]:
        if level in critique:
            risk = level
            break
    need_rewrite = ("推翻" in critique) or ("重写" in critique) or ("高风险" in critique or risk == "高")
    if need_rewrite:
        rewrite_prompt = REWRITE_PROMPT.replace("{old}", answer).replace("{critique}", critique)
        improved = _call_local_l1(rewrite_prompt)
    else:
        improved = answer
    return {
        "improved_answer": improved,
        "self_critique": critique,
        "risk_level": risk,
        "need_rewrite": need_rewrite,
    }


if __name__ == "__main__":
    test = "你今天真好看，我好喜欢你"
    print(json.dumps(dual_check(test), ensure_ascii=False, indent=2))
