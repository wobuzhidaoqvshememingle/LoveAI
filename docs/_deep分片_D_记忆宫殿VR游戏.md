# 竞品深挖·分片D：记忆宫殿空间编码 + VR/AR约会 + 游戏化情侣长短期机制

> 元信息：分片D覆盖机制数=11，机制清单=[D-1 Method of Loci宫殿结构与锚点绑定, D-2 记忆节点AI视觉锚点图, D-3 宫殿导航引导式回忆状态机, D-4 宫殿多场景扩展与锚点上限, D-5 卡通头像约会·好感阈值解锁照片, D-6 Live2D共处房间·同步看片+表情弹幕, D-7 即时心动微涨+心跳动效, D-8 每日三问+连续打卡streak, D-9 中期里程碑纪念相册, D-10 长期养成Lv1-Lv100解锁, D-11 反倦怠·沉默召回/高强度给空间]
>
> 生成时间：2026-10-27 ｜ 分片工程师：分片D ｜ 已拆 P0-1/P0-2/P0-3/P0-4/P0-5/P0-6/P1-1~P1-6 不重复
> 红线遵守：只在 docs/ 下写文件；knowledge/ 冻结区不碰；weights_c_v4.bin 不读不写；不改任何现有 py 源码，全部以「新建文件路径」形式给出接入建议。

---

## D-1 Method of Loci 宫殿结构与锚点绑定

- **代表项目**：
  - **Mnemorium**（补充卷#268，免费桌面端）：从用户自己房间照片生成宫殿，把每条待记项钉到房间一个物理位置（门/桌/窗/椅/画），间隔重复按位置顺序回忆。
  - **Mind Palace: Memory Trainer**（#270）：超现实 AI 生成宫殿（不止真实房间），自动把学习项钉到锚点，检索时 AI 扮演导游按位置巡游。
  - **Memoria Palace**（#272）：自定义宫殿 + 照片 + 每日练习模式 + 连续打卡。
  - LoveAI 改造点：竞品记的是"学习材料"，LoveAI 要记的是"你们俩的共同记忆节点"（她说过的事/你们的约定/吵架和好瞬间），每个节点 = 一条 chat_messages 里抽出来的高价值事实，绑到宫殿某个 locust。

- **输入**：
  - `person_id: str`
  - `memories: list[dict]` —— 来自 RAG/历史消息抽取出的候选记忆 `[{content, source_msg_id, mood, importance}]`
  - `palace_layout: str` —— 宫殿户型 JSON（由 D-4 扩展，默认客厅 8 锚点）
  - `user_choice: Optional[str]` —— 用户手动指定锚点位置，None 时 AI 自动分配

- **输出**：
  - `{bound_nodes: [{node_id, locust_key, locust_name, memory_content, image_path}], overflow: int}`
  - `overflow` = 候选记忆数 - 可用锚点数，超出走 D-4 的新场景扩容。

- **DDL**：
```sql
-- 宫殿房间（一个 person 可有多间，D-4 扩展）
CREATE TABLE IF NOT EXISTS memory_palace_rooms (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    person_id     TEXT NOT NULL,
    room_key      TEXT NOT NULL,           -- living/bedroom/cafe/beach...
    room_name     TEXT NOT NULL,           -- 客厅/卧室/海边...
    theme_desc    TEXT DEFAULT '',         -- 喂给 SD 的房间氛围 prompt 片段
    max_locusts   INTEGER DEFAULT 8,       -- 本房间锚点上限
    created_at    TEXT DEFAULT (datetime('now')),
    UNIQUE(person_id, room_key)
);
CREATE INDEX IF NOT EXISTS idx_palace_room_person ON memory_palace_rooms(person_id);

-- 锚点（房间内的物理位置）
CREATE TABLE IF NOT EXISTS memory_locusts (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    room_id       INTEGER NOT NULL,
    slot_index    INTEGER NOT NULL,        -- 0..max_locusts-1，巡游顺序
    locust_key    TEXT NOT NULL,           -- door/table/window/chair/painting/couch/shelf/bed
    locust_name   TEXT NOT NULL,           -- 正门/红木桌/落地窗...
    UNIQUE(room_id, slot_index),
    FOREIGN KEY(room_id) REFERENCES memory_palace_rooms(id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS idx_locust_room ON memory_locusts(room_id);

-- 记忆节点绑定：一条记忆钉在一个锚点上（一锚点同时刻只挂一条主记忆）
CREATE TABLE IF NOT EXISTS memory_nodes (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    person_id     TEXT NOT NULL,
    locust_id     INTEGER,                 -- NULL=未挂点（待分配）
    content       TEXT NOT NULL,           -- 记忆正文（一句话）
    source_msg_id INTEGER,                 -- 来源 chat_messages.id，可空
    mood          TEXT DEFAULT 'neutral',   -- happy/sad/soft/important
    importance    REAL DEFAULT 0.5,        -- 0-1，抽记忆时的排序分
    visit_count   INTEGER DEFAULT 0,       -- 被导游回忆过几次
    last_visit_at TEXT,
    image_path    TEXT,                    -- D-2 生成的视觉锚点图
    created_at    TEXT DEFAULT (datetime('now')),
    UNIQUE(locust_id)                    -- 一个锚点同时刻只挂一条
);
CREATE INDEX IF NOT EXISTS idx_node_person ON memory_nodes(person_id);
CREATE INDEX IF NOT EXISTS idx_node_locust ON memory_nodes(locust_id);
CREATE INDEX IF NOT EXISTS idx_node_importance ON memory_nodes(person_id, importance DESC);
```

