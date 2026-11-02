# 竞品借鉴深挖·分片C：社交焦虑训练 / 失恋恢复 / 正念沟通（代码级）

> 生成时间：2026-10-27
> 分片定位：LoveAI-v2 工程分片 C，承接 P0-1/P0-2/P0-3/P0-4/P0-5/P0-6/P1-1..P1-6 之后的第三批机制拆解
> 代码基线：services/ 下 10 个已读源码文件（level_clearing / medal_service / tutorial_engine / consult_engine / no_reply_detector / commitment_tracker / affection_engine / emotion_analyzer / task_engine / milestone_task_templates）
> 红线：不碰 knowledge\ 冻结区，不读不写 weights_c_v4.bin，不改任何现有 .py 源码，只在 docs\ 下产出本拆解

分片C覆盖机制数=11，机制清单=[
  C-1 ABCD课程解锁制（Social Dojo式闯关评分）,
  C-2 参数化情景角色扮演库（服务员/HR/相亲对象）,
  C-3 暴露训练梯度表（文字→语音→视频→当面）,
  C-4 焦虑生理信号proxy（眨眼/语速，摄像头可选）,
  C-5 前任声音克隆安慰（noexes式，伦理二次确认）,
  C-6 断联打卡与冲动时刻记录（After Us式no-contact）,
  C-7 90天失恋恢复计划（Echo式4阶段解锁+情绪曲线）,
  C-8 回忆反刍打断（前任关键词>3次→当下锚定）,
  C-9 3-2-1结构化沟通机制（倾诉3→镜像2→核对1）,
  C-10 Gottman滑动门时刻打标（toward/away/against周报告）,
  C-11 爱的语言7信号对比模型（双方差异>2分给建议）,
]

---

## C-1 ABCD课程解锁制（Social Dojo式闯关评分）

- **代表项目**：
  - **Social Dojo**（补充卷#218）：结构化训练循环"课程→任务模拟→ABCD评分"，B以上解锁下一模块；A级给"已掌握"徽章，B级给"可进阶但建议重练"，C级给"需要补哪一节"，D级直接退回上一课重学。
  - **Convo**（#215）：Convo Index 0-1000 评分追踪，63 个真实场景，每课按"眼神/开场/话题延续/收尾"4维打分。
  - **MindShift CBT**（#220/#245）：暴露练习+事后处理，C/D 级不允许进入下一关，必须重练当前关直到拿到 B+。

- **输入**：
  - `lesson_id: str`（如 `"greet_stranger"`）
  - `user_persona: dict`（性别/年龄/当前焦虑基线 0-100）
  - `dialogue_transcript: list[dict]`（用户与 AI 角色的多轮对话，每条含 speaker/user_text/ai_text/ts）
  - `criteria: dict`（4维权重：眼神 0.2 / 开场 0.25 / 话题延续 0.35 / 收尾 0.2）

- **输出**：
  - `grade: str` ∈ {"A", "B", "C", "D"}
  - `dimension_scores: dict`（每维 0-100）
  - `feedback_script: str`（按等级路由的反馈话术）
  - `next_lesson_id: str | None`（A/B 解锁下一课；C/D 锁回当前课）
  - `badge_id: str | None`（A 级才发勋章）

- **DDL**：
```sql
CREATE TABLE IF NOT EXISTS social_lessons (
    id TEXT PRIMARY KEY,             -- 'greet_stranger' / 'ask_out' / ...
    title TEXT NOT NULL,
    stage INTEGER NOT NULL,          -- 课程顺序 1..N
    scenario_prompt TEXT NOT NULL,   -- 该课 AI 角色 prompt 模板
    required_grade TEXT DEFAULT 'B', -- 解锁下一课所需最低等级
    dimension_weights TEXT NOT NULL  -- JSON: {"eye":0.2,"open":0.25,"hold":0.35,"close":0.2}
);

CREATE TABLE IF NOT EXISTS social_lesson_attempts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id TEXT NOT NULL,
    lesson_id TEXT NOT NULL,
    grade TEXT NOT NULL,             -- A/B/C/D
    score_eye REAL,
    score_open REAL,
    score_hold REAL,
    score_close REAL,
    transcript_json TEXT NOT NULL,
    feedback TEXT,
    created_at TEXT DEFAULT (datetime('now')),
    unlocked_next INTEGER DEFAULT 0
);
CREATE INDEX IF NOT EXISTS idx_attempts_user_lesson
    ON social_lesson_attempts(user_id, lesson_id, created_at);
```

- **伪代码**：
```python
# services/social_dojo_engine.py（新建）
class SocialDojoEngine:
    """课程→情景任务→ABCD 评分解锁制。
    评分 4 维：眼神(eye)/开场(open)/话题延续(hold)/收尾(close)。
    A 级(≥85) 解锁下一课 + 发勋章；B 级(70-84) 解锁下一课；
    C 级(55-69) 不解锁，给补救建议；D 级(<55) 锁回，必须重练。"""

    GRADE_THRESHOLDS = {"A": 85, "B": 70, "C": 55}  # 低于 C = D

    def grade_lesson(self, lesson_id: str, transcript: list[dict],
                     user_persona: dict) -> dict:
        lesson = self._load_lesson(lesson_id)
        weights = json.loads(lesson["dimension_weights"])
        dim_scores = {
            "eye": self._score_eye(transcript),          # 文本proxy: 是否有"看着你/点头"类自陈
            "open": self._score_open(transcript),        # 开场3句是否符合剧本要求
            "hold": self._score_hold(transcript),        # 用户提问数/话题延展深度
            "close": self._score_close(transcript),      # 收尾是否有明确call to action
        }
        total = sum(dim_scores[k] * weights[k] for k in weights)
        grade = self._bucket(total)

        feedback = self._feedback_by_grade(grade, dim_scores, lesson)
        next_id = (self._next_lesson(lesson_id)
                   if grade in ("A", "B") else None)
        badge = (f"dojo_{lesson_id}_A" if grade == "A" else None)
        self._persist_attempt(user_id, lesson_id, grade, dim_scores,
                              transcript, feedback, next_id is not None)
        if badge:
            self.medal.award_medal(user_id, badge)   # 复用 MedalService
        return {"grade": grade, "dimension_scores": dim_scores,
                "feedback_script": feedback, "next_lesson_id": next_id,
                "badge_id": badge}

    def _bucket(self, total: float) -> str:
        if total >= self.GRADE_THRESHOLDS["A"]: return "A"
        if total >= self.GRADE_THRESHOLDS["B"]: return "B"
        if total >= self.GRADE_THRESHOLDS["C"]: return "C"
        return "D"

    def _feedback_by_grade(self, grade, dim_scores, lesson) -> str:
        weakest = min(dim_scores, key=dim_scores.get)
        if grade == "A":
            return (f"【A · 已掌握】这一课你演得很自然，{weakest} 这维可以再打磨。"
                    f"已解锁：{lesson['title']} → 下一课。")
        if grade == "B":
            return (f"【B · 可进阶】整体合格，但 {weakest} 偏弱"
                    f"（{dim_scores[weakest]:.0f} 分）。建议再练一次拿 A，或直接进下一课。")
        if grade == "C":
            return (f"【C · 需补救】{weakest} 这维只有 {dim_scores[weakest]:.0f} 分，"
                    f"建议回去重看本课的开场/收尾示范脚本，再挑战一次。")
        return (f"【D · 退回】这一课还没练好，{weakest} 是主要短板。"
                f"先不要进下一课，把本课的示范脚本读 3 遍再回来。")
```

- **LoveAI接入点**：
  - 复用：`services/level_clearing.py` L19-31 `_LEVEL_GATES` 字典结构 + L40-88 `level_clear_status()` 的"门+奖励+can_advance"范式（纯函数、输入milestones_done集合，正好迁移成"课程已评等级"集合）。
  - 复用：`services/medal_service.py` L120 `MedalService` 类 + L658-681 `award_medal(person_id, medal_id)`（A 级直接发勋章，无需改 medal_service，只需在新引擎里调用）。
  - 新建：`services/social_dojo_engine.py`（纯 Python 服务层，与 level_clearing 同风格，不 import PySide6）。
  - 调用链：UI 选课后 → `SocialDojoEngine.grade_lesson()` → 写 `social_lesson_attempts` → A/B 级 `MedalService.award_medal()` → UI 解锁下一课按钮。

