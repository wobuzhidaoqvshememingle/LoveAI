# -*- coding: utf-8 -*-
"""
LoveAI-v2 P1-C37: TTS 语音生成（不同战术配不同语气）
=====================================================

战术 → edge-tts 语气参数映射封装。
- 不同搭讪/聊天战术（稳妥/推进/试探/迂回/以退为进/欲擒故纵/推拉/镜像/神秘/真诚）
  对应不同的 voice / rate / pitch 组合，让桌宠"说"出来的语气贴合战术心态。
- 单例入口：get_tts_emotion_service()
- 离线降级：edge-tts 未安装或网络不可用时，speak() 返回 ok=False，绝不抛异常。
- 不依赖 PySide6 / Qt。
"""
from __future__ import annotations

import asyncio
import hashlib
import logging
import os
from pathlib import Path
from typing import Optional

logger = logging.getLogger("LoveAI.tts_emotion")


# ---------------------------------------------------------------------------
# 战术 → 语气映射表
#   voice  : edge-tts 神经语音名
#   rate   : 语速百分比（+/-N%）
#   pitch  : 音高偏移（+/-NHz）
#   tone_name : 中文语气标签（仅用于日志/调试）
# ---------------------------------------------------------------------------
DEFAULT_VOICE = "zh-CN-XiaoxiaoNeural"

TACTOR_VOICE_MAP: dict = {
    # safe(稳妥型) → 温柔：稍慢、平稳
    "safe": {
        "voice": "zh-CN-XiaoxiaoNeural",
        "rate": "-5%",
        "pitch": "+0Hz",
        "tone_name": "温柔",
    },
    # tease(推拉型) → 调皮：活泼女声、稍快、音高上扬
    "tease": {
        "voice": "zh-CN-XiaoyiNeural",
        "rate": "+8%",
        "pitch": "+50Hz",
        "tone_name": "调皮",
    },
    # retreat(以退为进) → 委屈：慢、低音高
    "retreat": {
        "voice": "zh-CN-XiaoxiaoNeural",
        "rate": "-15%",
        "pitch": "-50Hz",
        "tone_name": "委屈",
    },
    # push(推进型) → 热情：稍快、音高上扬
    "push": {
        "voice": DEFAULT_VOICE,
        "rate": "+5%",
        "pitch": "+20Hz",
        "tone_name": "热情",
    },
    # sincere(真诚型) → 诚恳：慢、低音高微降
    "sincere": {
        "voice": DEFAULT_VOICE,
        "rate": "-10%",
        "pitch": "-10Hz",
        "tone_name": "诚恳",
    },
    # pull_away(欲擒故纵) → 冷淡：很慢、低音高
    "pull_away": {
        "voice": DEFAULT_VOICE,
        "rate": "-20%",
        "pitch": "-30Hz",
        "tone_name": "冷淡",
    },
    # mirror(镜像型) → 默认：不刻意修饰
    "mirror": {
        "voice": DEFAULT_VOICE,
        "rate": "+0%",
        "pitch": "+0Hz",
        "tone_name": "镜像默认",
    },
}

# 未知 id 回退默认
_FALLBACK_VOICE_CFG = {
    "voice": DEFAULT_VOICE,
    "rate": "+0%",
    "pitch": "+0Hz",
    "tone_name": "默认",
}

# 工程根 = 本文件所在目录(services)的上一级
_PROJECT_ROOT = Path(__file__).resolve().parent.parent
_DEFAULT_CACHE_DIR = _PROJECT_ROOT / "data" / "voice_cache"


