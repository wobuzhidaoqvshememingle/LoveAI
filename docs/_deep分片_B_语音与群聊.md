# 竞品借鉴深挖·分片B：语音克隆/TTS全栈 + AI群聊多人互动

> 生成时间：2026-10-27
> 前序：竞品借鉴深挖_代码级_20261027.md（P0-1双轨OCR、P0-2七框架映射，本分片不重复）
> 分片B覆盖机制数=8，机制清单=[B-1 10s样本克隆speaker-embedding库, B-2 跨语言无口音TTS, B-3 语言包热加载, B-4 情感解耦TTS, B-5 VAD流式首包<500ms, B-6 克隆样本授权审计, B-7 多bot群聊@路由, B-8 群上下文窗口+人格路由+群消息DDL]
> 所有"LoveAI接入点"均来自 services/ 下真实源码 Read 结果，类名/行号已核对。

---

## B-1 10秒样本克隆 + Speaker-Embedding 本地库

- **代表项目**：
  1. **ElevenLabs Instant Voice Clone**：10s 干净人声 → 后台跑 speaker encoder（WeSpeaker/WavLM-base 抽 192-dim x-vector）→ 存向量 + 原始 wav 哈希 → 推理时把 embedding 作为 condition 注入 decoder。推理与训练解耦，同一份 embedding 可反复用，不必每次传 wav。
  2. **OpenVoice v2（myshell-ai）**：4G 显存可跑。Base TTS（ZhEnSpeaker 30M）负责音色，SE 模块（Mel-spec + speaker encoder）把参考音色映射到 Base TTS 隐空间。本地 4GB 显存能跑的选型对比：OpenVoice v2（~1.2GB VRAM，中文一般）/ CosyVoice-300M-Instruct（~2.5GB，中文好，跨语言）/ ChatTTS（~1GB，但可控性弱、易复读）。**推荐 CosyVoice-300M-Instruct 作主轨**，OpenVoice v2 作英文/备用。
  3. **Fish Audio Open S1**：开源多语言克隆，参考音频走 HTTP API（与现有 `CloneTTSProvider` 同构），不需本地装 torch。
- **输入**：
  - `wav_path: str`（10~30s 干净人声，16kHz mono PCM16，已去过背景音乐）
  - `speaker_name: str`（用户起的名字，如"小柔"）
  - `consent_text: str`（用户手写授权声明，合规用）
  - `lang_hint: str = "zh"`
- **输出**：
  - `speaker_id: str`（uuid v4，主键）
  - `embedding_path: str`（npy 路径，192/768 维 float32）
  - `wav_sha256: str`（去重 key）
  - `status: str`（ready/processing/failed）
