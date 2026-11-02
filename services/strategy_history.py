"""
LoveAI v2 - 用户选择历史记录

记录用户每次选了哪条回复，效果怎么样。
下次推荐战术的时候，参考用户的历史选择。
"""

import json
import logging
from pathlib import Path
from typing import List, Dict, Optional

logger = logging.getLogger(__name__)


def _default_history_file() -> Path:
    """P1#9：默认历史文件走 runtime_paths 可写数据目录。

    旧实现 ``Path(__file__).parent.parent/"data"`` 在冻结包内指向只读 _MEIPASS，
    运行写必 PermissionError。开发态 writable_data_dir()==仓库根/data，行为不变。
    """
    try:
        from services import runtime_paths
        return Path(runtime_paths.writable_data_dir()) / "strategy_history.json"
    except Exception:
        return Path(__file__).resolve().parent.parent / "data" / "strategy_history.json"


class StrategyHistory:
    """用户战术选择历史记录。"""

    def __init__(self, history_file: Optional[Path] = None):
        self.HISTORY_FILE = Path(history_file) if history_file else _default_history_file()
        self._ensure_dir()
        self.history: List[Dict] = self._load()

    def _ensure_dir(self):
        self.HISTORY_FILE.parent.mkdir(parents=True, exist_ok=True)

    def _load(self) -> List[Dict]:
        if self.HISTORY_FILE.exists():
            try:
                with open(self.HISTORY_FILE, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception as e:
                logger.warning("加载历史记录失败：%s", e)
        return []

    def _save(self):
        try:
            with open(self.HISTORY_FILE, "w", encoding="utf-8") as f:
                json.dump(self.history, f, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.warning("保存历史记录失败：%s", e)

    def record_choice(
        self,
        strategy_id: str,
        opponent_message: str,
        chosen_reply: str,
        outcome: str = "unknown",
    ):
        """
        记录用户选了哪条回复。

        Args:
            strategy_id: 选的战术ID
            opponent_message: 对方当时说的话
            chosen_reply: 用户最终发出去的回复
            outcome: 效果（good/bad/unknown）
                - good: 对方反应很好
                - bad: 对方反应不好
                - unknown: 还不知道效果
        """
        entry = {
            "strategy_id": strategy_id,
            "opponent_message": opponent_message[:100],
            "chosen_reply": chosen_reply[:100],
            "outcome": outcome,
        }
        self.history.append(entry)
        # 只保留最近100条
        if len(self.history) > 100:
            self.history = self.history[-100:]
        self._save()
        logger.debug("记录选择：%s → %s", strategy_id, outcome)

        # Group C 接线（懒 import + try/except，失败退回原行为）：
        # 1) MemoryDistiller：策略选择是高频重复操作，累计相似 ≥3 次提议蒸馏成技能；
        # 2) KnowledgeGraph：新策略作为新知识入图，并与 outcome 节点建边。
        try:
            from services import wiring_hooks
            wiring_hooks.record_operation(
                "strategy_choice", f"{strategy_id}/{outcome}")
            wiring_hooks.add_knowledge(
                f"strategy:{strategy_id}",
                related=["strategy_choice", f"outcome:{outcome}"])
        except Exception:
            pass

    def update_outcome(self, index: int, outcome: str):
        """更新某条记录的效果（good/bad）。"""
        if 0 <= index < len(self.history):
            self.history[index]["outcome"] = outcome
            self._save()

    def get_recent_choices(self, limit: int = 20) -> List[Dict]:
        """获取最近的选择记录，用于策略推荐器参考。"""
        return self.history[-limit:]

    def get_strategy_stats(self) -> Dict[str, Dict]:
        """统计每种战术的使用次数和好效果率。"""
        stats = {}
        for entry in self.history:
            sid = entry["strategy_id"]
            if sid not in stats:
                stats[sid] = {"total": 0, "good": 0, "bad": 0, "unknown": 0}
            stats[sid]["total"] += 1
            outcome = entry.get("outcome", "unknown")
            if outcome in stats[sid]:
                stats[sid][outcome] += 1
        return stats


# 单例
_history = None

def get_strategy_history() -> StrategyHistory:
    global _history
    if _history is None:
        _history = StrategyHistory()
    return _history