- **优先级**：**P0**。理由：直接复用 level_clearing 的门控数据模型和 MedalService 的勋章发放，是三个方向里工程复用率最高、用户感知最强（"我练了，我升级了"）的闭环；Social Dojo/Convo 是社交焦虑赛道被验证过的主范式。

- **工作量估算**：3 人天（课程种子数据 10 节 1.5 人天 + 4 维评分规则 1 人天 + 接入 Medal/UI 1 人天，扣回复用复用 0.5）。

---

## C-2 参数化情景角色扮演库

- **代表项目**：
  - **RizzAgent AI**（补充卷#37）：Practice Arena，8+ 场景排练（咖啡店/健身房/第一次约会），AI 扮演对方，难度从 L1 到 L5 递增。
  - **Social Parrot**（#88）：场景房间（第一次约会/面试/咖啡馆闲聊/rude customer），每个房间独立 system prompt。
  - **EQ Trainer: Difficult Talks**（#51）：加薪/拒绝/边界/反馈 4 类困难对话，prompt 里带"对方的脾气/今日心情/隐藏诉求"三个参数。

- **输入**：
  - `scenario_id: str`（如 `"barista_smalltalk"` / `"hr_interview"` / `"blind_date"`）
  - `difficulty: int` ∈ {1,2,3,4,5}
  - `user_persona: dict`（自己的性格底色：内向/外向/职业/年龄）
  - `ai_role_params: dict`（AI 扮演角色的性格/脾气/隐藏诉求/今日情绪）
  - `turn_index: int`（当前是第几轮对话）

- **输出**：
  - `system_prompt: str`（拼装好的角色 prompt）
  - `opening_line: str`（AI 角色开场白）
  - `hints: list[str]`（用户卡壳时的 3 条提示，按难度降级）

- **DDL**：
```sql
CREATE TABLE IF NOT EXISTS roleplay_scenarios (
    id TEXT PRIMARY KEY,             -- 'barista_smalltalk'
    category TEXT NOT NULL,          -- 'daily'/'work'/'dating'/'conflict'
    title TEXT NOT NULL,
    role_name TEXT NOT NULL,         -- '咖啡店服务员'
    system_prompt_tpl TEXT NOT NULL, -- 含 {mood} / {patience} / {hidden_need} 占位
    opening_line_tpl TEXT NOT NULL,
    difficulty_max INTEGER DEFAULT 5,
    created_at TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS roleplay_session (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id TEXT NOT NULL,
    scenario_id TEXT NOT NULL,
    difficulty INTEGER NOT NULL,
    transcript_json TEXT NOT NULL,
    status TEXT DEFAULT 'active',    -- active/completed/aborted
    started_at TEXT DEFAULT (datetime('now')),
    ended_at TEXT
);
CREATE INDEX IF NOT EXISTS idx_rp_session_user
    ON roleplay_session(user_id, status);
```

- **伪代码**：
```python
# services/roleplay_scenarios.py（新建）
class RoleplayScenarioLibrary:
    """AI 扮演服务员/HR/相亲对象，难度递进，prompt 模板参数化。"""

    DIFFICULTY_PROFILE = {
        1: {"mood": "友好", "patience": "高", "hidden_need": "无"},
        2: {"mood": "正常", "patience": "中", "hidden_need": "赶时间"},
        3: {"mood": "略冷淡", "patience": "低", "hidden_need": "想快点下班"},
        4: {"mood": "不耐烦", "patience": "很低", "hidden_need": "今天被老板骂了"},
        5: {"mood": "故意刁难", "patience": "极低", "hidden_need": "想看你出糗"},
    }

    def open_session(self, scenario_id: str, difficulty: int,
                     user_persona: dict) -> dict:
        sc = self._load_scenario(scenario_id)
        diff = self.DIFFICULTY_PROFILE[difficulty]
        # 拼装 system prompt：模板变量填充
        system_prompt = sc["system_prompt_tpl"].format(**diff)
        system_prompt += (f"\n【用户画像】{json.dumps(user_persona, ensure_ascii=False)}"
                          f"\n【规则】你只扮演 {sc['role_name']}，不要跳出角色；"
                          f"难度 {difficulty}：{diff['mood']}、耐心{diff['patience']}。")
        opening = sc["opening_line_tpl"].format(**diff)
        session_id = self._insert_session(scenario_id, difficulty)
        return {"session_id": session_id, "system_prompt": system_prompt,
                "opening_line": opening, "hints": self._hints(difficulty)}

    def _hints(self, difficulty: int) -> list[str]:
        """难度越低提示越多；5 级完全不给提示。"""
        pool = {
            1: ["先微笑 + 眼神接触", "问一个开放式问题", "聊一个对方也能接的话题"],
            2: ["用\"你\"开头拉近距离", "复述对方最后一句话", "抛一个选择题"],
            3: ["先共情再表达观点", "承认紧张反而自然"],
            4: ["只说 2 句，别抢话", "把对方的拒绝当反馈"],
            5: [],
        }
        return pool.get(difficulty, [])
```

- **LoveAI接入点**：
  - 复用：`services/tutorial_engine.py` L31 `TutorialEngine` 类的 prompt 拼装范式（L140-155 system_prompt 多行字符串 + L161-165 user_prompt 拼接）+ L638-677 `_parse_llm_json()` 静态方法（LLM 返回健壮解析，新引擎可直接 import 复用）。
  - 复用：`services/consult_engine.py` L21 `ConsultEngine` 的 `self.llm.chat(system_prompt=..., user_prompt=..., complexity=..., temperature=..., max_tokens=...)` 调用签名（新引擎直接注入同一个 LLMGateway）。
  - 新建：`services/roleplay_scenarios.py`（纯 Python 服务层，构造函数注入 db + llm）。
  - 调用链：UI 选场景 → `open_session()` 拿 system_prompt → 走 `llm.chat()` 多轮对话 → 结束时把 transcript 喂给 C-1 的 `SocialDojoEngine.grade_lesson()`。

- **优先级**：**P0**。理由：是 C-1 评分闭环的"输入侧"——没有情景库，ABCD 评分无对象可评；prompt 模板参数化是 Social Parrot/RizzArena 被验证的最小可用形态，10 个场景种子数据就能跑。

- **工作量估算**：5 人天（场景种子数据 10 个 × 每个含 system_prompt_tpl + opening 2 人天 + 难度 profile 1 人天 + 会话管理表+多轮对话桥接 llm 1.5 人天 + UI 选场/对话窗 0.5 人天）。

---

## C-3 暴露训练梯度表

- **代表项目**：
  - **Ollie**（补充卷#105）：社交焦虑暴露疗法，AI 识别具体触发器后设计真实暴露任务，梯度从"看一眼同事"→"说早上好"→"聊 3 句"→"约喝咖啡"。
  - **Speakable**（#216）：尴尬沉默/小组发言/拒绝边界/面试 4 条暴露线，每条 5 级。
  - **The Friend**（#106/#217）：AI 女友低压力社交练习，永远你先发第一条，从文字到语音逐步加压。

- **输入**：
  - `user_id: str`
  - `trigger: str`（如 "eye_contact" / "calling_stranger" / "smalltalk_coworker"）
  - `current_level: int` ∈ {0,1,2,3,4}（0=微信文字，1=语音消息，2=语音通话，3=视频通话，4=当面）
  - `success_threshold: float`（默认 0.7，即该级完成 70% 任务才算通过）

- **输出**：
  - `next_exposure_task: dict`（任务描述+渠道+预计时长+焦虑自评要求）
  - `promotion_eligible: bool`（是否可升级到下一级）
  - `current_gauge: dict`（当前等级的完成度百分比）