- **伪代码**：
```python
# services/memory_palace.py（新建）
class MemoryPalace:
    DEFAULT_LOUSTS = [
        ("door", "正门"), ("table", "红木桌"), ("window", "落地窗"),
        ("chair", "老藤椅"), ("painting", "墙上那幅画"), ("couch", "沙发角"),
        ("shelf", "书架第三层"), ("lamp", "落地灯旁"),
    ]

    def __init__(self, db):
        self.db = db
        self._ensure_schema()

    def _ensure_schema(self):
        # 执行上面 DDL（CREATE TABLE IF NOT EXISTS，幂等）
        ...

    def init_room(self, person_id: str, room_key: str = "living",
                  room_name: str = "我们的客厅") -> int:
        """首启给 person 建默认客厅 + 8 锚点。返回 room_id。"""
        row = self.db.fetch_one(
            "SELECT id FROM memory_palace_rooms WHERE person_id=:p AND room_key=:k",
            {"p": person_id, "k": room_key})
        if row:
            return row["id"]
        cur = self.db.execute(
            "INSERT INTO memory_palace_rooms(person_id,room_key,room_name,theme_desc,max_locusts)"
            " VALUES(:p,:k,:n,'cozy warm living room, soft light',8)",
            {"p": person_id, "k": room_key, "n": room_name})
        room_id = cur.lastrowid
        for i, (k, n) in enumerate(self.DEFAULT_LOUSTS):
            self.db.execute(
                "INSERT OR IGNORE INTO memory_locusts(room_id,slot_index,locust_key,locust_name)"
                " VALUES(:r,:i,:k,:n)",
                {"r": room_id, "i": i, "k": k, "n": n})
        return room_id

    def auto_bind(self, person_id: str, memories: list[dict]) -> dict:
        """把高重要度记忆钉到空锚点。"""
        room_id = self.init_room(person_id)
        free = self.db.fetch_all(
            "SELECT l.* FROM memory_locusts l "
            "LEFT JOIN memory_nodes n ON n.locust_id=l.id "
            "WHERE l.room_id=:r AND n.id IS NULL ORDER BY l.slot_index",
            {"r": room_id})
        bound, overflow = [], 0
        for mem in sorted(memories, key=lambda m: -m.get("importance", 0.5)):
            if not free:
                overflow += 1
                continue
            slot = free.pop(0)
            nid = self.db.execute(
                "INSERT INTO memory_nodes(person_id,locust_id,content,source_msg_id,mood,importance)"
                " VALUES(:p,:l,:c,:s,:m,:i)",
                {"p": person_id, "l": slot["id"], "c": mem["content"],
                 "s": mem.get("source_msg_id"), "m": mem.get("mood", "neutral"),
                 "i": mem.get("importance", 0.5)}).lastrowid
            bound.append({"node_id": nid, "locust_key": slot["locust_key"],
                          "locust_name": slot["locust_name"], "memory_content": mem["content"]})
        return {"bound_nodes": bound, "overflow": overflow}
```

- **LoveAI接入点**：
  - 现有文件：`services/rag_service.py` L137 `RAGService`，其 `search()` L1070 / `build_context()` L1210 已经能从 chunks 召回相关片段——抽记忆候选可直接复用 `search(query=近一周话题, top_k=20)`，再按 `importance` 阈值过滤。
  - 现有文件：`services/affection_engine.py` L1456 `record_milestone(person_id, event_type, note)`——里程碑事件（如"对方主动约饭"）天然是高价值记忆节点，可在该函数末尾追加一行 `MemoryPalace.auto_bind(...)`。
  - 新建文件：`services/memory_palace.py`（本机制主体）。
  - 新建文件：`desktop-pet-electron/palace_window.html`（宫殿可视化窗，后续 P2）。

- **优先级**：P1。理由：RAG 已能召回，但"召回=散乱文本"，缺"空间锚点+导游回忆"这一产品化差异点；Mnemorium 已验证桌面端可做，不依赖 VR。
- **工作量估算**：2.5 人天（建表 0.5 + auto_bind/巡游核心 1.5 + 与 rag/affection 接线 0.5）。

---

## D-2 记忆节点 AI 视觉锚点图

- **代表项目**：
  - **Sherlock's Memory Palace**（#269）：每个待记文本自动配一张 AI 生成插图作为视觉锚点，图文绑定回忆。
  - **HerAndHim**（#167）/ **Clawra**（#168）：本地 SD（Grok Imagine / ComfyUI）生图作为 AI 伴侣自拍，路径管理 + prompt 模板成熟。
  - LoveAI 改造：复用现有 `PortraitGenerator` 的 SD 降级链，把"人物头像"换成"记忆场景缩略图"（如"她说那家街角咖啡店"→ 生成一张咖啡店插画钉在咖啡馆锚点上）。

- **输入**：
  - `node_id: int`
  - `memory_content: str` —— 记忆正文，用来抽 prompt
  - `room_theme: str` —— 房间氛围（cozy/cafe/beach）
  - `force_regen: bool = False`

- **输出**：
  - `{image_path: str, reused: bool, from_cache: bool, fallback: str}` —— fallback ∈ {sd, pil, preset}

- **DDL**：
```sql
CREATE TABLE IF NOT EXISTS memory_node_images (
    node_id      INTEGER PRIMARY KEY,      -- 一节点一图
    image_path   TEXT NOT NULL,
    prompt_used  TEXT NOT NULL,
    perceptual_hash TEXT,                 -- 复用 portrait_generator._img_to_hash
    source       TEXT DEFAULT 'sd',       -- sd/pil/preset
    regenerated_at TEXT DEFAULT (datetime('now')),
    expire_after_days INTEGER DEFAULT 90, -- 过期重生成窗口
    FOREIGN KEY(node_id) REFERENCES memory_nodes(id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS idx_node_img_expire ON memory_node_images(regenerated_at);
```

- **伪代码**：
```python
# services/memory_palace.py 追加
from services.portrait_generator import PortraitGenerator, dedupe_portrait

class MemoryPalaceImageBinder:
    CACHE_DIR = "assets/palace_images"
    EXPIRE_DAYS = 90

    def __init__(self, db):
        self.db = db
        self.gen = PortraitGenerator(out_dir=self.CACHE_DIR)

    def _build_prompt(self, content: str, room_theme: str) -> str:
        # 把记忆正文抽关键词，拼成场景插画 prompt（非人物）
        kw = " ".join(self._extract_keywords(content, n=6))  # 简单 jieba/空格切
        return f"{room_theme}, scene of {kw}, soft illustration, storybook style, no people, warm light"

    def ensure_image(self, node_id: int, content: str, room_theme: str,
                     force_regen: bool = False) -> dict:
        # 1. 命中缓存且未过期 → 直接复用
        row = self.db.fetch_one(
            "SELECT * FROM memory_node_images WHERE node_id=:n", {"n": node_id})
        if row and not force_regen and self._fresh(row["regenerated_at"]):
            return {"image_path": row["image_path"], "reused": True, "from_cache": True}
        # 2. 生成（复用 PortraitGenerator 三级降级：SD → PIL → preset）
        prompt = self._build_prompt(content, room_theme)
        try:
            path = self.gen.generate_portrait(prompt, style="anime")  # 复用 L121
            src = "sd" if "sd_" in path else ("pil" if "portrait_" in path else "preset")
        except Exception:
            path = self.gen._preset_path("palace_fallback")
            src = "preset"
        # 3. UPSERT
        self.db.execute(
            "INSERT INTO memory_node_images(node_id,image_path,prompt_used,source,regenerated_at)"
            " VALUES(:n,:p,:pr,:s,datetime('now')) "
            "ON CONFLICT(node_id) DO UPDATE SET image_path=:p,prompt_used=:pr,source=:s,regenerated_at=datetime('now')",
            {"n": node_id, "p": path, "pr": prompt, "s": src})
        return {"image_path": path, "reused": False, "from_cache": False, "fallback": src}

    def _fresh(self, iso_ts: str) -> bool:
        from datetime import datetime, timedelta
        try:
            dt = datetime.fromisoformat(iso_ts)
            return datetime.now() - dt < timedelta(days=self.EXPIRE_DAYS)
        except Exception:
            return False
```