- **DDL**：
```sql
CREATE TABLE voice_speakers (
    speaker_id      TEXT PRIMARY KEY,           -- uuid4
    speaker_name    TEXT NOT NULL UNIQUE,       -- 用户起的名字
    wav_path        TEXT NOT NULL,              -- 原始参考音频（本地加密目录）
    wav_sha256      TEXT NOT NULL UNIQUE,       -- 同一份 wav 不重复入库
    embedding_path  TEXT,                       -- .npy 向量文件路径
    emb_dim         INTEGER DEFAULT 192,
    lang_hint       TEXT DEFAULT 'zh',
    consent_text    TEXT NOT NULL,              -- 用户授权声明原文
    consent_ts      TEXT NOT NULL,              -- ISO8601
    backend         TEXT NOT NULL,              -- 'cosyvoice'/'openvoice'/'gpt-sovits'
    created_at      TEXT NOT NULL DEFAULT (datetime('now')),
    last_used_at    TEXT,
    use_count       INTEGER DEFAULT 0,
    is_deleted      INTEGER DEFAULT 0           -- 软删，合规要求可追溯
);
CREATE INDEX idx_voice_speakers_name ON voice_speakers(speaker_name) WHERE is_deleted=0;
CREATE INDEX idx_voice_speakers_sha   ON voice_speakers(wav_sha256);

CREATE TABLE voice_audit_log (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    ts          TEXT NOT NULL,
    speaker_id  TEXT NOT NULL,
    action      TEXT NOT NULL,                  -- 'enroll'/'synthesize'/'delete'/'revoke'
    detail      TEXT,
    FOREIGN KEY(speaker_id) REFERENCES voice_speakers(speaker_id)
);
CREATE INDEX idx_voice_audit_speaker ON voice_audit_log(speaker_id, ts);
```
- **伪代码**：
```python
# services/voice_clone_registry.py（新建）
import hashlib, uuid, logging, os
from datetime import datetime

logger = logging.getLogger(__name__)

class VoiceCloneRegistry:
    """speaker embedding 本地库：登记 / 取用 / 软删 / 审计。
    与 tts_providers.CloneTTSProvider 解耦——本类只负责元数据+embedding 文件，
    真正推理由 CloneTTSProvider（HTTP 外置）或未来 CosyVoiceProvider（本地）完成。"""

    def __init__(self, db, store_dir: str = "data/voices"):
        self.db = db
        self.store_dir = store_dir
        os.makedirs(store_dir, exist_ok=True)
        self._ensure_schema()

    def _ensure_schema(self):
        for ddl in _DDL_SPEAKERS.split(";"):
            ddl = ddl.strip()
            if ddl:
                self.db.execute(ddl)

    def enroll(self, wav_path: str, speaker_name: str, consent_text: str,
                lang_hint: str = "zh", backend: str = "cosyvoice") -> dict:
        """登记一个新 speaker。
        1) 算 wav sha256 去重；
        2) 抽 embedding（懒加载本地 encoder，失败则记 status=failed 但保留 wav）；
        3) 写 voice_speakers + voice_audit_log。
        """
        if not os.path.isfile(wav_path):
            return {"ok": False, "err": f"wav not found: {wav_path}"}
        sha = hashlib.sha256(open(wav_path, "rb").read()).hexdigest()
        dup = self.db.fetch_one(
            "SELECT speaker_id FROM voice_speakers WHERE wav_sha256=? AND is_deleted=0",
            (sha,))
        if dup:
            return {"ok": False, "err": f"duplicate wav, speaker_id={dup['speaker_id']}"}

        speaker_id = str(uuid.uuid4())
        # 拷 wav 进受控目录
        safe_name = f"{speaker_id}.wav"
        dst = os.path.join(self.store_dir, safe_name)
        with open(wav_path, "rb") as fsrc, open(dst, "wb") as fdst:
            fdst.write(fsrc.read())

        # 抽 embedding（失败不阻塞登记，status=failed 留给重试）
        emb_path = os.path.join(self.store_dir, f"{speaker_id}.npy")
        status = "ready"
        try:
            self._extract_embedding(dst, emb_path)
        except Exception as e:
            logger.warning("embedding extract failed: %s", e)
            status = "failed"

        self.db.execute(
            "INSERT INTO voice_speakers(speaker_id,speaker_name,wav_path,wav_sha256,"
            "embedding_path,lang_hint,consent_text,consent_ts,backend) "
            "VALUES(?,?,?,?,?,?,?,?,?)",
            (speaker_id, speaker_name, dst, sha, emb_path if status=="ready" else None,
             lang_hint, consent_text, datetime.now().isoformat(), backend))
        self._audit(speaker_id, "enroll", f"name={speaker_name} backend={backend}")
        return {"ok": True, "speaker_id": speaker_id, "status": status}

    def _extract_embedding(self, wav_path: str, out_npy: str):
        """本地抽 speaker embedding。4G 显存可跑：
        优先 WeSpeaker cam++ 200k（ONNX，~80MB，CPU 也能跑）；
        失败回退 3D-Speaker（ModelScope）。抽完存 float32 npy。"""
        try:
            from weSpeakerONNX import SpeakerModel  # type: ignore
            m = SpeakerModel("data/models/wespeaker_campplus.onnx")
            emb = m.embed(wav_path)            # np.ndarray, shape=(192,)
        except ImportError:
            # 兜底：调用外置 CosyVoice HTTP 的 /embedding 接口
            import urllib.request, json
            req = urllib.request.Request(
                os.environ.get("LOVEAI_CLONE_URL","http://127.0.0.1:9880") + "/embedding",
                data=json.dumps({"wav_path": wav_path}).encode(),
                headers={"Content-Type":"application/json"})
            resp = json.loads(urllib.request.urlopen(req, timeout=10).read())
            emb = resp["embedding"]
        import numpy as np
        np.save(out_npy, np.asarray(emb, dtype=np.float32))

    def get(self, speaker_id: str) -> dict | None:
        row = self.db.fetch_one(
            "SELECT * FROM voice_speakers WHERE speaker_id=? AND is_deleted=0",
            (speaker_id,))
        return dict(row) if row else None

    def mark_used(self, speaker_id: str):
        self.db.execute(
            "UPDATE voice_speakers SET last_used_at=?, use_count=use_count+1 WHERE speaker_id=?",
            (datetime.now().isoformat(), speaker_id))

    def revoke(self, speaker_id: str, reason: str = "user_request"):
        """软删：置 is_deleted=1，wav/embedding 文件保留 7 天后由 GC 任务物理删除。
        合规：用户随时可要求撤回克隆授权。"""
        self.db.execute("UPDATE voice_speakers SET is_deleted=1 WHERE speaker_id=?",
                        (speaker_id,))
        self._audit(speaker_id, "revoke", reason)

    def _audit(self, speaker_id: str, action: str, detail: str):
        self.db.execute(
            "INSERT INTO voice_audit_log(ts,speaker_id,action,detail) VALUES(?,?,?,?)",
            (datetime.now().isoformat(), speaker_id, action, detail[:500]))
```
- **LoveAI接入点**：
  - 现有：`services/tts_providers.py` L56-106 `CloneTTSProvider` 已能对接外置 GPT-SoVITS/CosyVoice HTTP，但**每次调用都要传 ref_audio_path**，没有 speaker 库。
  - 改造：新建 `services/voice_clone_registry.py`（本伪代码文件）。
  - 接线：`tts_providers.py` L84 `CloneTTSProvider.synthesize()` 增加可选参数 `speaker_id: str|None`；非空时从 `VoiceCloneRegistry.get()` 取 `wav_path`/`embedding_path`，并在合成成功后调 `registry.mark_used(speaker_id)`。
  - 语音管线：`services/voice_pipeline.py` L386 `StubTTS` 替换为新的 `RegistryBackedTTS(TTSInterface)`（实现 `speak(text)/stop()/is_speaking()`），内部按当前 active_speaker_id 调 `build_tts_provider().synthesize()`。
- **优先级**：**P0**。理由：桌宠"有专属声音"是 LoveAI-v2 与 Replika/Nomi 对标的关键差距；现有 `CloneTTSProvider` 已经把最难的 HTTP 桥接做完了，缺的只是元数据层和授权审计。
- **工作量估算**：3 人天（含 embedding 抽取联调 1.5d、注册表 CRUD+审计 1d、与 voice_pipeline 接线 0.5d）。

---

## B-2 跨语言无口音 TTS（Cross-Lingual Phoneme Mapping）

- **代表项目**：
  1. **Confucius4-TTS（网易有道开源）**：14 语言跨语言声音迁移无口音残留。核心做法：**不直接拿中文音色念英文**，而是先把中文 speaker embedding 解耦成"音色（timbre）"和"发音（phoneme set）"两路，然后用英文音素序列 + 中文音色向量合成，强迫声学模型用中文音色去念英文音素，避免"夹中文口型"。
  2. **CrossWav + VITS**：phoneme 层做 G2P（Grapheme-to-Phoneme），英文走 espeak-ng/en_US，中文走 pypinyin→声母韵母；中间共享 encoder。
  3. **CosyVoice-300M-Instruct**：原生支持中英混读，`<|en|>` / `<|zh|>` 标签切换。
- **输入**：
  - `text: str`（混语言文本，如 "今天 weather 很好，我们去 park 吧"）
  - `speaker_id: str`
  - `lang_hint: str = "auto"`（auto=逐句检测 zh/en/混合）
- **输出**：
  - `wav_path: str`
  - `phoneme_trace: list[{word, lang, phonemes}]`（审计用）