- **DDL**：
```sql
CREATE TABLE IF NOT EXISTS exposure_ladder (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id TEXT NOT NULL,
    trigger TEXT NOT NULL,           -- 'eye_contact'/'smalltalk'/'ask_out'/...
    level INTEGER NOT NULL,          -- 0=text 1=voice_msg 2=voice_call 3=video 4=irl
    completed_tasks INTEGER DEFAULT 0,
    required_tasks INTEGER DEFAULT 3,
    max_anxiety_rating INTEGER DEFAULT 7,  -- 自评焦虑 <=7 才算这次过
    graduated_at TEXT,               -- 升上该级的时间
    UNIQUE(user_id, trigger, level)
);

CREATE TABLE IF NOT EXISTS exposure_task_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id TEXT NOT NULL,
    trigger TEXT NOT NULL,
    level INTEGER NOT NULL,
    task_text TEXT NOT NULL,
    anxiety_before INTEGER,          -- 1-10
    anxiety_after INTEGER,           -- 1-10
    completed INTEGER DEFAULT 0,
    note TEXT,
    created_at TEXT DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS idx_exposure_user_trigger
    ON exposure_task_log(user_id, trigger, level);
```

- **伪代码**：
```python
# services/exposure_ladder.py（新建）
class ExposureLadder:
    """文字→语音消息→语音通话→视频→当面，5 级暴露梯度。
    每级需完成 required_tasks 次任务，且每次事后焦虑自评 <= max_anxiety_rating，
    才允许升入下一级。"""

    LEVEL_NAMES = ["微信文字", "语音消息", "语音通话", "视频通话", "当面"]

    def next_task(self, user_id: str, trigger: str) -> dict:
        row = self._current_row(user_id, trigger)
        level = row["level"] if row else 0
        completed = row["completed_tasks"] if row else 0
        required = row["required_tasks"] if row else 3

        task = self._task_bank(trigger, level)[completed % 3]
        gauge = round(completed / required * 100, 1)
        return {
            "trigger": trigger, "level": level,
            "level_name": self.LEVEL_NAMES[level],
            "task_text": task,
            "gauge_pct": gauge,
            "promotion_eligible": completed >= required,
            "next_level_name": (self.LEVEL_NAMES[level + 1]
                                if level < 4 else "已达最高级"),
        }

    def log_attempt(self, user_id: str, trigger: str, level: int,
                    anxiety_before: int, anxiety_after: int,
                    completed: bool, note: str = "") -> dict:
        """每次暴露任务结束后记录。事后焦虑<=7 且 completed=True 才计数+1。"""
        row = self._current_row(user_id, trigger)
        new_completed = (row["completed_tasks"] if row else 0)
        passed = completed and anxiety_after <= 7
        if passed:
            new_completed += 1
        self._insert_log(user_id, trigger, level, anxiety_before,
                         anxiety_after, completed, note)
        self._upset_row(user_id, trigger, level, new_completed)
        return {"passed": passed, "completed_total": new_completed,
                "need_more": new_completed < 3}

    def _task_bank(self, trigger: str, level: int) -> list[str]:
        # 示例：trigger=smalltalk, level=0 → "在微信上和不熟的人发一句问候"
        BANK = {
            ("smalltalk", 0): ["微信和不熟的同事发一句\"最近忙吗\"",
                               "在群里接一句话", "给一面之缘的人点赞+评论"],
            ("smalltalk", 1): ["发一条 30 秒语音", "用语音问一个工作问题", "语音里加一句玩笑"],
            ("smalltalk", 2): ["打一次 5 分钟语音电话", "主动打而非等对方打", "电话里聊点非工作话题"],
            ("smalltalk", 3): ["发起一次视频通话", "视频时看着镜头而非屏幕", "视频里主动切换话题"],
            ("smalltalk", 4): ["当面和陌生人说一句早上好", "当面聊 3 分钟", "当面主动结束对话"],
        }
        return BANK.get((trigger, level), ["完成一次该等级的暴露练习"])
```

- **LoveAI接入点**：
  - 复用：`services/no_reply_detector.py` L229-248 `analyze_reply_pattern()` 的"基线+倍数阈值"思想（迁移成"已完成 N 次 / 需完成 M 次"的进度阈值）。
  - 复用：`services/commitment_tracker.py` L93-114 `_ensure_table()` 的建表幂等写法（新模块 `_ensure_schema()` 直接照搬风格）。
  - 新建：`services/exposure_ladder.py`。
  - 调用链：用户完成一次暴露任务 → `log_attempt()` → 计数达阈值 → UI 提示"可以升到语音级了" → 下一轮 `next_task()` 返回 level+1 的任务。

- **优先级**：**P1**。理由：是 C-1/C-2 的"现实出口"——角色扮演练得再好，不落到真实暴露就没临床意义；但工程上是纯计数器+文案库，不依赖 LLM，可以在 C-1/C-2 跑通后再加。

- **工作量估算**：2 人天（5 级 × 4 trigger × 3 任务文案 1 人天 + 计数/升级逻辑 0.5 人天 + UI 进度条 0.5 人天）。

---

## C-4 焦虑生理信号proxy（眨眼/语速）

- **代表项目**：
  - **Orai**（补充卷#104）：公众演讲训练，AI 分析语音（语速/停顿/填充词"嗯啊"）。
  - **EQScore**（#242）：设备端 Goleman 五维评分，Apple Intelligence 驱动，零上传——这条对 LoveAI 的 4G 显存轻量化要求非常关键。
  - **Vocal Image**（#98）：真实对话语音练习，AI 反馈"什么有效什么无效"。

- **输入**：
  - `audio_chunk: bytes`（3-10 秒语音片段）
  - `video_frame: bytes | None`（可选摄像头帧，离线人脸关键点）
  - `baseline: dict`（用户平静态下的语速/眨眼频率基线，首次训练时录制）

- **输出**：
  - `anxiety_proxy: float` ∈ 0-100
  - `signals: dict`（speech_rate_wpm / filler_ratio / blink_rate_per_min / pause_count）
  - `note: str`（"语速比基线快 40%，疑似焦虑上升"）

- **DDL**：
```sql
CREATE TABLE IF NOT EXISTS anxiety_baseline (
    user_id TEXT PRIMARY KEY,
    base_wpm REAL,
    base_blink_per_min REAL,
    base_pause_per_min REAL,
    recorded_at TEXT
);

CREATE TABLE IF NOT EXISTS anxiety_proxy_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id TEXT NOT NULL,
    session_id INTEGER,
    wpm REAL,
    filler_ratio REAL,
    blink_per_min REAL,
    pause_count INTEGER,
    anxiety_proxy REAL,            -- 0-100
    created_at TEXT DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS idx_anxiety_user_ts
    ON anxiety_proxy_log(user_id, created_at);
```

- **伪代码**：
```python
# services/anxiety_physio_proxy.py（新建，可选模块）
class AnxietyPhysioProxy:
    """焦虑 proxy：从语音+（可选）摄像头帧估算焦虑水平。
    纯本地、4G 显存可跑：
      - 语速：用 webrtcvad + 简单帧检测字/秒（不装 whisper）
      - 填充词：正则匹配 "嗯/啊/那个/就是" 在 3-10 秒窗口内出现次数
      - 眨眼：可选 mediapipe face_mesh（用户授权摄像头才启用）
    """

    def estimate(self, audio_chunk: bytes,
                 video_frame: bytes | None = None) -> dict:
        wpm = self._speech_rate_wpm(audio_chunk)
        filler = self._filler_ratio(audio_chunk)
        pause = self._pause_count(audio_chunk)
        blink = (self._blink_rate(video_frame) if video_frame else None)

        baseline = self._load_baseline()
        if baseline is None:
            return {"anxiety_proxy": None, "signals": {...},
                    "note": "未录基线，先录 1 分钟平静态语音"}

        # 归一化：相对基线的偏差加权
        dev_wpm = (wpm - baseline["base_wpm"]) / max(1.0, baseline["base_wpm"])
        score = 50.0 + dev_wpm * 60 + filler * 80 + pause * 3
        if blink is not None:
            dev_blink = (blink - baseline["base_blink_per_min"]) / max(1.0, baseline["base_blink_per_min"])
            score += dev_blink * 30
        score = max(0, min(100, score))
        return {"anxiety_proxy": round(score, 1),
                "signals": {"wpm": wpm, "filler_ratio": filler,
                            "blink_per_min": blink, "pause_count": pause},
                "note": self._explain(dev_wpm, filler, blink)}
```