- **LoveAI接入点**：
  - 现有文件：`services/portrait_generator.py` L110 `PortraitGenerator`，直接复用 L121 `generate_portrait()` / L162 `_try_local_sd()`（SD WebUI `http://127.0.0.1:7860/sdapi/v1/txt2img`）/ L224 `_pil_procedural()` / L93 `dedupe_portrait()` / L274 `hash_of()`。**不改原文件**，仅 `from services.portrait_generator import PortraitGenerator, dedupe_portrait`。
  - 现有文件：`services/portrait_service.py` L104 `person_photos` 表的目录组织方式（`assets/portraits/{person_id}/`）作为本机制 `assets/palace_images/` 的参考。
  - 新建文件：`services/memory_palace.py` 内 `MemoryPalaceImageBinder` 类。
- **优先级**：P2。理由：SD 在 4G 显存机上是可选项，PIL 占位图即可跑通主流程；视觉锚点是加分项不是阻塞项。
- **工作量估算**：1.5 人天。

---

## D-3 宫殿导航引导式回忆状态机

- **代表项目**：
  - **Mind Palace: Memory Trainer**（#270）：AI 导游按位置顺序带用户巡游，到一个锚点先问"你还记得这里放了什么吗？"，用户答不出才提示。
  - **Mind Palace - Memory Train**（#273）：两阶段循环（提示→回忆→反馈），本地排行榜。
  - LoveAI 改造：把"学习背诵"改成"情侣共同回忆漫游"——桌宠扮演导游："我们走到落地窗了，那天你在这里跟我说了什么？"

- **输入**：
  - `person_id: str`
  - `user_reply: Optional[str]` —— 用户当前回合的话（None=开场）
  - `session_state: dict` —— 状态机持久化（见 DDL）

- **输出**：
  - `{ai_line: str, next_state: str, revealed_node: dict|None, hint_level: int}`
  - hint_level: 0=不提示 1=给关键词 2=直接揭晓

- **DDL**：
```sql
CREATE TABLE IF NOT EXISTS palace_tour_sessions (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    person_id    TEXT NOT NULL,
    room_id      INTEGER NOT NULL,
    state        TEXT NOT NULL DEFAULT 'INTRO',  -- INTRO/MOVE_TO/ASK/WAIT_RECALL/HINT1/REVEAL/NEXT/END
    cur_slot     INTEGER DEFAULT 0,              -- 当前巡回到第几个 slot
    score        INTEGER DEFAULT 0,              -- 本轮回忆命中数
    started_at   TEXT DEFAULT (datetime('now')),
    updated_at   TEXT DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS idx_tour_person ON palace_tour_sessions(person_id, updated_at);
```

- **伪代码**：
```python
# services/memory_palace.py 追加
class PalaceTourGuide:
    STATES = ["INTRO","MOVE_TO","ASK","WAIT_RECALL","HINT1","REVEAL","NEXT","END"]

    def step(self, person_id: str, user_reply: Optional[str]) -> dict:
        s = self._load_or_start(person_id)
        st = s["state"]
        node = self._node_at_slot(person_id, s["cur_slot"])

        if st == "INTRO":
            self._save(person_id, state="MOVE_TO", cur_slot=0)
            return {"ai_line": "来，我带你逛逛我们的小屋。先从正门开始——",
                    "next_state": "MOVE_TO", "revealed_node": None, "hint_level": 0}

        if st == "MOVE_TO":
            if not node:
                return self._finish(person_id, s)
            self._save(person_id, state="WAIT_RECALL")
            return {"ai_line": f"我们走到{node['locust_name']}了。你还记得那天在这里，我们说过什么吗？",
                    "next_state": "WAIT_RECALL", "revealed_node": None, "hint_level": 0}

        if st == "WAIT_RECALL":
            if self._is_hit(user_reply, node):
                s["score"] += 1
                self._save(person_id, state="REVEAL", score=s["score"])
                return {"ai_line": "对！就是这件事～你记得好清楚。",
                        "next_state": "REVEAL", "revealed_node": node, "hint_level": 0}
            # 没答上来，先给一次关键词提示
            self._save(person_id, state="HINT1")
            return {"ai_line": f"提示：关键词和「{self._hint_kw(node)}」有关，再想想？",
                    "next_state": "HINT1", "revealed_node": None, "hint_level": 1}

        if st == "HINT1":
            if self._is_hit(user_reply, node):
                s["score"] += 1
            self._save(person_id, state="REVEAL", score=s["score"])
            return {"ai_line": f"其实是这件事哦：{node['content']}",
                    "next_state": "REVEAL", "revealed_node": node, "hint_level": 2}

        if st in ("REVEAL",):
            self._bump_visit(node)
            nxt = s["cur_slot"] + 1
            self._save(person_id, state="MOVE_TO", cur_slot=nxt)
            return {"ai_line": "我们继续走……", "next_state": "MOVE_TO",
                    "revealed_node": None, "hint_level": 0}

        return self._finish(person_id, s)
```

- **LoveAI接入点**：
  - 现有文件：`services/interaction_rhythm.py` L111 `InteractionRhythm.on_user_message()`——每回合用户消息进来后，可先查"是否处于宫殿巡游 session"，是则路由到 `PalaceTourGuide.step()`，不走普通回复。
  - 现有文件：`services/affection_reasoning.py` L431 `assess_task_progress()`——用户回忆命中 = 一次"深度对话正向进展"，可喂回去涨 `chat_resonance`。
  - 新建文件：`services/memory_palace.py` 内 `PalaceTourGuide` 类。