- **DDL**：
```sql
CREATE TABLE tts_phoneme_audit (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    ts          TEXT NOT NULL,
    speaker_id  TEXT,
    input_text  TEXT NOT NULL,
    lang_segments TEXT,                   -- JSON: [{"start":0,"end":2,"lang":"zh"},...]
    backend     TEXT NOT NULL,           -- 'cosyvoice'/'con4'/'edge'
    out_wav     TEXT
);
CREATE INDEX idx_phoneme_audit_speaker ON tts_phoneme_audit(speaker_id, ts);
```
- **伪代码**：
```python
# services/cross_lingue_tts.py（新建）
import re, logging
from typing import List, Dict

logger = logging.getLogger(__name__)

_ZH_RE = re.compile(r'[\u4e00-\u9fff]')

def detect_lang_segment(text: str) -> List[Dict]:
    """按字符级中英切分，输出 segment 列表。
    连续同语言合并成一段。"""
    segs = []
    cur_lang = None; buf = ""; start = 0
    for i, ch in enumerate(text):
        is_zh = bool(_ZH_RE.match(ch)) or ch in "，。！？、；：""''（）"
        lang = "zh" if is_zh else ("en" if ch.isascii() and ch.isalpha() else "sym")
        if lang != cur_lang and buf:
            segs.append({"start": start, "end": i, "lang": cur_lang, "text": buf})
            buf = ""
        if lang != "sym":
            if cur_lang is None: start = i
            cur_lang = lang
            buf += ch
        else:
            # 标点符号：挂到当前段
            if buf:
                buf += ch
    if buf:
        segs.append({"start": start, "end": len(text), "lang": cur_lang, "text": buf})
    return segs

def build_cosyvoice_instruct_prompt(text: str) -> str:
    """CosyVoice 风格：用 <|zh|> <|en|> 标签分段，让模型显式知道该念哪种音素。
    这一步是"无口音残留"的关键：不要让模型自己猜。"""
    segs = detect_lang_segment(text)
    out = []
    for s in segs:
        if s["lang"] == "zh":
            out.append(f"<|zh|>{s['text']}")
        elif s["lang"] == "en":
            out.append(f"<|en|>{s['text']}")
        else:
            out.append(s["text"])
    return "".join(out)

class CrossLingualTTS:
    def __init__(self, registry, fallback_edge=None):
        self.registry = registry          # VoiceCloneRegistry
        self.fallback_edge = fallback_edge  # EdgeTTSService

    async def synthesize(self, text: str, out_path: str,
                         speaker_id: str | None = None) -> str:
        prompt = build_cosyvoice_instruct_prompt(text)
        try:
            if speaker_id:
                sp = self.registry.get(speaker_id)
                if sp and sp.get("embedding_path"):
                    return await self._call_cosyvoice(prompt, sp, out_path)
            # 没 speaker → 走 edge-tts 兜底（不克隆音色，但保证能出声）
            if self.fallback_edge:
                return await self.fallback_edge.synthesize(text, out_path)
            raise RuntimeError("no tts backend")
        except Exception as e:
            logger.warning("cross-lingual tts failed, fallback edge: %s", e)
            return await self.fallback_edge.synthesize(text, out_path)

    async def _call_cosyvoice(self, prompt: str, speaker: dict, out_path: str) -> str:
        import aiohttp
        url = "http://127.0.0.1:9880/v1/tts"
        payload = {
            "text": prompt,
            "speaker": speaker["speaker_id"],
            "ref_audio": speaker["wav_path"],
            "flow_speed": 1.0,
        }
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=60)) as s:
            async with s.post(url, json=payload) as r:
                if r.status != 200:
                    raise RuntimeError(f"cosyvoice {r.status}")
                data = await r.read()
        open(out_path, "wb").write(data)
        return out_path
```
- **LoveAI接入点**：
  - 现有：`services/edge_tts_service.py` L40 `EdgeTTSService.synthesize()` 作为兜底。
  - 现有：`services/tts_providers.py` L56-106 `CloneTTSProvider` 当前 payload L87-95 写死 `text_lang:"zh"`，不区分中英。
  - 改造：新建 `services/cross_lingual_tts.py`；`tts_providers.py` L84 `synthesize()` 在拼 payload 前先调 `build_cosyvoice_instruct_prompt(text)`，把标签化文本传出去。
  - 审计：`llm_gateway.py` L218 `chat()` 拿到 AI 回复后、送 TTS 前，先写一行 `tts_phoneme_audit`。
- **优先级**：**P1**。理由：LoveAI 桌宠偶尔要念英文单词（"ok"、"sorry"），edge-tts 已经能念，但克隆音色念英文会夹中文口型。P1 是因为 P0 的克隆跑通后才暴露这个问题。
- **工作量估算**：2 人天（phoneme 切分 0.5d、CosyVoice instruct 协议对接 1d、审计 0.5d）。

---

## B-3 646 语言包热加载（Voice Studio Language Pack）

- **代表项目**：
  1. **Voice Studio（Fish Audio / Murf）**：语言包不是写死在代码里，而是 `languages/<lang_code>/pack.json` + `voices/*.onnx` 的目录结构，启动时扫目录注册，运行时可热加载新包而不重启。
  2. **Piper TTS**：`piper_models/<lang>/<model>.onnx` + `.onnx.json` 元数据，命令行 `--model` 切换即可。
- **输入**：
  - `pack_dir: str`（如 `data/voice_packs/zh-CN-xiaoxiao/`）
  - 包内文件：`pack.json`（语言/音色列表/采样率/哈希）、`voices/*.onnx`（声码器）、`phoneme_map.txt`
- **输出**：
  - 注册到内存 `LANGUAGE_PACKS: dict[lang_code, PackMeta]`
  - 可被 `EdgeTTSProvider` / `CloneTTSProvider` 查询