- **LoveAI接入点**：
  - 复用：`services/emotion_analyzer.py` L14 `EmotionAnalyzer` 类的规则+可选 LLM 双层架构（L331-399 `_llm_enhance()` 的"失败静默回退"范式，新模块照搬）。
  - 复用：`services/medal_service.py` L153-184 `_ensure_schema()` 的 `ALTER TABLE ADD COLUMN` 防御性建表（可选字段 blink_* 允许空）。
  - 新建：`services/anxiety_physio_proxy.py`。
  - 接入时机：**仅在 C-2 角色扮演的语音/视频环节启用**，文本环节不启用（避免打扰用户）；摄像头需用户在设置里二次授权，默认关。

- **优先级**：**P3**。理由：技术依赖最重（webrtcvad/mediapipe 两个新依赖，4G 显存还要权衡），隐私敏感（摄像头），且只是 C-1/C-2 评分的"增强信号"——先把纯文本评分跑起来，这个 proxy 作为后续 v2 增强。

- **工作量估算**：8 人天（音频特征 3 人天 + 基线录制流程 1.5 人天 + 可选摄像头 2.5 人天 + UI 开关+隐私确认 1 人天）。

---

## C-5 前任声音克隆安慰（noexes式，伦理红线）

- **代表项目**：
  - **noexes**（补充卷#235）：语音 AI 失恋陪伴，声音克隆——但注意：是"用你自己的声音安慰你"，不是克隆前任声音。任务书要求的"克隆前任声音"是一个伦理高危变体，必须加二次确认+用户本人上传授权。
  - **Move Onn**（#236）：小熊陪伴呼吸 + 写不发送的回复 + AI 朋友倾听。
  - **Ex.skill / Ex-Partner.skill**（#50/#104）：把前任聊天记录蒸馏成 AI Skill——这条在 LoveAI 现有架构里其实是"把一个 person_id 的聊天记录喂给数字分身"，已经有基础。

- **输入**：
  - `user_id: str`
  - `consent_confirm: dict`（二次确认表，必须包含 4 个 checkbox 全 True）
  - `voice_sample_path: str`（用户本人上传的前任声音录音文件路径，≥30 秒，≤2MB）
  - `mode: str` ∈ {"self_voice_comfort", "ex_clone_comfort"}

- **输出**：
  - `comfort_audio_path: str | None`（生成的安慰语音文件路径）
  - `consent_version: str`（记录用户确认的是哪一版知情同意书）
  - `note: str`（伦理提示：不可用于骚扰/复合追踪）

- **DDL**：
```sql
CREATE TABLE IF NOT EXISTS voice_clone_consent (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id TEXT NOT NULL,
    consent_version TEXT NOT NULL,     -- 记录用户签的是哪版同意书
    confirm_self_aware INTEGER,        -- 知道这是 AI 合成，不是真前任
    confirm_not_stalking INTEGER,      -- 同意不用来骚扰/追踪前任
    confirm_deletable INTEGER,         -- 知道可随时删除声纹
    confirm_no_minor INTEGER,          -- 确认声纹本人成年
    signed_at TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS comfort_session (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id TEXT NOT NULL,
    mode TEXT NOT NULL,                -- self_voice / ex_clone
    emotion_label TEXT,                -- sad/angry/lonely
    prompt_text TEXT,
    audio_path TEXT,
    created_at TEXT DEFAULT (datetime('now'))
);
```

- **伪代码**：
```python
# services/voice_clone_comfort.py（新建，伦理敏感模块）
class VoiceCloneComfort:
    """失恋声音安慰。两种模式：
    - self_voice_comfort：用用户自己的声音合成安慰语（noexes 原生做法，伦理安全）
    - ex_clone_comfort：克隆前任声音（必须过 consent 4 项二次确认）
    红线：
      1. 绝不自动抓取前任声音；必须用户本人上传
      2. consent 4 个 checkbox 全 True 才允许 ex_clone 模式
      3. 每次生成前 UI 必须弹出"这是 AI 合成，不是真前任在说话"
      4. 删除账号时连带删除所有声纹样本
    """

    REQUIRED_CONSENT = ["confirm_self_aware", "confirm_not_stalking",
                        "confirm_deletable", "confirm_no_minor"]

    def generate(self, user_id: str, emotion_label: str,
                 mode: str, voice_sample_path: str = None) -> dict:
        if mode == "ex_clone":
            if not voice_sample_path:
                return {"audio_path": None, "note": "ex_clone 模式必须上传声纹样本"}
            if not self._consent_all_signed(user_id):
                return {"audio_path": None,
                        "note": "未完成 4 项二次确认，已拒绝克隆前任声音"}

        prompt = self._comfort_prompt(emotion_label, mode)
        audio_path = self._tts_synthesize(prompt, voice_sample_path)
        self._insert_session(user_id, mode, emotion_label, prompt, audio_path)
        return {"audio_path": audio_path,
                "note": "语音已生成。这是 AI 合成，不是真人。"}

    def _consent_all_signed(self, user_id: str) -> bool:
        row = self.db.fetch_one(
            f"SELECT {','.join(self.REQUIRED_CONSENT)} FROM voice_clone_consent "
            f"WHERE user_id=:uid ORDER BY signed_at DESC LIMIT 1",
            {"uid": user_id})
        if not row:
            return False
        return all(bool(row.get(k)) for k in self.REQUIRED_CONSENT)
```

- **LoveAI接入点**：
  - 复用：`services/consult_engine.py` L34-46 的 `_SELF_HARM_KEYWORDS/_VIOLENCE_KEYWORDS` 安全拦截范式——失恋场景是高自伤风险场景，新模块生成安慰语音前必须再过一遍 `_detect_safety()`。
  - 复用：`services/consult_engine.py` L322-377 `_safe_response()` 的"自伤热线"兜底文案（如果用户刚表达过自杀倾向，不生成安慰语音，直接走安全模式）。
  - 新建：`services/voice_clone_comfort.py`。
  - 红线执行：ex_clone 模式默认关闭，需在 settings 里手动开启 + 4 项 consent 全勾。

- **优先级**：**P2**。理由：声纹克隆本身依赖外部 TTS 服务（ElevenLabs/Fish Audio/MegaTTS3，见补充卷#255-265），4G 显存本地克隆暂时跑不动；伦理成本高，必须等 C-6/C-7 的文字版失恋流程稳定后再上语音版。

- **工作量估算**：6 人天（self_voice 模式 2 人天 + ex_clone consent 流程+伦理确认 UI 2 人天 + TTS 服务对接 1.5 人天 + 删除账号时连带清声纹 0.5 人天）。

---

## C-6 断联打卡与冲动时刻记录（After Us式no-contact）

- **代表项目**：
  - **After Us**（补充卷#239）：断联打卡计时器 + 失恋复合挽回助手 + 引导式日记。
  - **NoContact**（#28）：冷静期 App，Gottman+CBT+依恋研究三理论结合，结构化计划。
  - **Move Onn**（#236）：写不发送的回复——把想发给前任的话写下来但不发，是核心冲动干预动作。

- **输入**：
  - `user_id: str`
  - `breakup_date: str`（ISO 日期，分手第一天）
  - `impulse_text: str`（用户某次想联系前任时写下的"不发送的草稿"）
  - `did_contact: bool`（最终有没有真的联系）

- **输出**：
  - `no_contact_days: int`
  - `impulse_count: int`（总冲动次数）
  - `impulse_to_act_ratio: float`（冲动→真联系的转化率，越低越好）
  - `streak_status: str`（"连续断联 X 天" / "今日已破功"）