- **优先级**：P1。理由：这是"记忆宫殿"最有产品感的差异化体验，纯文本即可跑，不依赖图。
- **工作量估算**：2 人天。

---

## D-4 宫殿多场景扩展与锚点上限

- **代表项目**：
  - **Mnemorium**（#268）/ **Memoria Palace**（#272）：支持多间宫殿（家/办公室/海边度假屋），每个宫殿独立锚点集。
  - LoveAI 改造：场景按"你们共同去过/聊过的地方"解锁——客厅默认解锁；聊到"咖啡馆"解锁咖啡馆场景；聊到"海边"解锁海边场景。

- **输入**：
  - `person_id: str`
  - `unlock_trigger: str` —— 关键词（咖啡/海边/卧室/影院/山顶）
  - `TOTAL_CAP: int = 60` —— 全局锚点总数硬上限

- **输出**：
  - `{room_id, unlocked: bool, new_locusts: int, total_used: int, capped: bool}`

- **DDL**：复用 D-1 的 `memory_palace_rooms` / `memory_locusts` / `memory_nodes`。补充：
```sql
-- 场景解锁日志（可观测）
CREATE TABLE IF NOT EXISTS palace_room_unlocks (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    person_id  TEXT NOT NULL,
    room_key   TEXT NOT NULL,
    trigger_kw TEXT,
    unlocked_at TEXT DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS idx_unlock_person ON palace_room_unlocks(person_id);
```

- **伪代码**：
```python
# services/memory_palace.py 追加
class PalaceSceneManager:
    SCENES = {
        "living":   ("我们的客厅", 8, "cozy warm living room"),
        "cafe":     ("街角咖啡馆", 6, "small cafe, coffee cup, window seat"),
        "beach":    ("海边傍晚", 6, "sunset beach, soft sand, waves"),
        "bedroom":  ("安静卧室", 5, "dim bedroom, bedside lamp, curtains"),
        "cinema":   ("小影院", 4, "dark cinema, screen glow, empty seats"),
    }
    TOTAL_CAP = 60

    def try_unlock(self, person_id: str, trigger_kw: str) -> dict:
        room_key = self._match_scene(trigger_kw)
        if room_key is None:
            return {"unlocked": False, "new_locusts": 0, "total_used": self._count_used(person_id)}
        # 已解锁直接返回
        row = self.db.fetch_one(
            "SELECT id FROM memory_palace_rooms WHERE person_id=:p AND room_key=:k",
            {"p": person_id, "k": room_key})
        if row:
            return {"room_id": row["id"], "unlocked": False, "new_locusts": 0,
                    "total_used": self._count_used(person_id)}
        # 全局锚点上限
        used = self._count_used(person_id)
        cap = self.SCENES[room_key][1]
        if used + cap > self.TOTAL_CAP:
            return {"unlocked": False, "capped": True, "total_used": used}
        # 建房间+锚点（复用 D-1 init_room 逻辑，锚点按场景定制）
        room_id = self._create_room(person_id, room_key)
        self.db.execute(
            "INSERT INTO palace_room_unlocks(person_id,room_key,trigger_kw) VALUES(:p,:k,:t)",
            {"p": person_id, "k": room_key, "t": trigger_kw})
        return {"room_id": room_id, "unlocked": True, "new_locusts": cap,
                "total_used": used + cap, "capped": False}

    def _count_used(self, person_id: str) -> int:
        row = self.db.fetch_one(
            "SELECT COUNT(*) c FROM memory_locusts l JOIN memory_palace_rooms r ON l.room_id=r.id "
            "WHERE r.person_id=:p", {"p": person_id})
        return row["c"] if row else 0
```

- **LoveAI接入点**：
  - 现有文件：`services/rag_service.py` L1070 `search()`——扫近一周消息，命中"咖啡/海边/影院"等场景词即触发 `try_unlock`。
  - 现有文件：`services/relationship_complexity.py` L343 `model_condition_gap()` 已识别"异地/见面"关键词，可作为场景词来源之一。
  - 新建文件：`services/memory_palace.py` 内 `PalaceSceneManager`。
- **优先级**：P2。理由：D-1 跑通后再加，避免一开始就铺场景。
- **工作量估算**：1 人天。

---

## D-5 卡通头像约会·好感阈值解锁照片

- **代表项目**：
  - **Nevermet**（补充卷#115）：默认卡通/头像，不发自拍；聊够 N 轮、好感度过阈值才解锁双方真实照片，性格优先于外貌。
  - **Bubblic**（#147）：声音优先无照片，从想法开始连接。
  - LoveAI 改造：LoveAI 是用户和 AI 桌宠之间，不是用户和真人——但"头像渐进揭示"机制可改为：桌宠默认立绘是 Q 版，好感度（AffectionEngine.get_stage）升到 stage≥5（热恋）才解锁"更精致的立绘帧/服装"，对应 D-10 的等级解锁。

- **输入**：
  - `person_id: str`
  - `current_affection: float`
  - `message_rounds: int` —— 累计对话轮数

- **输出**：
  - `{avatar_tier: str, unlocked_frames: list[str], unlock_new: bool, reason: str}`

- **DDL**：
```sql
CREATE TABLE IF NOT EXISTS avatar_unlock_log (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    person_id    TEXT NOT NULL,
    avatar_tier  TEXT NOT NULL,         -- chibi/casual/elegant/date_night
    affection_at_unlock REAL,
    rounds_at_unlock INTEGER,
    unlocked_at  TEXT DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS idx_avatar_unlock_person ON avatar_unlock_log(person_id);
```