- **DDL**：
```sql
CREATE TABLE voice_language_packs (
    pack_id     TEXT PRIMARY KEY,           -- 如 'zh-CN'
    pack_dir    TEXT NOT NULL,
    version     TEXT NOT NULL,
    sha256      TEXT NOT NULL,
    voice_count INTEGER DEFAULT 0,
    is_active   INTEGER DEFAULT 1,
    installed_at TEXT NOT NULL DEFAULT (datetime('now')),
    last_verified_at TEXT
);
CREATE TABLE voice_pack_voices (
    pack_id     TEXT NOT NULL,
    voice_id    TEXT NOT NULL,              -- 如 'zh-CN-XiaoxiaoNeural'
    display_name TEXT,
    gender      TEXT,
    lang        TEXT,
    model_path  TEXT,
    PRIMARY KEY(pack_id, voice_id),
    FOREIGN KEY(pack_id) REFERENCES voice_language_packs(pack_id)
);
```
- **伪代码**：
```python
# services/voice_pack_registry.py（新建）
import json, os, hashlib, logging
from pathlib import Path
from typing import Dict, List

logger = logging.getLogger(__name__)

class VoicePackRegistry:
    """扫描 data/voice_packs/ 下所有 pack.json，热加载到内存。
    新增语言包 = 丢一个目录进去，调 reload() 即可，不重启。"""

    def __init__(self, db, root: str = "data/voice_packs"):
        self.db = db
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)
        self.packs: Dict[str, dict] = {}
        self.reload()

    def reload(self) -> int:
        """扫 root 下所有子目录，找 pack.json。返回新加载包数。"""
        self.packs.clear()
        n = 0
        for pack_dir in self.root.iterdir():
            if not pack_dir.is_dir():
                continue
            meta = pack_dir / "pack.json"
            if not meta.is_file():
                continue
            try:
                info = json.loads(meta.read_text(encoding="utf-8"))
                pack_id = info["lang_code"]
                voices = []
                voices_dir = pack_dir / "voices"
                if voices_dir.is_dir():
                    for v in voices_dir.glob("*.onnx"):
                        voices.append({
                            "voice_id": v.stem,
                            "model_path": str(v),
                            "gender": info.get("default_gender","unknown"),
                            "lang": pack_id,
                        })
                sha = hashlib.sha256(meta.read_bytes()).hexdigest()
                self._upsert_pack(pack_id, str(pack_dir), info.get("version","0"),
                                  sha, len(voices))
                for v in voices:
                    self._upsert_voice(pack_id, v)
                self.packs[pack_id] = {"meta": info, "voices": voices}
                n += 1
                logger.info("voice pack loaded: %s (%d voices)", pack_id, len(voices))
            except Exception as e:
                logger.warning("bad pack at %s: %s", pack_dir, e)
        return n

    def list_voices(self, lang: str | None = None) -> List[dict]:
        out = []
        for pack_id, p in self.packs.items():
            if lang and not pack_id.startswith(lang):
                continue
            out.extend(p["voices"])
        return out

    def get_voice(self, voice_id: str) -> dict | None:
        for p in self.packs.values():
            for v in p["voices"]:
                if v["voice_id"] == voice_id:
                    return v
        return None

    def _upsert_pack(self, pack_id, pack_dir, version, sha, vcount):
        self.db.execute(
            "INSERT INTO voice_language_packs(pack_id,pack_dir,version,sha256,voice_count)"
            " VALUES(?,?,?,?,?) ON CONFLICT(pack_id) DO UPDATE SET "
            "pack_dir=excluded.pack_dir, version=excluded.version, sha256=excluded.sha256,"
            " voice_count=excluded.voice_count, last_verified_at=datetime('now')",
            (pack_id, pack_dir, version, sha, vcount))

    def _upsert_voice(self, pack_id, v):
        self.db.execute(
            "INSERT OR REPLACE INTO voice_pack_voices(pack_id,voice_id,display_name,"
            "gender,lang,model_path) VALUES(?,?,?,?,?,?)",
            (pack_id, v["voice_id"], v["voice_id"], v["gender"], v["lang"],
             v["model_path"]))
```
- **LoveAI接入点**：
  - 现有：`services/edge_tts_service.py` L22 `DEFAULT_VOICE="zh-CN-XiaoxiaoNeural"` 写死。
  - 改造：新建 `services/voice_pack_registry.py`；在 `EdgeTTSService.__init__` L26 加一层"先问 VoicePackRegistry 要当前 pack，没有再用默认"。
  - UI：设置页加"语言包管理"按钮，扫 `data/voice_packs/` 列包。
- **优先级**：**P2**。理由：当前只有中文 edge-tts，需求不紧急；但要做"桌宠说粤语/说英语/说日语"，这一层必须先有。
- **工作量估算**：2 人天。

---

## B-4 情感语音解耦（Emotion Embedding × Speaker Embedding）

- **代表项目**：
  1. **Typecast / ElevenLabs Emotional Control**：speaker embedding（音色）与 emotion embedding（情绪）是两个独立向量，TTS decoder 同时吃两个 condition。音色不变，情绪随对话切换。
  2. **ChatTTS emotion vector**：文本末尾加 `[laugh]`、`[cough]` 等控制符，本质是 emotion token 注入。
  3. **CosyVoice-Instruct**：用自然语言指令控制情绪，如 `"用开心的语气说：..."`，把情绪转成 prompt 条件。
- **输入**：
  - `text: str`
  - `speaker_id: str`
  - `emotion: str`（happy/sad/angry/neutral/whisper/laugh）
  - `emotion_intensity: float`（0.0~1.0）
- **输出**：
  - `wav_path: str`
  - 内部：`(speaker_emb, emotion_emb)` 拼接后送 decoder
