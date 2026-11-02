# -*- coding: utf-8 -*-
"""mini_love_model —— LoveAI 自研轻量恋爱对话小模型。

设计原则（写在最前面，避免误用）：
  1. 纯 Python + numpy，CPU 毫秒级推理。不 import 任何 LoveAI 旧模块，
     不调用任何外部 LLM API，不下载任何开源权重。
  2. 所有"模型"都是 JSON 序列化的统计参数，落在 data/mini_love_model/。
  3. 本包是【实验性新模型】，与 services/emotion_analyzer.py、
     services/persona_analyzer.py 等旧引擎并存；旧引擎一行不改。
  4. 对外统一入口：MiniLoveModel。

模块清单：
  - emotion_clf.EmotionClassifier     模块1 情感分类（Multinomial NB）
  - persona_clf.PersonaClassifier     模块2 人格/依恋画像
  - reply_predictor.ReplyPredictor    模块3 回复预测
  - task_recommender.TaskRecommender  模块4 动作推荐
  - learner.Learner                   模块5 学习闭环（tabular Q-learning）
"""
from .types import (  # noqa: F401
    EMOTION_LABELS, ATTACHMENT_TYPES, REPLY_TYPES, ACTIONS,
    EmotionResult, Message, Persona, ReplyPrediction, ActionRec, OutcomeRecord,
)
from . import lexicon, io_utils  # noqa: F401

__version__ = "0.1.0"
__all__ = ["MiniLoveModel", "EmotionResult", "Message", "Persona",
           "ReplyPrediction", "ActionRec", "OutcomeRecord"]


class MiniLoveModel:
    """统一门面。按需 lazy import 各子模块，首次调用时自动训练/加载。"""

    def __init__(self, model_dir: str = None, auto_train: bool = True):
        from . import io_utils as _io
        self.model_dir = model_dir or _io.DEFAULT_MODEL_DIR
        self._emo = None
        self._persona = None
        self._predictor = None
        self._recommender = None
        self._learner = None
        if auto_train:
            self.bootstrap()

    # ---- lazy 加载器 ----
    def _ensure_emotion(self):
        if self._emo is None:
            from .emotion_clf import EmotionClassifier
            self._emo = EmotionClassifier(model_dir=self.model_dir)
            self._emo.bootstrap()
        return self._emo

    def _ensure_persona(self):
        if self._persona is None:
            from .persona_clf import PersonaClassifier
            self._persona = PersonaClassifier(model_dir=self.model_dir)
        return self._persona

    def _ensure_predictor(self):
        if self._predictor is None:
            from .reply_predictor import ReplyPredictor
            self._predictor = ReplyPredictor(model_dir=self.model_dir)
        return self._predictor

    def _ensure_recommender(self):
        if self._recommender is None:
            from .task_recommender import TaskRecommender
            self._recommender = TaskRecommender(model_dir=self.model_dir)
        return self._recommender

    def _ensure_learner(self):
        if self._learner is None:
            from .learner import Learner
            self._learner = Learner(model_dir=self.model_dir)
        return self._learner

    # ---- 对外 API（与 types.py 契约一致）----
    def bootstrap(self):
        """首次启动：训练情感模型 / 加载策略表。幂等。"""
        self._ensure_emotion()
        self._ensure_learner()

    def analyze_emotion(self, text: str) -> EmotionResult:
        return self._ensure_emotion().predict(text)

    def build_persona(self, person_id: str, messages: list) -> Persona:
        msgs = [m if isinstance(m, Message) else Message.from_dict(m) for m in messages]
        return self._ensure_persona().build(person_id, msgs)

    def predict_reply(self, my_message: str, persona: Persona,
                      context: dict = None) -> ReplyPrediction:
        return self._ensure_predictor().predict(my_message, persona, context or {})

    def recommend_action(self, state: dict, persona: Persona,
                         prediction: ReplyPrediction) -> ActionRec:
        return self._ensure_recommender().recommend(state, persona, prediction)

    def record_outcome(self, outcome: OutcomeRecord) -> None:
        self._ensure_learner().record(outcome)