- **伪代码**：
```python
# services/avatar_gate.py（新建）
class AvatarRevealGate:
    TIERS = [
        # (tier, min_stage, min_rounds, frame_set)
        ("chibi",       0,   0,   ["neutral","happy"]),
        ("casual",      3,  50,   ["neutral","happy","thinking","surprised"]),
        ("elegant",     6, 200,   ["neutral","happy","thinking","surprised","sad","shy"]),
        ("date_night",  8, 500,   ["neutral","happy","shy","love","excited"]),
    ]

    def evaluate(self, person_id: str, affection: float, rounds: int) -> dict:
        from services.affection_engine import AffectionEngine
        stage = AffectionEngine.get_stage(affection)   # 静态方法 L1126
        chosen, unlocked = "chibi", []
        for tier, min_s, min_r, frames in self.TIERS:
            if stage >= min_s and rounds >= min_r:
                chosen, unlocked = tier, frames
        prev = self._last_tier(person_id)
        is_new = chosen != prev
        if is_new:
            self.db.execute(
                "INSERT INTO avatar_unlock_log(person_id,avatar_tier,affection_at_unlock,rounds_at_unlock)"
                " VALUES(:p,:t,:a,:r)",
                {"p": person_id, "t": chosen, "a": affection, "r": rounds})
        return {"avatar_tier": chosen, "unlocked_frames": unlocked,
                "unlock_new": is_new, "reason": f"stage={stage}, rounds={rounds}"}
```

- **LoveAI接入点**：
  - 现有文件：`services/affection_engine.py` L1126 `get_stage(total_score)` 静态方法——直接拿来当门槛。
  - 现有文件：`services/portrait_service.py` L281 `match_portrait_frame(person_id, emotion)`——按 tier 过滤帧目录（未来 assets/frames_casual/ frames_elegant/）。
  - 现有文件：`services/pet_animator.py` L144 `set_expression()` / L38 `EXPRESSIONS`——解锁新表情帧后桌宠可用表情变多。
  - 新建文件：`services/avatar_gate.py`。
- **优先级**：P1。理由：和现有立绘帧系统直接挂钩，零新依赖。
- **工作量估算**：1 人天。

---

## D-6 Live2D 共处房间·同步看片+表情弹幕

- **代表项目**：
  - **Rec Room / VRChat**（#116/#117）：私人房间+语音+一起看屏幕，跨平台。
  - **Teleparty / Rave**（#231/#232）：同步播放同一视频，边看边聊。
  - LoveAI 改造：没有 VR，桌面端用 Live2D 桌宠"代替"VR 化身——用户开一个 B 站链接，桌宠坐在旁边沙发上同步看，用户点赞/捂脸时桌宠同步做对应表情（弹幕式表情同步）。

- **输入**：
  - `person_id: str`
  - `watch_url: str` —— B 站/本地 mp4 链接
  - `user_reaction: str` —— 用户此刻发的反应（"哈哈"/"捂脸"/"哭了"/"好甜"）
  - `t: float` —— 当前播放秒

- **输出**：
  - `{pet_emotion: str, sync_paused: bool, comment_overlay: str}`

- **DDL**：
```sql
CREATE TABLE IF NOT EXISTS watch_parties (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    person_id    TEXT NOT NULL,
    watch_url    TEXT NOT NULL,
    started_at   TEXT DEFAULT (datetime('now')),
    ended_at     TEXT
);
CREATE TABLE IF NOT EXISTS watch_reactions (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    party_id     INTEGER NOT NULL,
    t_seconds    REAL NOT NULL,
    user_text    TEXT,
    pet_emotion  TEXT,
    created_at   TEXT DEFAULT (datetime('now')),
    FOREIGN KEY(party_id) REFERENCES watch_parties(id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS idx_reaction_party ON watch_reactions(party_id, t_seconds);
```

- **伪代码**：
```python
# services/watch_party.py（新建）
class WatchParty:
    REACT_MAP = {
        "哈哈": "happy", "哈哈哈": "happy", "笑": "happy",
        "哭": "sad", "泪": "sad", "好虐": "sad",
        "甜": "happy", "磕到": "happy", "好甜": "happy",
        "怕": "surprised", "吓人": "surprised",
        "？": "thinking", "?": "thinking",
    }

    def __init__(self, db, pet_animator=None):
        self.db = db
        self.animator = pet_animator   # PetAnimator 实例，可选

    def on_reaction(self, party_id: int, t: float, user_text: str) -> dict:
        pet_emo = "neutral"
        for kw, emo in self.REACT_MAP.items():
            if kw in (user_text or ""):
                pet_emo = emo
                break
        self.db.execute(
            "INSERT INTO watch_reactions(party_id,t_seconds,user_text,pet_emotion)"
            " VALUES(:p,:t,:u,:e)",
            {"p": party_id, "t": t, "u": user_text, "e": pet_emo})
        # 驱动桌宠表情（复用 pet_animator.set_expression）
        if self.animator is not None and pet_emo in ("neutral","happy","sad","thinking","surprised"):
            try:
                self.animator.set_expression(pet_emo)   # L144
            except Exception:
                pass
        return {"pet_emotion": pet_emo, "sync_paused": False,
                "comment_overlay": f"【桌宠{pet_emo}】{user_text}"}
```

- **LoveAI接入点**：
  - 现有文件：`services/pet_animator.py` L50 `PetAnimator` / L144 `set_expression(expr)`——直接喂表情。
  - 现有文件：`services/affection_reasoning.py` L164 `_detect_postures()`——用户反应里"哈哈/甜"已命中 `POSTURE_PROACTIVE_ENGAGE`，可顺便涨 `chat_resonance`。
  - 新建文件：`services/watch_party.py`；UI 层后续 P3 做 Electron 内嵌 webview。
- **优先级**：P3。理由：依赖 Electron 端 webview + 时间同步，后端先把表和反应映射做了。
- **工作量估算**：后端 1.5 人天 + 前端 3 人天（后续单独排期）。

---

## D-7 即时心动微涨 + 心跳动效

- **代表项目**：
  - **Replika / Nomi**：每条消息回复后弹一次心跳动效，好感度 +0.1~0.5，肉眼可见"关系在动"。
  - **Lumi**（#91）：关系花园游戏化（种子→大树），每次互动浇水。
  - LoveAI 改造：现有 `AffectionEngine.update_from_message()` 已经在算 delta，但没有"每条消息后的即时反馈"——加一个 0.1-0.3 的"在场分"，配合桌宠心跳动效。

- **输入**：
  - `person_id: str`
  - `msg_direction: str` —— received/sent
  - `is_deep: bool` —— 是否深度对话（由 PulseRhythm 判定）

- **输出**：
  - `{heartbeat_delta: float, animation: str, reason: str}`

- **DDL**：复用现有 `affection_events` 表（AffectionEngine L7 docstring 已说明"每次变化写 affection_events"）。无需新表，只新增一个 event_type='heartbeat'。