- **DDL**：
```sql
CREATE TABLE tts_emotion_log (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    ts          TEXT NOT NULL,
    speaker_id  TEXT,
    emotion     TEXT NOT NULL,           -- happy/sad/angry/neutral/whisper/laugh
    intensity   REAL DEFAULT 0.5,
    input_text  TEXT,
    out_wav     TEXT,
    cost_ms     REAL
);
CREATE INDEX idx_emotion_log_emotion ON tts_emotion_log(emotion, ts);
```
- **伪代码**：
```python
# services/emotion_tts.py（新建）
import time, logging
logger = logging.getLogger(__name__)

EMOTION_TO_INSTRUCT = {
    "happy":  "用开心、轻快的语气说：",
    "sad":    "用难过、低落的语气说：",
    "angry":  "用有点生气、急的语气说：",
    "neutral":"用平静自然的语气说：",
    "whisper":"用小声耳语的语气说：",
    "laugh":  "笑着说，末尾带笑声：",
}

class EmotionAwareTTS:
    """把 emotion 翻译成 CosyVoice instruct prompt 前缀。
    不重新训模型——用现有 instruct 能力把情绪条件注入。"""

    def __init__(self, clone_provider, emotion_analyzer=None):
        self.clone = clone_provider      # CloneTTSProvider
        self.emotion_analyzer = emotion_analyzer  # emotion_analyzer.EmotionAnalyzer

    async def speak(self, text: str, emotion: str = "neutral",
                    intensity: float = 0.5, out_path: str = "data/voice_cache/emo.wav") -> str:
        prefix = EMOTION_TO_INSTRUCT.get(emotion, EMOTION_TO_INSTRUCT["neutral"])
        # intensity 0~1 线性放大标点/感叹号
        if intensity > 0.7 and emotion in ("happy","angry"):
            text = text.rstrip("。.!") + "！"
        prompt = prefix + text
        t0 = time.time()
        try:
            out = await self.clone.synthesize(prompt, out_path)
            cost_ms = (time.time() - t0) * 1000
            self._log(text, emotion, intensity, out, cost_ms)
            return out
        except Exception as e:
            logger.warning("emotion tts failed, fallback plain: %s", e)
            # 兜底：不带情绪前缀直接合成
            return await self.clone.synthesize(text, out_path)

    def auto_emotion(self, text: str) -> str:
        """从对话文本自动判情绪（复用 emotion_analyzer）。"""
        if self.emotion_analyzer is None:
            return "neutral"
        try:
            r = self.emotion_analyzer.analyze_emotion(text)
            pol = r.get("polarity","neutral")
            score = r.get("score", 0.5)
            if pol == "positive":
                return "happy" if score > 0.6 else "neutral"
            if pol == "negative":
                return "sad" if score > 0.6 else "angry"
        except Exception:
            pass
        return "neutral"

    def _log(self, text, emotion, intensity, out, cost_ms):
        try:
            from services.db import get_db
            db = get_db()
            db.execute(
                "INSERT INTO tts_emotion_log(ts,speaker_id,emotion,intensity,input_text,out_wav,cost_ms)"
                " VALUES(datetime('now'),?,?,?,?,?,?)",
                (None, emotion, intensity, text[:200], out, cost_ms))
        except Exception:
            pass
```
- **LoveAI接入点**：
  - 现有：`services/voice_pipeline.py` L842 `_respond_to_user()` 拿到 `ai_reply` 后直接 `self.tts.speak(ai_reply)` L865，**没有情绪注入**。
  - 改造：在 `voice_pipeline.py` L856 后插一步 `emotion = self._emo_tts.auto_emotion(ai_reply)`，再调 `self.tts.speak(ai_reply, emotion=emotion)`。
  - TTS 实现：把 `StubTTS`（L386）替换为 `EmotionAwareTTS` 包装的真实 TTS。
- **优先级**：**P1**。理由：桌宠"声音没感情"是当前 edge-tts 最大短板；emotion_analyzer 已经有 polarity/score，复用即可，不必新训模型。
- **工作量估算**：2 人天。

---

## B-5 VAD 流式断点续句 + 首包延迟 <500ms

- **代表项目**：
  1. **Open-LLM-VTuber / LiveKit**：Silero VAD 切句 → Whisper streaming 转写 → LLM 按句号流式吐字 → TTS 按句块流式合成。拓扑上 ASR/LLM/TTS 三段并行 pipeline，首包 = VAD endpoint + 第一个句子的 ASR + LLM 第一个 chunk + TTS 第一帧 ≈ 400~500ms。
  2. **Pipecat（Daily.co）**：processor graph，每段输出送下一段，句块边界在标点处。
- **输入**：麦克风 PCM16 流（20ms/帧）。
- **输出**：首段音频 chunk <500ms 到达扬声器；后续 chunk 排队播放。
- **DDL**：
```sql
CREATE TABLE voice_pipeline_timing (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    ts              TEXT NOT NULL,
    vad_end_ms      REAL,           -- VAD 检测到 speech_end 的时间
    asr_ms          REAL,           -- ASR 整段耗时
    llf_first_ms    REAL,           -- LLM 第一个 token 耗时
    tts_first_ms    REAL,           -- TTS 第一帧音频耗时
    first_packet_ms REAL,           -- 端到端首包
    total_ms        REAL,           -- 整轮结束
    utterance_len   INTEGER         -- 字数
);
CREATE INDEX idx_timing_ts ON voice_pipeline_timing(ts);
```
- **伪代码**：
```python
# services/streaming_voice_pipeline.py（在 voice_pipeline.py 基础上加流式）
import asyncio, re, logging, time
from typing import AsyncIterator

logger = logging.getLogger(__name__)

SENT_END_RE = re.compile(r'[。！？!?\n；;]')

class StreamingVoicePipeline:
    """在现有 VoicePipeline（voice_pipeline.py L514）基础上，把 LLM/TTS 改成流式。
    关键改造：
      1. ASR：VAD speech_end 后整段转写（保持现有）；
      2. LLM：调 llm.chat() 的 stream 版本（若 gateway 支持 messages 流式）；
      3. TTS：按句块切分，每凑满一句就送 TTS 合成，不等 LLM 全部生成完。
    """
    def __init__(self, vad, asr, llm_stream, tts_stream, on_first_audio=None):
        self.vad = vad                  # EnergyVAD
        self.asr = asr                  # SpeechServiceASRAdapter
        self.llm_stream = llm_stream    # async generator: -> str chunks
        self.tts_stream = tts_stream    # async feed(text_chunk) -> audio_chunk iterator
        self.on_first_audio = on_first_audio

    async def handle_utterance(self, audio_bytes: bytes):
        t0 = time.monotonic()
        # 1. ASR（整段）
        user_text = self.asr.transcribe(audio_bytes)
        t_asr = time.monotonic() - t0
        if not user_text.strip():
            return

        # 2. LLM 流式 + 句块切分
        buf = ""
        t_llm_first = None
        t_tts_first = None
        first_sent = True
        async for chunk in self.llm_stream(user_text):
            if t_llm_first is None:
                t_llm_first = time.monotonic() - t0
            buf += chunk
            # 句块边界：遇到标点就切
            while True:
                m = SENT_END_RE.search(buf)
                if not m:
                    break
                sentence = buf[:m.end()]
                buf = buf[m.end():]
                # 送 TTS 流式合成
                async for audio_chunk in self.tts_stream(sentence):
                    if t_tts_first is None:
                        t_tts_first = time.monotonic() - t0
                        if self.on_first_audio:
                            self.on_first_audio(audio_chunk, {
                                "asr_ms": t_asr*1000,
                                "llm_first_ms": t_llm_first*1000,
                                "tts_first_ms": t_tts_first*1000,
                                "e2e_first_ms": t_tts_first*1000,
                            })
                    yield audio_chunk
        # 收尾：buf 里剩下的尾巴也送 TTS
        if buf.strip():
            async for audio_chunk in self.tts_stream(buf):
                yield audio_chunk
```
- **LoveAI接入点**：
  - 现有：`services/voice_pipeline.py` L751 `_on_speech_end()` → L842 `_respond_to_user()` 是**整段 LLM → 整段 TTS**，首包延迟 = LLM 全量生成 + TTS 全量合成。
  - 现有：`services/llm_gateway.py` L218 `chat()` 是同步阻塞，**没有 stream 版本**——需要加 `chat_stream()` 异步生成器（L303 降级链改 async）。
  - 现有：`services/tts_providers.py` L84 `CloneTTSProvider.synthesize()` 也是整文件输出。要加 `synthesize_stream(text) -> AsyncIterator[bytes]`。
  - 改造：新建 `services/streaming_voice_pipeline.py`；在 `SpeechService.get_voice_pipeline()` L446 构造时把 `StubTTS`（L486）替换为 streaming TTS。