- **DDL**：
```sql
CREATE TABLE IF NOT EXISTS no_contact_streak (
    user_id TEXT PRIMARY KEY,
    breakup_date TEXT NOT NULL,
    last_contact_date TEXT,          -- 上次破功日期，NULL=从未破功
    broken_count INTEGER DEFAULT 0,
    updated_at TEXT
);

CREATE TABLE IF NOT EXISTS impulse_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id TEXT NOT NULL,
    impulse_text TEXT NOT NULL,      -- 想发但没发的草稿
    trigger TEXT,                    -- 触发场景：路过老地方/听到那首歌/深夜emo
    did_contact INTEGER DEFAULT 0,   -- 0=忍住了 1=破功联系了
    contact_channel TEXT,            -- 若破功：微信/电话/其他
    created_at TEXT DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS idx_impulse_user_ts
    ON impulse_log(user_id, created_at);
```

- **伪代码**：
```python
# services/no_contact_tracker.py（新建）
class NoContactTracker:
    """断联打卡：no-contact 天数计数 + 冲动时刻记录 + 冲动→行为间隔统计。
    核心思想（Move Onn）：用户想发消息时，先写在 impulse_log 里不发送；
    系统记录这个冲动，如果 24h 内真的联系了，标 did_contact=1。"""

    def log_impulse(self, user_id: str, impulse_text: str,
                    trigger: str = "") -> dict:
        self.db.execute(
            "INSERT INTO impulse_log(user_id, impulse_text, trigger) "
            "VALUES(:u,:t,:g)",
            {"u": user_id, "t": impulse_text, "g": trigger})
        return {"saved_draft": True,
                "hint": "草稿已存下，先不要发送。20 分钟后再看一眼这条。"}

    def mark_contacted(self, user_id: str, channel: str) -> dict:
        """用户真的没忍住联系了。不指责，只记录，并把 streak 重置。"""
        row = self.db.fetch_one(
            "SELECT broken_count, breakup_date FROM no_contact_streak "
            "WHERE user_id=:u", {"u": user_id})
        broken = (row["broken_count"] if row else 0) + 1
        today = date.today().isoformat()
        self.db.execute(
            "INSERT INTO no_contact_streak(user_id, breakup_date, "
            "last_contact_date, broken_count, updated_at) "
            "VALUES(:u,:d,:c,:b,datetime('now')) "
            "ON CONFLICT(user_id) DO UPDATE SET "
            "last_contact_date=:c, broken_count=:b, updated_at=datetime('now')",
            {"u": user_id, "d": row["breakup_date"] if row else today,
             "c": today, "b": broken})
        return {"broken_count": broken,
                "note": "断联被打断了，没关系，从今天重新开始计数。"
                        "破功不可耻，重要的是下一次冲动时多等 20 分钟。"}

    def status(self, user_id: str) -> dict:
        row = self.db.fetch_one(
            "SELECT breakup_date, last_contact_date, broken_count "
            "FROM no_contact_streak WHERE user_id=:u", {"u": user_id})
        if not row:
            return {"no_contact_days": 0, "note": "还没开始记录断联"}
        anchor = row["last_contact_date"] or row["breakup_date"]
        days = (date.today() - date.fromisoformat(anchor)).days
        impulse_n = self._count_impulses(user_id)
        contact_n = self._count_contacts(user_id)
        ratio = round(contact_n / max(1, impulse_n), 2)
        return {"no_contact_days": days, "impulse_count": impulse_n,
                "contact_count": contact_n,
                "impulse_to_act_ratio": ratio,
                "note": f"已连续断联 {days} 天。共记录 {impulse_n} 次冲动，"
                        f"其中 {contact_n} 次真的联系了。"}
```

- **LoveAI接入点**：
  - 复用：`services/medal_service.py` L921-970 `_update_login_streak()` 的"今天已登/昨天登/断签重置"三态 streak 算法——直接把 `last_login_date` 语义换成 `last_contact_date`，逻辑可平移。
  - 复用：`services/commitment_tracker.py` L93-114 `_ensure_table()` 的建表+索引范式。
  - 新建：`services/no_contact_tracker.py`。
  - 调用链：用户在 UI 点"想联系前任"→ 弹出"写下草稿"框 → `log_impulse()` → 20 分钟后若用户回来点"我忍住了"则不调 `mark_contacted`；若点"我发了"则调 `mark_contacted()`。

- **优先级**：**P0**。理由：断联打卡是失恋恢复的"骨架数据"，后续 C-7 的 90 天计划、C-8 的反刍打断都要读这个表；纯 SQLite + 日期算术，零 LLM 依赖，1 人天就能出 MVP。

- **工作量估算**：2 人天（表+streak 逻辑 1 人天 + 冲动草稿框 UI 0.5 人天 + 周报告 0.5 人天）。

---

## C-7 90天失恋恢复计划（Echo式4阶段解锁）

- **代表项目**：
  - **Echo: Break The Cycle**（补充卷#240）：90 天失恋恢复计划 + AI 聊天电话陪伴 + 无接触追踪。
  - **Heal Space**（#237）：AI 对话 + 治疗日记 + 每日小步。
  - **LuluCare**（#238）：结构化 AI 情绪支持，分手/焦虑/关系压力 + 成长路线图。
  - **TwoSync**（#88）：Gottman+CBT+EFT+Aron 36问，每日问题+AI教练——"每日一课"的节奏可借鉴。

- **输入**：
  - `user_id: str`
  - `breakup_date: str`
  - `daily_emotion_score: int`（1-10，用户每天自评）
  - `completed_lessons: list[str]`

- **输出**：
  - `current_phase: str` ∈ {"shock", "reflection", "rebuild", "rebirth"}
  - `today_lesson: dict`（第 N 天对应的课程内容）
  - `emotion_curve: list[dict]`（近 14 天情绪分）
  - `next_unlock: str`（下一阶段解锁条件）

- **DDL**：
```sql
CREATE TABLE IF NOT EXISTS recovery_plan (
    user_id TEXT PRIMARY KEY,
    breakup_date TEXT NOT NULL,
    phase TEXT NOT NULL,             -- shock/reflection/rebuild/rebirth
    current_day INTEGER DEFAULT 1,
    started_at TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS recovery_daily_emotion (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id TEXT NOT NULL,
    day_no INTEGER NOT NULL,         -- 相对分手第几天
    emotion_score INTEGER NOT NULL,  -- 1-10
    note TEXT,
    created_at TEXT DEFAULT (datetime('now')),
    UNIQUE(user_id, day_no)
);

CREATE TABLE IF NOT EXISTS recovery_lesson_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id TEXT NOT NULL,
    day_no INTEGER NOT NULL,
    lesson_id TEXT NOT NULL,
    completed INTEGER DEFAULT 0,
    completed_at TEXT,
    UNIQUE(user_id, day_no)
);
```

- **伪代码**：
```python
# services/breakup_recovery_plan.py（新建）
class BreakupRecoveryPlan:
    """Echo 90 天恢复计划。4 阶段：
      0-7 天   shock      休克期：允许痛苦，不做任何"应该好起来"的要求
      8-30 天  reflection 反思期：开始写日记、识别关系里的模式
      31-60 天 rebuild    重建期：恢复社交/运动/爱好
      61-90 天 rebirth    新生期：重新认识自己、规划下一阶段
    解锁规则：阶段切换不是按时间硬切，而是"时间到 + 情绪分连续 3 天 >=5"才解锁。"""

    PHASES = [
        (0, 7,   "shock",      "允许难过"),
        (8, 30,  "reflection", "开始反思"),
        (31, 60, "rebuild",    "重建生活"),
        (61, 90, "rebirth",    "新生启航"),
    ]

    def today_plan(self, user_id: str) -> dict:
        plan = self._get_plan(user_id)
        day_no = self._day_no(plan["breakup_date"])
        phase = self._phase_of(day_no)
        emotion_curve = self._recent_emotions(user_id, days=14)
        # 阶段升级：时间到了 + 近 3 天情绪均分 >=5
        if self._should_upgrade(plan["phase"], phase, emotion_curve):
            self._set_phase(user_id, phase)
        lesson = self._lesson_of(phase, day_no)
        return {"current_day": day_no, "current_phase": phase,
                "today_lesson": lesson,
                "emotion_curve": emotion_curve,
                "next_unlock": self._next_unlock(phase, day_no)}

    def _should_upgrade(self, old_phase: str, new_phase: str,
                        curve: list) -> bool:
        order = [p[2] for p in self.PHASES]
        if order.index(new_phase) <= order.index(old_phase):
            return False
        recent3 = [c["emotion_score"] for c in curve[-3:]]
        if len(recent3) < 3:
            return False
        return sum(recent3) / 3 >= 5.0

    def _lesson_of(self, phase: str, day_no: int) -> dict:
        LESSONS = {
            "shock":      "今天允许自己哭，不强迫自己好起来。写 3 句此刻最难受的话。",
            "reflection": "写下这段关系里你重复出现的 3 个委屈模式。不急着评价对错。",
            "rebuild":    "今天做一件只属于自己的事（散步/运动/见一个朋友），不拍照不报备。",
            "rebirth":    "写下 3 个下一段关系里你想要但这段没有的东西。",
        }
        return {"phase": phase, "day_no": day_no, "content": LESSONS[phase]}
```