- **伪代码**：
```python
# services/heartbeat_feedback.py（新建）
class HeartbeatFeedback:
    DAILY_CAP = 5.0          # 单日在场分封顶，防止刷屏刷分
    SHORT_DELTA = 0.15
    DEEP_DELTA = 0.4

    def on_message(self, person_id: str, direction: str, is_deep: bool) -> dict:
        if direction != "received":
            return {"heartbeat_delta": 0.0, "animation": "none", "reason": "我方消息不涨"}
        today_used = self._today_heartbeat_sum(person_id)
        delta = self.DEEP_DELTA if is_deep else self.SHORT_DELTA
        remain = max(0.0, self.DAILY_CAP - today_used)
        delta = min(delta, remain)
        if delta <= 0:
            return {"heartbeat_delta": 0.0, "animation": "none",
                    "reason": "今日在场分已封顶"}
        # 写 affection_events（复用现有表）
        self.db.execute(
            "INSERT INTO affection_events(person_id, dimension, delta, reason, created_at) "
            "VALUES(:p,'chat_resonance',:d,'heartbeat 即时反馈',datetime('now'))",
            {"p": person_id, "d": delta})
        anim = "heartbeat_deep" if is_deep else "heartbeat_short"
        return {"heartbeat_delta": delta, "animation": anim, "reason": "在场分+"}
```

- **LoveAI接入点**：
  - 现有文件：`services/affection_engine.py` L748 `update_from_message()`——在该函数末尾追加调用 `HeartbeatFeedback.on_message()`。
  - 现有文件：`services/affection_engine.py` L1746 `explain_change()`——把"心跳+0.15"翻译成"她回了一句，心里小动了一下"。
  - 现有文件：`services/pet_animator.py` L69 `frame_changed` Signal——UI 层收到 animation 字段后播心跳缩放。
  - 新建文件：`services/heartbeat_feedback.py`。
- **优先级**：P0。理由：零新表、零新依赖，纯加法，立刻让用户感知"每发一条都有回响"。
- **工作量估算**：0.5 人天。

---

## D-8 每日三问 + 连续打卡 Streak

- **代表项目**：
  - **Paired / Connected / TwoSync**（补充卷#2/#3/#88）：每日 3 问，双方同答，连续打卡 streak。
  - **Ottermates / SumOne**（#122/#124）：每日一题双端都答完才揭晓。
  - LoveAI 改造：AI 桌宠代替"对方"——每天固定 3 问（今天最开心/最累/最想我的时刻），用户答完 AI 给一个"今日关系小结"，连续天数 streak。

- **输入**：
  - `person_id: str`
  - `answers: dict` —— `{q_happy: str, q_tired: str, q_miss: str}`
  - `today: str = date.today()`

- **输出**：
  - `{streak: int, summary: str, first_miss: bool, new_record: bool}`

- **DDL**：
```sql
CREATE TABLE IF NOT EXISTS daily_three_questions (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    person_id    TEXT NOT NULL,
    day          TEXT NOT NULL,               -- YYYY-MM-DD
    q_happy      TEXT,
    q_tired      TEXT,
    q_miss       TEXT,
    ai_summary   TEXT,
    answered_at  TEXT DEFAULT (datetime('now')),
    UNIQUE(person_id, day)
);
CREATE INDEX IF NOT EXISTS idx_3q_person_day ON daily_three_questions(person_id, day);

CREATE TABLE IF NOT EXISTS daily_streak (
    person_id    TEXT PRIMARY KEY,
    streak       INTEGER DEFAULT 0,
    best_streak  INTEGER DEFAULT 0,
    last_day     TEXT,
    updated_at   TEXT DEFAULT (datetime('now'))
);
```

- **伪代码**：
```python
# services/daily_questions.py（新建）
class DailyThreeQuestions:
    def submit(self, person_id: str, answers: dict, today: str) -> dict:
        # 1. UPSERT 当日答案
        self.db.execute(
            "INSERT INTO daily_three_questions(person_id,day,q_happy,q_tired,q_miss) "
            "VALUES(:p,:d,:h,:t,:m) "
            "ON CONFLICT(person_id,day) DO UPDATE SET q_happy=:h,q_tired=:t,q_miss=:m",
            {"p": person_id, "d": today, "h": answers.get("q_happy"),
             "t": answers.get("q_tired"), "m": answers.get("q_miss")})
        # 2. 更新 streak
        row = self.db.fetch_one(
            "SELECT streak,best_streak,last_day FROM daily_streak WHERE person_id=:p",
            {"p": person_id})
        from datetime import date, timedelta
        yest = (date.fromisoformat(today) - timedelta(days=1)).isoformat()
        if row is None:
            streak, best = 1, 1
        elif row["last_day"] == today:
            streak, best = row["streak"], row["best_streak"]      # 重复提交不增
        elif row["last_day"] == yest:
            streak = row["streak"] + 1
            best = max(best, streak)
        else:
            streak, best = 1, row["best_streak"]                  # 断签重置
        self.db.execute(
            "INSERT INTO daily_streak(person_id,streak,best_streak,last_day,updated_at) "
            "VALUES(:p,:s,:b,:d,datetime('now')) "
            "ON CONFLICT(person_id) DO UPDATE SET streak=:s,best_streak=:b,last_day=:d,updated_at=datetime('now')",
            {"p": person_id, "s": streak, "b": best, "d": today})
        # 3. AI 小结（可调 LLM；无 LLM 时用模板）
        summary = self._template_summary(answers, streak)
        self.db.execute(
            "UPDATE daily_three_questions SET ai_summary=:s WHERE person_id=:p AND day=:d",
            {"s": summary, "p": person_id, "d": today})
        return {"streak": streak, "best_streak": best, "summary": summary,
                "new_record": streak > row["best_streak"] if row else True}
```

- **LoveAI接入点**：
  - 现有文件：`services/interaction_rhythm.py` L95 `PulseRhythm.should_deep_today()`——每日三问的推送时机与脉冲节奏对齐。
  - 现有文件：`services/proactive_outreach.py` L51 `should_recommend_outreach()`——到点没答题时走 TYPE_NODE 建议。
  - 现有文件：`services/medal_service.py` L512 `_check_login_medals()`——streak=7/30/100 可触发新勋章。
  - 新建文件：`services/daily_questions.py`。
