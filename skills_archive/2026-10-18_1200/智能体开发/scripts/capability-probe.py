#!/usr/bin/env python3
"""capability-probe.py — 环境能力探测（能力适配层的可执行部分）

用途：技能部署到任意模型/环境前，探测该环境的能力矩阵，输出 JSON。
调用方（模型）拿到能力矩阵后，按「能力适配层·缺口补全矩阵」自动走降级通道：
  缺视觉 → 走屏幕理解 OCR 文字通道；缺操作 → 走 CLI/RPA；缺代码 → 纯流程；缺联网 → 用户提供；缺文件 → 云端/用户提供。

用法：
    python capability-probe.py            # 输出全部能力
    python capability-probe.py --json     # 仅输出 JSON（供模型解析）

只依赖标准库，任何有 Python 的环境都能跑；跑不了就只信「模型自检」。
"""
import json
import os
import platform
import socket
import subprocess
import sys
import tempfile

TIMEOUT = 3  # 网络探测超时（秒），不阻塞


def probe_system():
    return {
        "os": platform.system(),                 # Windows / Linux / Darwin
        "arch": platform.machine(),
        "python": f"{sys.version_info.major}.{sys.version_info.minor}",
        "cwd": os.getcwd(),
    }


def probe_file_write():
    """能否写临时文件（文件系统能力）。"""
    try:
        fd, path = tempfile.mkstemp(prefix="cap_probe_", suffix=".tmp")
        with os.fdopen(fd, "w") as f:
            f.write("ok")
        with open(path, "r") as f:
            content = f.read()
        os.remove(path)
        return content == "ok"
    except Exception:
        return False


def probe_network():
    """能否访问公网（DNS + TCP 连接，超时短，失败不阻塞）。"""
    try:
        socket.setdefaulttimeout(TIMEOUT)
        with socket.create_connection(("223.5.5.5", 53), timeout=TIMEOUT):
            return True
    except Exception:
        return False


def probe_tools():
    """常见工具是否在 PATH（跨平台 which 语义）。"""
    candidates = ["git", "curl", "wget", "ffmpeg", "python", "node", "powershell", "bash"]
    found = {}
    for tool in candidates:
        try:
            r = subprocess.run(
                [tool, "--version"] if tool not in ("powershell",) else ["powershell", "-Command", "$PSVersionTable.PSVersion"],
                capture_output=True, timeout=TIMEOUT, check=False,
            )
            found[tool] = r.returncode == 0
        except Exception:
            found[tool] = False
    return found


def probe_gui():
    """GUI/操作能力粗略探测：Windows 桌面会话 / Linux DISPLAY / macOS WindowServer。"""
    if platform.system() == "Windows":
        return os.environ.get("SESSIONNAME") in ("Console", "RDP-Tcp") or os.environ.get("USERNAME") is not None
    if platform.system() == "Linux":
        return bool(os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY"))
    if platform.system() == "Darwin":
        return True  # macOS 桌面默认有 GUI
    return False


def main():
    matrix = {
        "system": probe_system(),
        "file_write": probe_file_write(),
        "network": probe_network(),
        "gui": probe_gui(),
        "tools": probe_tools(),
        # 能力适配结论（模型直接读取）：
        "capabilities": {
            "visual_input": "unknown",   # 模型能否收图 → 由模型自检补充（本脚本无法探测模型侧）
            "gui_operation": probe_gui(),
            "code_execution": True,      # 脚本能跑 = 有代码执行能力
            "network_access": probe_network(),
            "file_access": probe_file_write(),
        },
    }
    if "--json" in sys.argv:
        print(json.dumps(matrix, ensure_ascii=False, indent=2))
    else:
        print(json.dumps(matrix, ensure_ascii=False, indent=2))
        print("\n# 使用说明：模型读取 capabilities，缺什么走能力适配层·缺口补全矩阵；visual_input 需模型自检补充。")


if __name__ == "__main__":
    main()
