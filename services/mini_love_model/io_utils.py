# -*- coding: utf-8 -*-
"""模型参数落盘 / 加载。纯 JSON，不引入 pickle（安全、可读、跨版本）。"""
from __future__ import annotations
import json
import os
import tempfile
from typing import Any


DEFAULT_MODEL_DIR = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "..", "..", "data", "mini_love_model"
)
DEFAULT_MODEL_DIR = os.path.normpath(DEFAULT_MODEL_DIR)


def _atomic_write_json(path: str, obj: Any) -> None:
    """原子写：先写临时文件再 rename，避免半写状态。"""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".tmp_", dir=os.path.dirname(path))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(obj, f, ensure_ascii=False, indent=2)
        os.replace(tmp, path)
    except Exception:
        if os.path.exists(tmp):
            try:
                os.remove(tmp)
            except OSError:
                pass
        raise


def save_json(path: str, obj: Any) -> None:
    _atomic_write_json(path, obj)


def load_json(path: str, default: Any = None) -> Any:
    if not os.path.exists(path):
        return default
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def model_path(name: str, model_dir: str = None) -> str:
    d = model_dir or DEFAULT_MODEL_DIR
    os.makedirs(d, exist_ok=True)
    return os.path.join(d, name)