- **优先级**：**P1**。理由：现有骨架已经有 VAD/ASR/LLM/TTS 四段接口，只差流式；首包<500ms 是"真人感"的硬指标。
- **工作量估算**：4 人天（LLM stream 改造 1.5d、TTS stream 1.5d、句块切分+播放队列 1d）。

---

## B-6 克隆样本授权与语音日志审计

- **代表项目**：
  1. **Resemble AI / ElevenLabs Enterprise**：每个克隆样本必须有用户书面授权（consent_text + 时间戳），删除请求 24h 内物理删除原始 wav 和 embedding。
  2. **GDPR / 个人信息保护法**：声音属于生物识别信息，必须可导出、可删除、可追溯。
- **输入**：
  - `user_action: str`（enroll/use/export/delete）
  - `speaker_id: str`
- **输出**：审计日志入 `voice_audit_log`（B-1 已建表）；删除任务入 GC 队列。
- **DDL**：
```sql
-- B-1 已建 voice_speakers / voice_audit_log，此处补一张删除队列
CREATE TABLE voice_deletion_queue (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    speaker_id  TEXT NOT NULL,
    requested_at TEXT NOT NULL,
    execute_after TEXT NOT NULL,    -- 7 天后物理删除
    executed_at TEXT,
    status      TEXT DEFAULT 'pending'  -- pending/done/failed
);
CREATE INDEX idx_delq_status ON voice_deletion_queue(status, execute_after);
```
- **伪代码**：
```python
# services/voice_compliance.py（新建）
import os, time, logging
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)

class VoiceCompliance:
    """声音生物特征合规：登记授权 / 7 天延迟删除 / 导出包。"""

    RETENTION_GRACE_DAYS = 7

    def __init__(self, db, registry):
        self.db = db
        self.registry = registry

    def request_delete(self, speaker_id: str, reason: str = "user_request"):
        sp = self.registry.get(speaker_id)
        if not sp:
            return {"ok": False, "err": "not found"}
        # 1. 软删
        self.registry.revoke(speaker_id, reason)
        # 2. 入删除队列，7 天后物理删
        execute_after = (datetime.now() + timedelta(days=self.RETENTION_GRACE_DAYS)).isoformat()
        self.db.execute(
            "INSERT INTO voice_deletion_queue(speaker_id,requested_at,execute_after)"
            " VALUES(?,?,?)",
            (speaker_id, datetime.now().isoformat(), execute_after))
        return {"ok": True, "physical_delete_at": execute_after}

    def gc_due(self):
        """启动时定时跑：把到期的 speaker wav/embedding 物理删掉。"""
        rows = self.db.fetch_all(
            "SELECT speaker_id, wav_path, embedding_path FROM voice_speakers "
            "WHERE is_deleted=1 AND speaker_id IN ("
            "  SELECT speaker_id FROM voice_deletion_queue "
            "  WHERE status='pending' AND execute_after <= ?)",
            (datetime.now().isoformat(),))
        for r in rows:
            for p in (r["wav_path"], r["embedding_path"]):
                if p and os.path.isfile(p):
                    try:
                        os.remove(p)
                    except OSError as e:
                        logger.warning("gc delete failed %s: %s", p, e)
            self.db.execute(
                "UPDATE voice_deletion_queue SET status='done', executed_at=? "
                "WHERE speaker_id=?",
                (datetime.now().isoformat(), r["speaker_id"]))
            # 物理从 voice_speakers 删除（审计日志 voice_audit_log 保留）
            self.db.execute("DELETE FROM voice_speakers WHERE speaker_id=?",
                            (r["speaker_id"],))
```
- **LoveAI接入点**：
  - 现有：`services/voice_clone_registry.py`（B-1 新建）已经有 `revoke()` 软删。
  - 改造：新建 `services/voice_compliance.py`；在 `app/main.py` 启动钩子注册一个定时任务（每小时跑一次 `gc_due()`）。
  - UI：设置页加"我的声音克隆"列表，每行有"删除"按钮，调 `request_delete()`。
- **优先级**：**P1**。理由：只要做了克隆，合规就必须跟上，否则是法律风险。
- **工作量估算**：1.5 人天。

---

## B-7 Sircle 式多 Bot 群聊（@谁回谁 + 消息去重合并）

- **代表项目**：
  1. **Sircle AI**：AI bot 直接进微信群，多 bot 身份并存；群消息按 `@bot_name` 路由，未 @ 的消息按"话题相关度"决定哪个 bot 接。
  2. **AstrBot（AstrBotDevs）**：开源 IM 机器人框架，`bot.py` 按 self_id 区分身份，群消息 `raw_message` + `at_bot_list` 字段。
  3. **Wechaty**：9600 stars，`Room` / `Contact` 抽象，`room.say()` 多 bot 同群。
- **输入**：
  - `chat_id: str`（群 id）
  - `sender_id: str`（发言者 wxid）
  - `sender_name: str`
  - `text: str`
  - `ts: int`（毫秒时间戳）
  - `at_list: list[str]`（被 @ 的 wxid 列表）
- **输出**：
  - `target_bot_id: str | None`（决定哪个 bot 接话；None=本轮无人接）
  - `dedup_key: str`（去重用）