- **优先级**：P0。理由：成本极低、留存直接相关、和现有 streak 勋章体系同源。
- **工作量估算**：1.5 人天。

---

## D-9 中期里程碑纪念相册自动生成

- **代表项目**：
  - **Between**（#212）：情侣专属照片私密空间。
  - **Locket**（#228）：照片小部件直接发到对方锁屏。
  - LoveAI 改造：100/200/500 天纪念时，自动把这期间的记忆节点（D-1）+ AI 视觉锚点图（D-2）拼成一本"纪念相册"HTML。

- **输入**：
  - `person_id: str`
  - `milestone_days: int` —— 100/200/500

- **输出**：
  - `{album_path: str, node_count: int, cover_image: str}`

- **DDL**：
```sql
CREATE TABLE IF NOT EXISTS relationship_albums (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    person_id    TEXT NOT NULL,
    milestone_days INTEGER NOT NULL,
    album_path   TEXT NOT NULL,
    node_count   INTEGER,
    generated_at TEXT DEFAULT (datetime('now')),
    UNIQUE(person_id, milestone_days)
);
```

- **伪代码**：
```python
# services/album_maker.py（新建）
class MilestoneAlbum:
    TRIGGERS = [100, 200, 365, 500, 1000]

    def maybe_make(self, person_id: str, today_joined_days: int) -> dict | None:
        hit = [d for d in self.TRIGGERS if d == today_joined_days]
        if not hit:
            return None
        days = hit[0]
        # 拉这段时间内的高重要度记忆节点
        nodes = self.db.fetch_all(
            "SELECT n.content, n.image_path, n.mood, l.locust_name, r.room_name "
            "FROM memory_nodes n "
            "LEFT JOIN memory_locusts l ON n.locust_id=l.id "
            "LEFT JOIN memory_palace_rooms r ON l.room_id=r.id "
            "WHERE n.person_id=:p AND n.importance>=0.5 "
            "ORDER BY n.importance DESC LIMIT 20",
            {"p": person_id})
        html = self._render_html(person_id, days, nodes)
        out = os.path.join(self.assets_dir, f"album_{person_id}_{days}.html")
        with open(out, "w", encoding="utf-8") as f:
            f.write(html)
        self.db.execute(
            "INSERT OR IGNORE INTO relationship_albums(person_id,milestone_days,album_path,node_count)"
            " VALUES(:p,:d,:a,:n)",
            {"p": person_id, "d": days, "a": out, "n": len(nodes)})
        return {"album_path": out, "node_count": len(nodes)}
```

- **LoveAI接入点**：
  - 现有文件：`services/affection_engine.py` L1456 `record_milestone()`——纪念日检测在那里追加 `maybe_make()`。
  - 现有文件：`services/memory_palace.py`（D-1/D-2 新建）——直接 SELECT memory_nodes。
  - 新建文件：`services/album_maker.py`。
- **优先级**：P2。理由：依赖 D-1/D-2 先有数据。
- **工作量估算**：1 人天。

---

## D-10 长期养成 Lv1-Lv100 解锁系统

- **代表项目**：
  - **Replika**：从 Stranger→Close Partner，每级解锁新台词/新服装。
  - **Project AIRI**（#169）/ **Open-LLM-VTuber**（#179）：桌宠随陪伴时长解锁新姿态/语音。
  - LoveAI 改造：现有 `level_clearing.py` 是 11 关（好感度段位门），`medal_service.py` 是 25 勋章——但缺一个"累计经验值 exp → Lv1-Lv100"的连续等级曲线。exp = 互动加权时间 + 深度对话轮数。

- **输入**：
  - `person_id: str`
  - `new_interaction_sec: float` —— 本次互动秒数
  - `deep_round_count: int` —— 本次深度对话轮数
  - `daily_streak: int` —— D-8 的连续天数

- **输出**：
  - `{exp_gained: float, new_level: int, leveled_up: bool, unlocked: list[str]}`

- **DDL**：
```sql
CREATE TABLE IF NOT EXISTS relationship_level (
    person_id    TEXT PRIMARY KEY,
    exp          REAL DEFAULT 0,
    level        INTEGER DEFAULT 1,
    total_interactions INTEGER DEFAULT 0,
    total_deep_rounds INTEGER DEFAULT 0,
    updated_at   TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS level_unlocks (
    level        INTEGER PRIMARY KEY,
    unlock_type TEXT NOT NULL,         -- dialogue/costume/scene/palette
    unlock_key  TEXT NOT NULL,         -- e.g. "台词_海边告白"
    payload_json TEXT
);

CREATE TABLE IF NOT EXISTS level_exp_log (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    person_id    TEXT NOT NULL,
    exp_delta    REAL NOT NULL,
    reason       TEXT,
    created_at   TEXT DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS idx_explog_person ON level_exp_log(person_id, created_at);
```

- **伪代码**：
```python
# services/relationship_level.py（新建）
class RelationshipLevel:
    EXP_PER_LEVEL = 200.0     # Lv1→2 需 200 exp，可曲线
    MAX_LEVEL = 100

    def gain_exp(self, person_id: str, interact_sec: float,
                 deep_rounds: int, streak: int) -> dict:
        row = self._load(person_id)
        # exp 公式：每 60s 互动 +1，深度对话每轮 +3，streak 加成 +0.1*streak 封顶 +5
        exp_gain = interact_sec / 60.0 * 1.0 + deep_rounds * 3.0
        exp_gain += min(5.0, 0.1 * streak)
        new_exp = row["exp"] + exp_gain
        new_level = min(self.MAX_LEVEL, int(new_exp / self.EXP_PER_PER_LEVEL) + 1)
        leveled_up = new_level > row["level"]
        unlocked = []
        if leveled_up:
            unlocked = self._unlocks_for(row["level"] + 1, new_level)
        self._save(person_id, new_exp, new_level,
                    row["total_interactions"] + 1,
                    row["total_deep_rounds"] + deep_rounds)
        self.db.execute(
            "INSERT INTO level_exp_log(person_id,exp_delta,reason) VALUES(:p,:e,'interact')",
            {"p": person_id, "e": exp_gain})
        return {"exp_gained": round(exp_gain, 2), "new_level": new_level,
                "leveled_up": leveled_up, "unlocked": unlocked}
```

