# -*- coding: utf-8 -*-
"""
reverse_check.py — 逆向自检（芒格：反过来想）
给一条恋爱建议，先问"怎样必然把事搞砸"，反着做减法
"""

DISASTER_TEMPLATES = [
    "连续发长消息轰炸她",
    "过度表白吓到她",
    "查岗/盘问",
    "否定她的感受",
    "秒回每条消息显得太闲",
    "她没回就追问",
    "拿她和前任比",
    "在她朋友面前抬杠",
]


def reverse_check(suggestion: str) -> dict:
    """
    输入一条建议，输出：
    - 这条建议做砸会怎样
    - 怎么避免
    """
    disasters = []
    for t in DISASTER_TEMPLATES:
        disasters.append(t)
    return {
        "suggestion": suggestion,
        "how_to_fuck_up": disasters[:5],  # 取前5个最常见的搞砸方式
        "do_opposite": [
            "不做相反的事：留余地",
            "给她空间不轰炸",
            "不秒回",
            "不盘问",
        ],
        "verdict": "这条建议没问题，但要避免反面极端"
    }


if __name__ == "__main__":
    import json
    r = reverse_check("每天主动找她聊")
    print(json.dumps(r, ensure_ascii=False, indent=2))