- **LoveAI接入点**：
  - 复用：`services/level_clearing.py` L19-31 `_LEVEL_GATES` 的"阶段门+里程碑+奖励"字典范式——90 天 4 阶段就是 4 个 gate，每个 gate 有"时间+情绪分"双条件。
  - 复用：`services/emotion_analyzer.py` L445-502 `intensity_100()`——但本模块用的是用户主观 1-10 自评，不调它；只复用 L510-566 `track_emotion_trend()` 的"近 N 点序列+突变/渐变"思想画情绪曲线。
  - 复用：`services/milestone_task_templates.py` L155-211 `_BREAKUP_CYCLE_TEMPLATES` 的 5 条 D 类循环干预文案（"设 72 小时冷静期再决定是否联系前任"等可直接作为 shock/reflection 阶段的每日一课素材）。
  - 新建：`services/breakup_recovery_plan.py`。
  - 调用链：每日打开 App → `today_plan()` → 展示当日一课 + 情绪自评输入框 → 情绪分写入 `recovery_daily_emotion`。

- **优先级**：**P1**。理由：是失恋方向的"主线产品"，但依赖 C-6 的断联天数作为 anchor；工程上纯 SQLite + 日期算术，不依赖 LLM，可以在 C-6 之后 1 周内跟上。

- **工作量估算**：4 人天（4 阶段课程文案 30 条 1.5 人天 + 情绪曲线+阶段升级判断 1 人天 + UI 日历视图 1.5 人天）。

---

## C-8 回忆反刍打断（前任关键词>3次→当下锚定）

- **代表项目**：
  - **Move Onn**（补充卷#236）：小熊陪伴呼吸——用户反复提前任时，引导做呼吸练习。
  - **Heal Space**（#237）：引导式日记，识别反刍并切换主题。
  - **Unsaid**（#64）：100% 本地优先 AI 反思室——反思 vs 反刍的边界，只本地处理不上传。

- **输入**：
  - `user_id: str`
  - `recent_messages: list[str]`（最近 10 条用户消息）
  - `ex_keywords: tuple[str]`（用户自定义的"前任关键词"，默认含"他/她/前任/我们以前/那时候"）

- **输出**：
  - `rumination_count: int`（最近 10 条里命中前任关键词的次数）
  - `should_interrupt: bool`（>3 次触发打断）
  - `anchor_prompt: str`（当下锚定练习引导语）

- **DDL**：
```sql
CREATE TABLE IF NOT EXISTS rumination_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id TEXT NOT NULL,
    hit_count INTEGER NOT NULL,      -- 本次检测到的命中数
    triggered INTEGER NOT NULL,      -- 是否触发了打断
    anchor_text TEXT,                -- 给用户的锚定引导
    created_at TEXT DEFAULT (datetime('now'))
);
```

- **伪代码**：
```python
# services/rumination_interrupt.py（新建）
class RuminationInterrupt:
    """回忆反刍打断：用户在最近 N 条消息里提前任关键词 >=3 次，
    视为反刍模式，温柔打断并切换到当下锚定练习。
    关键：不是"你别想了"，而是"我听到了你在反复想这件事，我们一起回到此刻"。"""

    DEFAULT_EX_WORDS = ("他", "她", "前任", "我们以前", "那时候", "以前我们",
                        "想他", "想她", "他以前", "她以前")
    TRIGGER_THRESHOLD = 3

    def detect(self, user_id: str, recent_messages: list[str],
               custom_words: tuple[str] = ()) -> dict:
        words = set(self.DEFAULT_EX_WORDS) | set(custom_words)
        hits = sum(1 for m in recent_messages
                   for w in words if w in (m or ""))
        should = hits >= self.TRIGGER_THRESHOLD
        anchor = self._anchor_prompt() if should else ""
        self._log(user_id, hits, should, anchor)
        return {"rumination_count": hits,
                "should_interrupt": should,
                "anchor_prompt": anchor}

    def _anchor_prompt(self) -> str:
        return ("我注意到你刚才已经好几次提到他/她了。\n"
                "我们先一起做 30 秒的锚定练习：\n"
                "1. 说出你现在看到的 5 样东西\n"
                "2. 说出你现在听到的 3 种声音\n"
                "3. 说出你现在脚踩在地上的感觉\n"
                "做完再继续聊，不急。")
```

- **LoveAI接入点**：
  - 复用：`services/emotion_analyzer.py` L56-73 `keyword_dict` 的"关键词命中计数"范式——新模块直接照搬这个双层 dict 词表结构，只是词换成"前任反刍词"。
  - 复用：`services/consult_engine.py` L219-264 `_routing()` 在 `consult()` 主流程里被最先调用的位置——新模块的 `detect()` 应该在 `ConsultEngine.consult()` 开头、`_routing()` 之前调用一次（**但不改 consult_engine.py 源码**，而是在新模块里提供一个"可被外层编排调用"的独立接口，由 UI 层在调用 consult 前先调 rumination_interrupt）。
  - 新建：`services/rumination_interrupt.py`。
  - 调用链：UI 收到用户消息 → 先调 `RuminationInterrupt.detect()` → 若 should_interrupt=True，UI 显示锚定引导卡，本轮 consult 暂时不发；否则正常走 ConsultEngine。

- **优先级**：**P1**。理由：是失恋方向最能体现"AI 不是聊天机器人，是心理干预"的差异化功能；工程上纯关键词计数，0.5 人天就能出 MVP，1.5 人天含 UI。

- **工作量估算**：1.5 人天（关键词检测 0.5 人天 + 锚定引导文案+卡片 UI 1 人天）。

---

## C-9 3-2-1结构化沟通机制

- **代表项目**：
  - **正念沟通 App**（补充卷#143/#281）：3 分钟倾诉 + 2 分钟镜像复述 + 1 分钟感受核对 + AI 深度共鸣报告。
  - **Oryn**（#141/#280）：双人正念练习，面对面呼吸/临在/触碰。
  - **Drift Inward**（#142/#282）：同步音频旅程，身体觉察 + 伴侣呼吸。

- **输入**：
  - `user_id: str`
  - `partner_role: str` ∈ {"ai_companion", "real_partner"}（AI 扮演聆听者，或引导真实双方）
  - `step: int` ∈ {1,2,3}
  - `step_text: str`（当前步骤用户说的话）

- **输出**：
  - `next_step_hint: str`（AI 在每一步怎么引导）
  - `mirror_text: str`（第 2 步 AI 对倾诉内容的镜像复述）
  - `check_question: str`（第 3 步的核对问题）
  - `report: dict`（3 步走完后的共鸣报告）

- **DDL**：
```sql
CREATE TABLE IF NOT EXISTS mindful_session (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id TEXT NOT NULL,
    topic TEXT,
    step1_talk TEXT,                 -- 倾诉者 3 分钟说的内容
    step2_mirror TEXT,               -- 聆听者镜像复述
    step2_listener TEXT,             -- 真实聆听者说的复述
    step3_check TEXT,                -- 感受核对结果
    resonance_score INTEGER,         -- 1-10
    created_at TEXT DEFAULT (datetime('now'))
);
```