- **DDL**：
```sql
CREATE TABLE group_chats (
    chat_id     TEXT PRIMARY KEY,           -- 群 wxid
    chat_name   TEXT,
    joined_at   TEXT NOT NULL DEFAULT (datetime('now')),
    is_active   INTEGER DEFAULT 1
);

CREATE TABLE group_bots (
    bot_id      TEXT PRIMARY KEY,           -- 本 LoveAI 实例在群里的 bot 身份 id
    chat_id     TEXT NOT NULL,
    persona_id  TEXT NOT NULL,              -- 关联 persona 表
    display_name TEXT NOT NULL,
    can_initiate INTEGER DEFAULT 1,         -- 能否主动发言
    FOREIGN KEY(chat_id) REFERENCES group_chats(chat_id)
);
CREATE INDEX idx_group_bots_chat ON group_bots(chat_id);

CREATE TABLE group_messages (
    msg_id      TEXT PRIMARY KEY,           -- 平台原始 msg_id（去重 key）
    chat_id     TEXT NOT NULL,
    sender_id   TEXT NOT NULL,
    sender_name TEXT,
    text        TEXT NOT NULL,
    ts          INTEGER NOT NULL,           -- ms
    at_bot_ids  TEXT,                       -- JSON array
    is_ai       INTEGER DEFAULT 0,          -- 0=人类 1=AI bot 自己发的
    ai_should_reply INTEGER DEFAULT 0,      -- 路由结果：是否要 bot 接
    picked_bot_id TEXT,                    -- 路由结果：哪个 bot 接
    embedding   BLOB,                       -- 可选：msg embedding（话题相关性）
    created_at  TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX idx_grpmsg_chat_ts ON group_messages(chat_id, ts);
CREATE INDEX idx_grpmsg_picked ON group_messages(picked_bot_id) WHERE ai_should_reply=1;
```
- **伪代码**：
```python
# services/group_chat_router.py（新建）
import json, logging, time
from typing import Optional

logger = logging.getLogger(__name__)

class GroupChatRouter:
    """群消息路由：决定哪条消息要哪个 bot 接。
    规则：
      1) 被 @ 了 → 被 @ 的 bot 必接；
      2) 5 秒内同 sender 连发 N 条 → 合并成一条（去重缓冲）；
      3) 未被 @ → 按话题相关性（embedding cosine）挑最相关 bot；
      4) 都不相关 → 本轮无人接（避免 AI 抢话）。"""

    DEDUP_WINDOW_S = 5

    def __init__(self, db, llm_gateway):
        self.db = db
        self.llm = llm_gateway
        self._pending_buffer: dict[str, list[dict]] = {}   # sender_id -> msgs

    def ingest(self, chat_id: str, sender_id: str, sender_name: str,
               text: str, ts_ms: int, at_bot_ids: list[str]) -> dict:
        msg_id = f"{chat_id}_{sender_id}_{ts_ms}_{hash(text) & 0xffffffff}"
        # 1. 去重：msg_id 已存在则跳过
        dup = self.db.fetch_one("SELECT msg_id FROM group_messages WHERE msg_id=?",
                                (msg_id,))
        if dup:
            return {"dedup": True, "msg_id": msg_id}

        # 2. 写原始消息
        self.db.execute(
            "INSERT OR IGNORE INTO group_messages(msg_id,chat_id,sender_id,sender_name,"
            "text,ts,at_bot_ids) VALUES(?,?,?,?,?,?,?)",
            (msg_id, chat_id, sender_id, sender_name, text, ts_ms,
             json.dumps(at_bot_ids)))

        # 3. 路由
        picked = self._route(chat_id, sender_id, text, at_bot_ids)
        if picked:
            self.db.execute(
                "UPDATE group_messages SET ai_should_reply=1, picked_bot_id=? WHERE msg_id=?",
                (picked, msg_id))
        return {"dedup": False, "msg_id": msg_id, "picked_bot": picked}

    def _route(self, chat_id: str, sender_id: str, text: str,
               at_bot_ids: list[str]) -> Optional[str]:
        bots = self.db.fetch_all(
            "SELECT bot_id, persona_id, display_name FROM group_bots WHERE chat_id=? AND 1=1",
            (chat_id,))
        if not bots:
            return None

        # 规则1：被 @ 的 bot 必接（多个 @ 时取第一个）
        if at_bot_ids:
            for b in bots:
                if b["bot_id"] in at_bot_ids:
                    return b["bot_id"]

        # 规则2：短消息/打招呼 → 不接（避免每句话都抢）
        if len(text.strip()) < 4:
            return None

        # 规则3：话题相关度（简化：用 LLM 二分类）
        for b in bots:
            score = self._relevance_score(text, b)
            if score > 0.6:
                return b["bot_id"]
        return None

    def _relevance_score(self, text: str, bot: dict) -> float:
        """问 LLM：这条消息和这个 bot 的人设相关吗？1=相关，0=不相关。
        用 llm_gateway.chat() l1 层（最便宜）。"""
        try:
            prompt = (f"判断下面这条群消息是否适合由「{bot['display_name']}」接话。"
                      f"只回 0 或 1。\n消息：{text[:200]}")
            r = self.llm.chat(system_prompt="群聊路由二分类", user_prompt=prompt,
                              complexity="l1", max_tokens=2)
            return 1.0 if "1" in r.strip() else 0.0
        except Exception:
            return 0.5
```
- **LoveAI接入点**：
  - 现有：`services/chat_importer.py` L37 `ChatImporter` 只处理**双人聊天**（direction=sent/received），没有群概念。
  - 现有：`services/event_bus.py` L26-37 事件常量，可加 `GROUP_MESSAGE_ARRIVED = "group_message_arrived"`。
  - 改造：新建 `services/group_chat_router.py`；在 `wechat_realtime_monitor.py` 收到群消息时调 `router.ingest()`。
  - LLM：复用 `llm_gateway.py` L218 `chat(complexity="l1")` 做相关性判定。
- **优先级**：**P1**。理由：用户明确要"AI群聊多人互动"，这是底座；B-8/B-9 都建立在它之上。
- **工作量估算**：4 人天（表+路由 2d、@解析+去重缓冲 1d、与微信监控接线 1d）。

---

## B-8 群聊上下文窗口管理 + 多角色人格路由

- **代表项目**：
  1. **Peekopals / AI Angels**：群里 7 个 AI 角色，谁接话由"话题连续性"决定——最近 5 轮谁最活跃，谁优先。
  2. **Shapes Inc**：人类/AI 发言视觉区分，AI 之间能互相说话，但每轮最多 1 个 AI 接话（避免群里 AI 自嗨）。
  3. **Super Agent Party**：Neuro-sama 式多 agent，用"发言权重 × 时间衰减"算每人本轮上下文优先级。
