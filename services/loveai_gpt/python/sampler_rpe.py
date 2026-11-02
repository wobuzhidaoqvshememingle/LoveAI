# sampler_rpe.py - RPE间隔重复 + ZPD课程采样器
import random

EASY_EMOTIONS = {"日常", "开心", "思念", "问候", "轻松"}
MEDIUM_EMOTIONS = {"孤独", "难过", "疲惫", "焦虑", "迷茫"}
HARD_EMOTIONS = {"冲突", "求助", "生气", "分手", "出轨"}

EMOTION_KEYWORDS = {
    "开心": ["哈哈", "开心", "快乐", "笑", "好耶"],
    "思念": ["想你", "想念", "惦记", "思念"],
    "难过": ["难过", "伤心", "哭", "委屈", "失落"],
    "疲惫": ["累", "疲惫", "好累", "困"],
    "焦虑": ["焦虑", "担心", "害怕", "紧张", "慌"],
    "冲突": ["吵架", "分手", "出轨", "冷战", "骂", "生气"],
    "求助": ["怎么办", "帮帮我", "求", "求助", "怎么回事"],
    "孤独": ["一个人", "孤单", "孤独", "没人"],
}

def classify_emotion(text):
    for emo, kws in EMOTION_KEYWORDS.items():
        for kw in kws:
            if kw in text:
                return emo
    return "日常"

class RPEIntervalSampler:
    """#2 RPE采样：已学样本衰减，新样本优先。
    #3 ZPD课程：按emotion_label分难度桶，epoch渐进开放难度。"""
    def __init__(self, data, seed=42, texts=None):
        self.data = data
        self.texts = texts or [""]*len(data)
        self.rng = random.Random(seed)
        self.exposure = [0] * len(data)
        self.difficulty = [self._estimate_difficulty(t) for t in self.texts]

    def _estimate_difficulty(self, text):
        emo = classify_emotion(text)
        if emo in EASY_EMOTIONS: return 0
        if emo in HARD_EMOTIONS: return 2
        return 1

    def sample_batch(self, batch_size, epoch=0):
        max_bucket = 0 if epoch < 5 else (1 if epoch < 15 else 2)
        candidates = [i for i in range(len(self.data)) if self.difficulty[i] <= max_bucket]
        if not candidates: candidates = list(range(len(self.data)))
        weights = [1.0 / (1 + self.exposure[i] * 0.5) for i in candidates]
        total = sum(weights)
        weights = [w/total for w in weights]
        idx = self.rng.choices(candidates, weights=weights, k=min(batch_size, len(candidates)))
        for i in idx:
            self.exposure[i] += 1
        return [self.data[i] for i in idx]


class OverrecoverySchedule:
    """#16 超量恢复节奏：训5休1，休息日LR×0.1。"""
    def __init__(self, train_days=5, rest_days=1):
        self.cycle = train_days + rest_days
        self.train_days = train_days

    def is_rest_day(self, epoch):
        return epoch % self.cycle >= self.train_days

    def lr_multiplier(self, epoch):
        return 0.1 if self.is_rest_day(epoch) else 1.0


def stratified_seed_sample(texts, n_total=500, quota=(0.4, 0.4, 0.2), seed=42):
    """F2: 按emotion三桶配额分层抽seed。
    quota: (easy, medium, hard) 比例。"""
    import random
    rng = random.Random(seed)
    buckets = {0: [], 1: [], 2: []}
    for i, t in enumerate(texts):
        emo = classify_emotion(t)
        if emo in EASY_EMOTIONS: buckets[0].append(i)
        elif emo in HARD_EMOTIONS: buckets[2].append(i)
        else: buckets[1].append(i)
    picks = []
    for b, q in enumerate(quota):
        n = int(n_total * q)
        pool = buckets[b]
        rng.shuffle(pool)
        picks.extend(pool[:n])
    rng.shuffle(picks)
    return picks[:n_total]