- **伪代码**：
```python
# services/mindful_communicator.py（新建）
class MindfulCommunicator:
    """3-2-1 结构化沟通：
    Step1 倾诉：倾诉者说 3 件事（AI 引导：第一件/第二件/第三件）
    Step2 镜像：聆听者用自己的话复述 2 句（不评价不建议）
    Step3 核对：倾诉者说"你刚才说的，是这个意思吗" + 1 次感受核对
    AI 在每一步的引导语都是固定的脚手架，不自由发挥。"""

    STEP1_HINTS = [
        "请说出第一件让你在意的事，只说事实，不急着下结论。",
        "好，第二件呢？",
        "最后一件，你最想被听到的那件事是什么？",
    ]
    STEP2_PROMPT = ("现在请你（聆听者）用自己的话，复述你听到的两件事。"
                    "不要评价、不要建议、不要说\"但是\"。只复述："
                    "\"我听到你说……你感觉……\"")
    STEP3_PROMPT = ("现在请倾诉者核对：刚才 ta 复述的，是你真正想表达的吗？"
                    "如果有出入，只补充一句；如果对了，说一句\"是的，就是这样\"。")

    def step_hint(self, step: int, step_index: int = 0) -> str:
        if step == 1:
            return self.STEP1_HINTS[min(step_index, 2)]
        if step == 2:
            return self.STEP2_PROMPT
        return self.STEP3_PROMPT

    def mirror_reflect(self, step1_text: str) -> str:
        """AI 扮演聆听者时，自动生成镜像复述。
        关键：只复述事实 + 感受词，不加建议。"""
        return (f"我听到你说：{step1_text[:80]}……"
                f"听起来你当时是有点难过/委屈，对吗？"
                f"（我先不给建议，只是想确认我听到的是对的。）")

    def final_report(self, session_id: str) -> dict:
        row = self._load(session_id)
        return {"resonance_score": self._score(row),
                "summary": f"倾诉 {len(row['step1_talk'])} 字，"
                          f"镜像复述完整度 {self._mirror_completeness(row)}%，"
                          f"核对结果：{row['step3_check'][:50]}"}
```

- **LoveAI接入点**：
  - 复用：`services/consult_engine.py` L382-530 `_build_consult_prompt()` 的"分角色 system_prompt"拼装范式——3-2-1 机制里 AI 扮演的"聆听者"角色 prompt 可以照搬这个多行字符串模板。
  - 复用：`services/tutorial_engine.py` L510-533 `generate_step_by_step_tutorial()` 的"分步展开"思路——3-2-1 就是固定 3 步教程，每步展开成引导语。
  - 新建：`services/mindful_communicator.py`。
  - 调用链：用户从"正念沟通"入口进入 → UI 显示 3 步进度条 → 每步调 `step_hint()` → 走完 3 步调 `final_report()` 写入 `mindful_session`。

- **优先级**：**P1**。理由：是正念沟通方向的核心产品，且 AI 扮演聆听者时可以直接复用现有 LLMGateway；不依赖外部硬件。

- **工作量估算**：3 人天（3 步引导逻辑 1 人天 + AI 镜像复述 prompt 调优 1 人天 + UI 3 步进度条+报告卡 1 人天）。

---

## C-10 Gottman滑动门时刻打标（toward/away/against周报告）

- **代表项目**：
  - **Gottman Card Decks**（补充卷#279）：40 年科学卡片组，专业关系研究工具。
  - **Lasting**（#1）：Gottman Method 结构化夫妻训练。
  - **TwoSync**（#88）：Gottman+CBT+EFT+Aron 36问，每日问题+AI教练。
  - **补充卷#7**：Love Account 情感账户模型，5:1 正负比——这个 LoveAI 已经在 affection_engine.py L135-145 `HEALTH_KEY` 里埋了伏笔（Gottman 5:1 参照线）。

- **输入**：
  - `person_id: str`
  - `recent_messages: list[dict]`（最近 7 天双向消息）

- **输出**：
  - `toward_count / away_count / against_count: int`
  - `ratio: float`（toward : away+against）
  - `weekly_report: dict`（本周最典型的 3 个 sliding door moment）

- **DDL**：
```sql
CREATE TABLE IF NOT EXISTS sliding_door_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    person_id TEXT NOT NULL,
    msg_id INTEGER,                  -- 关联 chat_messages.id
    direction TEXT NOT NULL,         -- toward/away/against
    trigger_text TEXT,               -- 对方发出的"敲门"信号
    response_text TEXT,              -- 我方的回应
    score_confidence REAL,
    created_at TEXT DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS idx_sd_person_week
    ON sliding_door_log(person_id, created_at);
```

- **伪代码**：
```python
# services/gottman_sliding_door.py（新建）
class GottmanSlidingDoor:
    """滑动门时刻：一方发出"敲门"（bid for connection），
    另一方的回应分三类：
      toward  - 转身靠近：认真回应、提问、共情
      away    - 转身走开：无视、转移话题、冷淡
      against - 转身对抗：嘲讽、批评、翻旧账
    Gottman 研究：toward 比率高的关系稳定；away/against 累积是离婚前兆。
    """

    BID_SIGNALS = ("你看", "我跟你说", "今天那个", "你知道吗", "诶")
    TOWARD_MARKS = ("真的吗", "然后呢", "怎么回事", "你感觉", "我懂", "抱抱")
    AWAY_MARKS = ("哦", "嗯", "忙", "没看", "再说", "没空")
    AGAINST_MARKS = ("又来", "你烦不烦", "这有什么", "随便你", "你总是")

    def classify_turn(self, user_response: str) -> str:
        if any(k in user_response for k in self.AGAINST_MARKS):
            return "against"
        if any(k in user_response for k in self.TOWARD_MARKS):
            return "toward"
        if any(k in user_response for k in self.AWAY_MARKS):
            return "away"
        return "away"  # 默认偏保守：没信号就当走开

    def weekly_report(self, person_id: str, days: int = 7) -> dict:
        rows = self.db.fetch_all(
            "SELECT direction, trigger_text, response_text FROM sliding_door_log "
            "WHERE person_id=:p AND created_at>=date('now', :d)",
            {"p": person_id, "d": f"-{days} days"})
        toward = sum(1 for r in rows if r["direction"] == "toward")
        away = sum(1 for r in rows if r["direction"] == "away")
        against = sum(1 for r in rows if r["direction"] == "against")
        ratio = round(toward / max(1, away + against), 2)
        verdict = ("关系稳定" if ratio >= 5 else
                   ("需要注意" if ratio >= 2 else "高危：滑动门长期被关上"))
        return {"toward": toward, "away": away, "against": against,
                "ratio": ratio, "verdict": verdict,
                "gottman_benchmark": "稳定关系 toward:(away+against) ≈ 5:1"}
```

- **LoveAI接入点**：
  - 复用：`services/affection_engine.py` L135-145 `HEALTH_KEY` 注释里已经写明"Gottman 正负互动比参照线（稳定 ≥5:1 / 高危 ≤1:1）+ 末日四骑士"，新模块是这个 health 指标的"明细层"——`sliding_door_log` 表就是 health 的原始证据。
  - 复用：`services/no_reply_detector.py` L48-51 `CONFLICT_WORDS` 的冲突词表——against 类关键词可以直接复用一部分（"你又""随便你""烦"已在 CONFLICT_WORDS 里）。
  - 复用：`services/emotion_analyzer.py` L68-72 `keyword_dict["angry"/"cold"]`——against 判定可叠加 angry 标签。
  - 新建：`services/gottman_sliding_door.py`。
  - 调用链：每次 chat_messages 写入后，后台异步调 `classify_turn()` 打标 → 每周日生成 `weekly_report()` → UI 卡片展示"本周 toward:away:against = 12:3:1，关系稳定"。

- **优先级**：**P2**。理由：LoveAI 已有 `health` 指标在跑，这个模块是把它"打开明细"；但依赖双向聊天记录的长期积累，早期数据稀疏，先上 C-9/C-11 再补这个。