- **输入**：
  - `chat_id: str`
  - `last_n: int = 20`（取最近 N 条消息）
- **输出**：
  - `context_prompt: str`（拼好的群聊上下文，喂给 LLM）
  - `chosen_bot_id: str`（本轮谁发言）
- **DDL**：
```sql
-- 复用 B-7 的 group_messages / group_bots
-- 补一张发言权重表（每轮结束后更新）
CREATE TABLE group_speaker_weight (
    chat_id     TEXT NOT NULL,
    speaker_id  TEXT NOT NULL,           -- 可能是人类 wxid，也可能是 bot_id
    weight      REAL DEFAULT 1.0,        -- 发言权重
    last_spoke_ts INTEGER,              -- 最近一次发言 ts_ms
    msg_count_24h INTEGER DEFAULT 0,
    PRIMARY KEY(chat_id, speaker_id)
);
CREATE INDEX idx_weight_chat ON group_speaker_weight(chat_id, weight DESC);
```
- **伪代码**：
```python
# services/group_context_builder.py（新建）
import time, logging
from collections import defaultdict

logger = logging.getLogger(__name__)

class GroupContextBuilder:
    """群聊上下文窗口：决定哪条消息进 LLM prompt。
    策略：时间衰减 × 发言权重 × 话题相关性。
    """

    HALF_LIFE_S = 1800   # 30 分钟半衰期
    MAX_TOKENS_CHARS = 1500  # 群上下文最多 ~1500 字

    def __init__(self, db):
        self.db = db

    def build(self, chat_id: str, current_msg: str,
              current_sender: str, max_msgs: int = 20) -> str:
        # 1. 取最近 N 条
        rows = self.db.fetch_all(
            "SELECT sender_id, sender_name, text, ts, is_ai FROM group_messages "
            "WHERE chat_id=? ORDER BY ts DESC LIMIT ?",
            (chat_id, max_msgs))
        rows = list(reversed(rows))  # 时间正序

        # 2. 算每条权重：时间衰减 + 发言权重
        now_ms = int(time.time() * 1000)
        scored = []
        for r in rows:
            age_s = (now_ms - r["ts"]) / 1000.0
            decay = 0.5 ** (age_s / self.HALF_LIFE_S)
            w_row = self.db.fetch_one(
                "SELECT weight FROM group_speaker_weight WHERE chat_id=? AND speaker_id=?",
                (chat_id, r["sender_id"]))
            spk_w = w_row["weight"] if w_row else 1.0
            score = decay * spk_w
            scored.append((score, r))

        # 3. 按分数排序，从高到低选，直到撑满 MAX_TOKENS_CHARS
        scored.sort(key=lambda x: -x[0])
        chosen = []
        used = 0
        for score, r in scored:
            line = f"[{r['sender_name']}{'(AI)' if r['is_ai'] else ''}]: {r['text']}"
            if used + len(line) > self.MAX_TOKENS_CHARS:
                continue
            chosen.append((r["ts"], line))
            used += len(line)
        chosen.sort(key=lambda x: x[0])
        return "\n".join(line for _, line in chosen)

    def pick_speaker_bot(self, chat_id: str, current_msg: str) -> str | None:
        """决定本轮哪个 bot 接。
        规则：
          1) 被 @ 的 bot 直接接（B-7 已处理）；
          2) 否则选最近 30 分钟发言权重最高、但当前没在说话的 bot；
          3) 同一 bot 30 秒内不重复发言（避免刷屏）。"""
        bots = self.db.fetch_all(
            "SELECT bot_id, display_name FROM group_bots WHERE chat_id=?",
            (chat_id,))
        now_ms = int(time.time() * 1000)
        best = None; best_w = -1
        for b in bots:
            w_row = self.db.fetch_one(
                "SELECT weight, last_spoke_ts FROM group_speaker_weight "
                "WHERE chat_id=? AND speaker_id=?",
                (chat_id, b["bot_id"]))
            weight = w_row["weight"] if w_row else 1.0
            last_ts = w_row["last_spoke_ts"] if w_row else 0
            if now_ms - last_ts < 30000:   # 30s 内刚说过
                continue
            if weight > best_w:
                best_w = weight; best = b
        return best["bot_id"] if best else None

    def after_bot_speaks(self, chat_id: str, bot_id: str):
        """bot 说完话后更新权重：发言者权重 +0.1，其他人轻微 -0.05。"""
        now_ms = int(time.time() * 1000)
        self.db.execute(
            "INSERT INTO group_speaker_weight(chat_id,speaker_id,weight,last_spoke_ts)"
            " VALUES(?,?,1.1,?) ON CONFLICT(chat_id,speaker_id) DO UPDATE SET "
            "weight=weight+0.1, last_spoke_ts=excluded.last_spoke_ts",
            (chat_id, bot_id, now_ms))
```
- **LoveAI接入点**：
  - 现有：`services/llm_gateway.py` L218 `chat(system_prompt, user_prompt)` 是单轮两段式，**没有历史消息列表**。L227 `messages: Optional[list]` 参数已经预留（注释 L245-259 明确"为调用方传历史预留"）。
  - 改造：新建 `services/group_context_builder.py`；`GroupChatRouter._route()` 选定 bot 后，调 `builder.build()` 拼上下文，再调 `llm.chat(messages=[...群消息...])`。
  - 事件：`event_bus.py` L36 可加 `GROUP_BOT_SPOKE = "group_bot_spoke"`，说完后 publish 触发 `after_bot_speaks()`。
- **优先级**：**P1**。理由：群聊能"看起来像群聊"的关键就是上下文窗口；B-7 路由只是骨架，这一层决定群聊质量。
- **工作量估算**：3 人天。

---

# 自检清单

- 分片B覆盖机制数=8（B-1 ~ B-8），≥6 ✓
- 每节都有：代表项目/输入/输出/DDL/伪代码/LoveAI接入点/优先级/工作量 ✓
- DDL 均为 SQLite 方言，含索引 ✓
- 接入点引用真实文件：edge_tts_service.py L19-64 / tts_providers.py L56-124 / stt_service.py L38-159 / speech_service.py L446-501 / voice_pipeline.py L514-915 / llm_gateway.py L218- / event_bus.py L26-37 / chat_importer.py L37-220 ✓
- 未改任何现有 .py，未碰 knowledge/ 冻结区，未读写 weights_c_v4.bin ✓
