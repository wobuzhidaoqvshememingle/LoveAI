# -*- coding: utf-8 -*-
"""#38/#43 接线冒烟脚本（2026-10-30）。

直接调 ChatAssistService.generate_replies 主回复链路，dump 四路模块原始输出：
  1. emotion analyzer 输出
  2. boost_glide recommend 输出
  3. deception analyze 摘要
  4. adversarial rollout 结论（剔除了哪条、补位哪条）
  5. 最终 recommended_ids

运行：
  F:\\LoveAI_Portable\\LoveAI-v2\\.venv\\Scripts\\python.exe services\\_verify_wiring_20261030.py
"""
from __future__ import annotations

import json
import os
import sys

# 工程根目录入 sys.path（脚本可从任意 cwd 运行）
_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)


def main() -> int:
    from services.chat_assist import ChatAssistService
    from services.indicator_bus import list_indicators

    svc = ChatAssistService()  # 无 llm_gateway → mock 回复，确定性、可复现

    user_message = "你今天怎么都不回我消息？是不是在跟别人聊天？"
    result = svc.generate_replies(
        user_message=user_message,
        context="我们认识三周，每周聊三四次，昨天她约了周末吃饭。",
        contact_profile={"style": "敏感", "attach": "anxious"},
    )

    wd = result.get("_wiring_debug", {}) or {}
    emotion_raw = wd.get("emotion_result", {}) or {}
    glide_raw = wd.get("glide_result", {}) or {}
    deception_raw = wd.get("deception_result", {}) or {}
    adversarial = wd.get("adversarial_log", {}) or {}

    report = {
        "user_message": user_message,
        "registered_indicators": list_indicators(),
        "emotion_analyzer_output": {
            "label": emotion_raw.get("label"),
            "intensity": emotion_raw.get("intensity"),
            "confidence": emotion_raw.get("confidence"),
            "keywords": emotion_raw.get("keywords"),
            "is_question": emotion_raw.get("is_question"),
        },
        "glide_recommend_output": glide_raw,
        "deception_analyze_summary": {
            "data_sufficient": deception_raw.get("data_sufficient"),
            "risk_score": deception_raw.get("risk_score"),
            "risk_level": deception_raw.get("risk_level"),
            "recommendation": deception_raw.get("recommendation"),
            "anomaly_count": len(deception_raw.get("anomalies") or []),
        },
        "adversarial_rollout": adversarial,
        "final_recommended_ids": wd.get("recommended_ids"),
        "final_reply_styles": [r.get("style_id") for r in result.get("replies", [])],
        "game_state": result.get("replies", [{}])[0].get("game_state") if result.get("replies") else {},
    }

    print(json.dumps(report, ensure_ascii=False, indent=2, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