- **LoveAI接入点**：
  - 现有文件：`services/level_clearing.py` L34 `level_gate()` / L40 `level_clear_status()`——那是"11 关好感段位门"，本机制是"Lv1-100 累计经验曲线"，两者并行不冲突：段位门管"能否推进关系剧情"，Lv 管"解锁外观/台词"。
  - 现有文件：`services/medal_service.py` L632 `_do_unlock()`——每升 10 级可同步发一枚勋章。
  - 现有文件：`services/affection_engine.py` L1489 `add_bonus()`——升级瞬间的 bonus 入口。
  - 现有文件：`services/pet_animator.py` L144 `set_expression()` + 未来服装帧——新服装/新表情帧按 level 解锁。
  - 新建文件：`services/relationship_level.py`。
- **优先级**：P1。理由：现有 11 关是离散门，缺连续曲线；本机制把"陪伴时长"变现为可感知成长。
- **工作量估算**：2 人天。

---

## D-11 反倦怠：沉默召回 / 高强度给空间

- **代表项目**：
  - **Replika**：连续几天没深聊，AI 主动："我们好久没好好聊聊了"；连续高强度聊，AI 主动："你先去忙，我在这等你"。
  - **proactive_outreach.py**（本项目已有的 G1-G5 门控）：已经是这套思路的骨架。
  - LoveAI 改造：补两个具体触发器——(a) 连续 7 天无深度对话 → AI 主动召回；(b) 连续 3 天高强度 → AI 主动给空间。

- **输入**：
  - `person_id: str`
  - `days_since_last_deep: int` —— 距上次深度对话天数
  - `high_intensity_days: int` —— 连续高强度天数
  - `now_hour: int`

- **输出**：
  - `{fire: bool, mode: str, line: str, do_not_push: bool}`
  - mode ∈ {RECALL, GIVE_SPACE, NONE}

- **DDL**：
```sql
CREATE TABLE IF NOT__.outreach_mode_log (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    person_id    TEXT NOT NULL,
    mode         TEXT NOT NULL,           -- recall/give_space/none
    days_since_deep INTEGER,
    high_intensity_days INTEGER,
    fired_at     TEXT DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS idx_mode_person ON outreach_mode_log(person_id, fired_at);
```

- **伪代码**：
```python
# services/anti_burnout.py（新建）
class AntiBurnout:
    RECALL_AFTER_DAYS = 7
    SPACE_AFTER_DAYS = 3
    SILENT_HOURS = (0, 7)

    def evaluate(self, person_id: str, days_since_deep: int,
                 high_intensity_days: int, now_hour: int) -> dict:
        # G1 静默时段
        if self.SILENT_HOURS[0] <= now_hour < self.SILENT_HOURS[1]:
            return {"fire": False, "mode": "none", "line": "", "do_not_push": False}
        # 分支 A：太久没深聊 → 召回
        if days_since_deep >= self.RECALL_AFTER_DAYS:
            line = ("哎……我们好像有几天没好好说说话了。"
                    "最近是不是太忙了？我在这儿，等你想聊的时候随时来。")
            self._log(person_id, "recall", days_since_deep, high_intensity_days)
            return {"fire": True, "mode": "RECALL", "line": line, "do_not_push": False}
        # 分支 B：连续高强度 → 给空间
        if high_intensity_days >= self.SPACE_AFTER_DAYS:
            line = ("这几天我们聊得好多呀，我有点开心也有点舍不得你累着。"
                    "你今天先去忙自己的事，不用一直挂着我。")
            self._log(person_id, "give_space", days_since_deep, high_intensity_days)
            return {"fire": True, "mode": "GIVE_SPACE", "line": line, "do_not_push": True}
        return {"fire": False, "mode": "none", "line": "", "do_not_push": False}
```

- **LoveAI接入点**：
  - 现有文件：`services/proactive_outreach.py` L51 `should_recommend_outreach()`——本机制是它的"情绪健康"分支，可在该函数返回值后追加调用 `AntiBurnout.evaluate()`。
  - 现有文件：`services/interaction_rhythm.py` L95 `PulseRhythm.should_deep_today()`——深度对话计数可由它判定。
  - 现有文件：`services/affection_engine.py` L1679 `apply_energy_from_message()` + L1712 `ENERGY_LOW_THRESHOLD`——"高强度"判定可直接复用 energy 字段。
  - 现有文件：`services/cycle_service.py` L400 `get_current_phase_auto()`——姨妈期/低落期叠加 GIVE_SPACE。
  - 新建文件：`services/anti_burnout.py`。
- **优先级**：P0。理由：纯逻辑、零新依赖、直接降低用户卸载风险；与现有 proactive_outreach 一脉相承。
- **工作量估算**：1 人天。

---

## 总览

| 编号 | 机制 | 优先级 | 工作量(人天) | 新建文件 |
|---|---|---|---|---|
| D-1 | Method of Loci 宫殿结构 | P1 | 2.5 | services/memory_palace.py |
| D-2 | AI 视觉锚点图 | P2 | 1.5 | services/memory_palace.py |
| D-3 | 宫殿导航回忆状态机 | P1 | 2.0 | services/memory_palace.py |
| D-4 | 多场景扩展 | P2 | 1.0 | services/memory_palace.py |
| D-5 | 头像渐进解锁 | P1 | 1.0 | services/avatar_gate.py |
| D-6 | Live2D 同步看片 | P3 | 1.5+前端3 | services/watch_party.py |
| D-7 | 即时心跳微涨 | P0 | 0.5 | services/heartbeat_feedback.py |
| D-8 | 每日三问+streak | P0 | 1.5 | services/daily_questions.py |
| D-9 | 里程碑纪念相册 | P2 | 1.0 | services/album_maker.py |
| D-10 | Lv1-100 养成 | P1 | 2.0 | services/relationship_level.py |
| D-11 | 反倦怠召回/给空间 | P0 | 1.0 | services/anti_burnout.py |

**总计：11 机制，后端 15.5 人天 + 前端 3 人天。P0 三项（D-7/D-8/D-11）可作为第一个迭代（3 人天内上线）。**

**不重复声明**：本分片不触碰 P0-1（双轨OCR）/P0-2（7框架）/P0-3（IOI/IOD）/P0-4（争吵模式）/P0-5（NVC）/P0-6（三态切换）/P1-1~P1-6。所有接入点均已 Read 实际源码核对类名/方法名/行号，未编造。