class TTSEmotionService:
    """带战术语气的 TTS 服务。

    Parameters
    ----------
    provider :
        可选注入的 TTSProvider（见 services/tts_providers.py）。
        注入后合成走 provider.synthesize(text, out_path)，不再按战术切 voice/rate/pitch。
        不传则按战术映射表当场 new 一个 EdgeTTSService 来合成。
    """

    def __init__(self, provider=None) -> None:
        self._provider = provider
        self._edge_tts_available: Optional[bool] = None  # 懒加载探测结果缓存
        logger.info(
            "TTSEmotionService 初始化: provider=%s",
            type(provider).__name__ if provider is not None else "edge-tts(按战术)",
        )

    # ------------------------------------------------------------------ map
    def get_voice_for_strategy(self, strategy_id: str) -> dict:
        """返回 {"voice","rate","pitch","tone_name"}；未知 id 回退默认。"""
        if not strategy_id or not isinstance(strategy_id, str):
            cfg = dict(_FALLBACK_VOICE_CFG)
        else:
            cfg = TACTOR_VOICE_MAP.get(strategy_id, _FALLBACK_VOICE_CFG)
            # 拷贝出去，避免外部误改全局表
            cfg = dict(cfg)
        logger.debug("战术 %r -> 语气 %s (voice=%s rate=%s pitch=%s)",
                     strategy_id, cfg["tone_name"], cfg["voice"], cfg["rate"], cfg["pitch"])
        return cfg

    # ------------------------------------------------------------ availability
    def _check_edge_tts_available(self) -> bool:
        """懒探测 edge-tts 是否可 import；结果缓存。"""
        if self._edge_tts_available is not None:
            return self._edge_tts_available
        try:
            import edge_tts  # noqa: F401
            self._edge_tts_available = True
        except Exception as e:
            logger.warning("edge-tts 不可用（离线降级）: %s", e)
            self._edge_tts_available = False
        return self._edge_tts_available

    # ------------------------------------------------------------------- path
    @staticmethod
    def _default_out_path(text: str) -> Path:
        """按 text 哈希生成 data/voice_cache/<hash>.mp3。"""
        digest = hashlib.md5((text or "").encode("utf-8")).hexdigest()[:12]
        return _DEFAULT_CACHE_DIR / f"emo_{digest}.mp3"

    # ----------------------------------------------------------------- speak
    async def speak(
        self,
        text: str,
        strategy_id: str = "safe",
        out_path: Optional[str] = None,
    ) -> dict:
        """按战术语气合成语音。

        Returns
        -------
        dict:
            {
              "out_path": str|None,
              "tone_name": str,
              "voice": str,
              "rate": str,
              "pitch": str,
              "ok": bool,
              "error": str (可选, ok=False 时出现)
            }
        任何异常（edge-tts 未装 / 网络不通 / 文本为空 / 文件写入失败）都被吞掉，
        返回 ok=False，绝不往外抛。
        """
        cfg = self.get_voice_for_strategy(strategy_id)
        voice, rate, pitch = cfg["voice"], cfg["rate"], cfg["pitch"]
        tone_name = cfg["tone_name"]

        base = {
            "out_path": None,
            "tone_name": tone_name,
            "voice": voice,
            "rate": rate,
            "pitch": pitch,
            "ok": False,
        }

        if not text or not text.strip():
            base["error"] = "text 不能为空"
            logger.warning("speak 拒绝空文本 strategy_id=%r", strategy_id)
            return base

        # 解析 out_path
        if out_path:
            out = Path(out_path)
        else:
            out = self._default_out_path(text)
        try:
            out.parent.mkdir(parents=True, exist_ok=True)
        except Exception as e:
            base["error"] = f"创建输出目录失败: {e}"
            return base

        # ---------- 路径 A：注入了 provider ----------
        if self._provider is not None:
            try:
                result = await self._provider.synthesize(text, str(out))
                base["out_path"] = str(result) if result else str(out)
                base["ok"] = True
                return base
            except Exception as e:
                logger.warning("注入 provider 合成失败: %s", e)
                base["error"] = f"provider 合成失败: {e}"
                base["out_path"] = str(out)
                return base

        # ---------- 路径 B：edge-tts 按战术参数合成 ----------
        if not self._check_edge_tts_available():
            base["error"] = "edge-tts 未安装（离线降级）"
            base["out_path"] = str(out)
            return base

        try:
            # 延迟 import：EdgeTTSService 模块顶部就 import edge_tts，
            # 所以放进 try 里，离线时直接走降级分支。
            from services.edge_tts_service import EdgeTTSService
            svc = EdgeTTSService(voice=voice, rate=rate, pitch=pitch)
            result = await svc.synthesize(text, str(out))
            base["out_path"] = result
            base["ok"] = True
            logger.info(
                "TTS语气合成成功: strategy=%r tone=%r -> %s",
                strategy_id, tone_name, result,
            )
            return base
        except Exception as e:
            # 网络不通 / 输出过小 / 其它 edge-tts 异常 → 降级，不抛
            logger.warning(
                "edge-tts 合成失败（离线降级）: strategy=%r err=%s",
                strategy_id, e,
            )
            base["error"] = f"edge-tts 合成失败: {e}"
            base["out_path"] = str(out)
            return base

    # ------------------------------------------------------------ speak_sync
    def speak_sync(
        self,
        text: str,
        strategy_id: str = "safe",
        out_path: Optional[str] = None,
    ) -> dict:
        """同步包装：用 asyncio.run 跑 speak()，方便非异步调用方直接用。"""
        try:
            return asyncio.run(self.speak(text, strategy_id=strategy_id, out_path=out_path))
        except RuntimeError as e:
            # 已经在事件循环里（极少见），直接返回降级结果
            logger.warning("speak_sync 在已有事件循环中运行失败: %s", e)
            cfg = self.get_voice_for_strategy(strategy_id)
            return {
                "out_path": None,
                "tone_name": cfg["tone_name"],
                "voice": cfg["voice"],
                "rate": cfg["rate"],
                "pitch": cfg["pitch"],
                "ok": False,
                "error": f"speak_sync 无法在已有事件循环中运行: {e}",
            }


# ---------------------------------------------------------------------------
# 单例
# ---------------------------------------------------------------------------
_SINGLETON: Optional[TTSEmotionService] = None


def get_tts_emotion_service(provider=None) -> TTSEmotionService:
    """全局单例。首次调用可传入 provider；之后忽略参数，返回已建好的实例。"""
    global _SINGLETON
    if _SINGLETON is None:
        _SINGLETON = TTSEmotionService(provider=provider)
    return _SINGLETON


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    svc = TTSEmotionService()
    print("map sample:", svc.get_voice_for_strategy("retreat"))
    print("map unknown:", svc.get_voice_for_strategy("not_exist_xyz"))
    r = svc.speak_sync("你好呀，今天过得怎么样？", "safe")
    print("speak_sync ->", r)