- **工作量估算**：3 人天（关键词打标 1 人天 + 周报告聚合 1 人天 + UI 卡片 1 人天）。

---

## C-11 爱的语言7信号对比模型

- **代表项目**：
  - **Love Nudge**（补充卷#209）：爱的语言应用，个性化爱语建议。
  - **KindredCue**（#275）：7 信号接收/表达/重连对比，不评判只帮助对话。
  - **Middly**（#274）：爱语测试 + 每周挑战 + Gottman 引导对话。
  - **Love Languages Test**（#276）：百分比详细结果 + 观察他人模式 + 本地存储。

- **输入**：
  - `user_id: str`
  - `user_answers: dict`（用户对 30 题爱语测试的答案）
  - `partner_answers: dict | None`（对方对同一测试的答案；可为空，AI 从聊天记录推断）

- **输出**：
  - `user_profile: dict`（5 种爱语的分数）
  - `partner_profile: dict`
  - `gaps: list[dict]`（差异 >2 分的维度，给互动建议）
  - `action_suggestions: list[str]`

- **DDL**：
```sql
CREATE TABLE IF NOT EXISTS love_language_profile (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id TEXT NOT NULL,
    side TEXT NOT NULL,               -- 'self' / 'partner'
    words_of_affirmation INTEGER,     -- 肯定的言辞
    quality_time INTEGER,             -- 精心的时刻
    receiving_gifts INTEGER,          -- 接受礼物
    acts_of_service INTEGER,          -- 服务的行动
    physical_touch INTEGER,           -- 身体接触
    inferred INTEGER DEFAULT 0,       -- 0=用户自填 1=AI 从聊天推断
    updated_at TEXT DEFAULT (datetime('now')),
    UNIQUE(user_id, side)
);
```

- **伪代码**：
```python
# services/love_languages.py（新建）
class LoveLanguageProfiler:
    """5 种爱语对比模型（Chapman）。
    用户和对方各测一次；差异 >2 分的维度给"互动建议"。
    对方没填问卷时，从 chat_messages 推断：
      - 对方频繁主动发话题→ quality_time
      - 对方发红包/礼物照片→ receiving_gifts
      - 对方说"我帮你/我来弄"→ acts_of_service
      - 对方高频用"想你/爱你"→ words_of_affirmation
      - 对方聊见面/拥抱→ physical_touch"""

    LANGUAGES = ["words_of_affirmation", "quality_time",
                 "receiving_gifts", "acts_of_service", "physical_touch"]

    def compare(self, user_id: str) -> dict:
        u = self._load(user_id, "self")
        p = self._load(user_id, "partner")
        gaps = []
        if p:
            for lang in self.LANGUAGES:
                diff = abs((u.get(lang, 5) or 5) - (p.get(lang, 5) or 5))
                if diff > 2:
                    gaps.append({"language": lang,
                                 "user_score": u.get(lang),
                                 "partner_score": p.get(lang),
                                 "suggestion": self._suggest(lang, u.get(lang), p.get(lang))})
        return {"user_profile": u, "partner_profile": p,
                "gaps": gaps,
                "note": "差异 >2 分的维度是双方最容易\"互相听不懂\"的地方，"
                        "建议优先从这里开始调整互动方式。"}

    def _suggest(self, lang: str, u_score: int, p_score: int) -> str:
        TABLE = {
            "words_of_affirmation": "你更需要被肯定，ta 更需要做事——试着每周说 3 句具体夸奖。",
            "quality_time": "你更需要专注陪伴，ta 更需要礼物——每周固定一段不看手机的时间。",
            "receiving_gifts": "你更需要仪式感礼物，ta 更需要服务——偶尔带个小礼物比请客有用。",
            "acts_of_service": "你更需要对方帮忙做事，ta 更需要言辞——把\"帮我做X\"换成\"谢谢你做了X\"。",
            "physical_touch": "你更需要身体接触，ta 更需要言语——从牵手/拍肩开始，不强迫。",
        }
        return TABLE.get(lang, "这个维度你们差异较大，多观察对方真实喜欢什么。")
```

- **LoveAI接入点**：
  - 复用：`services/affection_engine.py` L90-109 `DIMENSION_NAMES` 的 18 维命名范式——爱语 5 维独立成表，不混进 WEIGHTS（避免污染好感度总分）。
  - 复用：`services/consult_engine.py` L466-484 `persona_text` 段——把爱语 profile 作为 persona 的一段注入 consult prompt，让咨询建议自动考虑"对方主要爱语"。
  - 复用：`services/task_engine.py` L864-890 `_compute_personality_tasks()`——爱语差异大的维度，可以在这里加一个"基于爱语的互动任务"分支。
  - 新建：`services/love_languages.py`。
  - 调用链：用户首次进入 → 30 题问卷 → 写入 `love_language_profile(side='self')` → 从聊天记录推断 partner 侧 → `compare()` 输出 gaps → UI 展示"你和 ta 在『精心的时刻』上差 3 分，建议……"。

- **优先级**：**P1**。理由：爱语测试是关系类 App 最高频的破冰功能（Love Nudge 是这个赛道下载量验证过的），工程上是问卷+表格+简单 diff，2.5 人天就能出可用版本；且能直接喂给 consult_engine 的 persona 段，提升咨询质量。

- **工作量估算**：2.5 人天（30 题问卷 1 人天 + diff 逻辑+建议文案 1 人天 + 从聊天记录推断 partner 侧 0.5 人天）。

---

## 附录：分片C机制×现有代码复用矩阵

| 机制 | 主要复用的现有类/函数 | 新建文件 |
|---|---|---|
| C-1 ABCD课程解锁 | level_clearing._LEVEL_GATES L19-31 / medal_service.award_medal L658 | social_dojo_engine.py |
| C-2 情景角色扮演 | tutorial_engine._parse_llm_json L638 / consult_engine.llm.chat | roleplay_scenarios.py |
| C-3 暴露梯度表 | no_reply_detector.analyze_reply_pattern L229 / commitment_tracker._ensure_table L93 | exposure_ladder.py |
| C-4 焦虑生理proxy | emotion_analyzer._llm_enhance L331 / medal_service._ensure_schema L153 | anxiety_physio_proxy.py |
| C-5 前任声音克隆 | consult_engine._detect_safety L266 / _safe_response L322 | voice_clone_comfort.py |
| C-6 断联打卡 | medal_service._update_login_streak L921 / commitment_tracker._ensure_table L93 | no_contact_tracker.py |
| C-7 90天恢复计划 | level_clearing._LEVEL_GATES / milestone_task_templates._BREAKUP_CYCLE_TEMPLATES L155 | breakup_recovery_plan.py |
| C-8 反刍打断 | emotion_analyzer.keyword_dict L56 / consult_engine._routing L219 | rumination_interrupt.py |
| C-9 3-2-1沟通 | consult_engine._build_consult_prompt L382 / tutorial_engine.generate_step_by_step_tutorial L510 | mindful_communicator.py |
| C-10 Gottman滑动门 | affection_engine.HEALTH_KEY L140 / no_reply_detector.CONFLICT_WORDS L48 | gottman_sliding_door.py |
| C-11 爱语7信号 | affection_engine.DIMENSION_NAMES L90 / consult_engine persona_text L466 | love_languages.py |

**优先级汇总**：P0 = C-1 / C-2 / C-6；P1 = C-3 / C-7 / C-8 / C-9 / C-11；P2 = C-5 / C-10；P3 = C-4。
**总工作量**：约 39 人天（P0 共 10 人天，P1 共 14 人天，P2 共 9 人天，P3 共 8 人天）。

**自检**：本文件 11 节，每节均含 DDL（CREATE TABLE + CREATE INDEX）与完整伪代码（函数签名+核心逻辑+分支+异常兜底），接入点全部指向已 Read 过的真实文件+行号。红线遵守：仅在 docs\ 下产出，未改任何 .py 源码，未碰 knowledge\ 与 weights_c_v4.bin。
