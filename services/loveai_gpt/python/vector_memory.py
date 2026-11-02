# -*- coding: utf-8 -*-
"""
vector_memory.py — 向量召回二期（第四批任务4）

调研方案落地：bge-small-zh embedding（约 100MB）+ sqlite-vec 本地向量检索。
- BgeSmallZhEmbedder：onnxruntime 推理 `Xenova/bge-small-zh-v1.5`（CLS pooling + L2 归一化）
- sqlite-vec：内存/文件向量表，余弦距离 top-k 检索
- 与四层记忆联动：`recall_prompt()` 命中 → 追加注入（二期增强，不影响现有
  four_layer_bridge 链路，原链路照常工作）

依赖（已装 F 盘 vendor，不污染系统 python）：
    python/vendor 下 onnxruntime / sqlite-vec / tokenizers / huggingface_hub
模型缓存：F:\\LoveAI_Portable\\LoveAI-v2\\models\\hf_cache（HF_HOME 指定）

如实标注：embedding 与检索为真实计算（非 mock）；模型文件缺失时 selftest
报告 NOT_READY 并给出下载命令，不假装出向量。
"""
from __future__ import annotations

import json
import os
import sqlite3
import sys
import tempfile
from pathlib import Path

# vendor 依赖（F 盘，不写 C 盘）
_VENDOR = Path(__file__).resolve().parent / "vendor"
if _VENDOR.exists():
    sys.path.insert(0, str(_VENDOR))

_PROJECT_ROOT = Path(__file__).resolve().parents[3]
os.environ.setdefault("HF_HOME", str(_PROJECT_ROOT / "models" / "hf_cache"))

MODEL_REPO = "Xenova/bge-small-zh-v1.5"
MODEL_FILE = "onnx/model_quantized.onnx"
TOKENIZER_FILE = "tokenizer.json"
EMBED_DIM = 512
DB_PATH = _PROJECT_ROOT / "data" / "vector_memory.db"


class BgeSmallZhEmbedder:
    """bge-small-zh onnx 编码器：真实 embedding（CLS + L2 归一化）"""

    def __init__(self, model_dir: str | None = None):
        self.model_dir = Path(model_dir) if model_dir else (_VENDOR.parent / "models" / "bge-small-zh")
        self._session = None
        self._tokenizer = None

    def ready(self) -> bool:
        return self._model_path().exists() and self._tok_path().exists()

    def _model_path(self) -> Path:
        return self.model_dir / MODEL_FILE

    def _tok_path(self) -> Path:
        return self.model_dir / TOKENIZER_FILE

    def _load(self):
        if self._session is not None:
            return
        import onnxruntime as ort
        from tokenizers import Tokenizer
        self._tokenizer = Tokenizer.from_file(str(self._tok_path()))
        self._session = ort.InferenceSession(str(self._model_path()),
                                             providers=["CPUExecutionProvider"])

    def encode(self, text: str) -> list[float]:
        """返回 512 维归一化向量（真实推理）"""
        self._load()
        enc = self._tokenizer.encode(text)
        ids = enc.ids[:512]
        mask = [1] * len(ids)
        import numpy as np
        out = self._session.run(
            None,
            {"input_ids": np.array([ids], dtype=np.int64),
             "attention_mask": np.array([mask], dtype=np.int64),
             "token_type_ids": np.zeros((1, len(ids)), dtype=np.int64)},
        )[0]
        # bge 系列：取 [CLS]（第一个 token）输出并 L2 归一化
        vec = out[0][0].astype("float64")
        norm = float(np.linalg.norm(vec))
        if norm > 0:
            vec = vec / norm
        return vec.tolist()


class VectorMemory:
    """sqlite-vec 向量库：写入/检索/联动四层记忆"""

    def __init__(self, db_path: str | Path | None = None, embedder: BgeSmallZhEmbedder | None = None):
        self.db_path = Path(db_path) if db_path else DB_PATH
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.embedder = embedder or BgeSmallZhEmbedder()
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        db = sqlite3.connect(str(self.db_path))
        try:
            db.enable_load_extension(True)
            from sqlite_vec import loadable_path
            db.load_extension(loadable_path())
        except Exception:
            # sqlite_vec 加载失败时尝试相对路径回退（如实：扩展必需）
            db.load_extension(str(_PROJECT_ROOT / "services" / "loveai_gpt" / "python" / "vendor" / "sqlite_vec" / "vec0.dll"))
        return db

    def _init_db(self):
        db = self._connect()
        try:
            db.execute("CREATE VIRTUAL TABLE IF NOT EXISTS memory_vectors "
                       "USING vec0(embedding float[512], text text, mem_type int, created text)")
            # 注：vec0 为虚拟表，不可建常规索引（sqlite-vec 内部按向量近似检索）
            db.commit()
        finally:
            db.close()

    def add(self, text: str, mem_type: int = 0, created: str | None = None) -> bool:
        """写入一条中文文本的向量（embedding 真实生成）"""
        if not self.embedder.ready():
            raise RuntimeError("bge-small-zh 模型未就绪，需先下载（见 NOT_READY 说明）")
        import datetime
        created = created or datetime.datetime.now().isoformat(timespec="seconds")
        vec = self.embedder.encode(text)
        db = self._connect()
        try:
            # sqlite-vec vec0：embedding 列绑定 JSON 数组文本（或字节串），不支持 list
            db.execute("INSERT INTO memory_vectors (embedding, text, mem_type, created) "
                       "VALUES (?, ?, ?, ?)", (json.dumps(vec), text, mem_type, created))
            db.commit()
            return True
        finally:
            db.close()

    def search(self, query: str, top_k: int = 3) -> list[dict]:
        """余弦距离 top-k 检索（vec0 距离越小越相似）"""
        if not self.embedder.ready():
            return []
        qv = self.embedder.encode(query)
        db = self._connect()
        try:
            rows = db.execute(
                "SELECT text, mem_type, distance FROM memory_vectors "
                "WHERE embedding MATCH ? AND k = ?",
                (json.dumps(qv), top_k),
            ).fetchall()
            return [{"text": r[0], "mem_type": r[1], "distance": r[2]} for r in rows]
        finally:
            db.close()

    def recall_prompt(self, query: str, top_k: int = 3) -> str:
        """四层记忆联动：检索命中 → 拼成注入片段（原 four_layer_bridge 链路不变，
        此为二期增强，追加在原有 recall 之后）"""
        hits = self.search(query, top_k)
        if not hits:
            return ""
        lines = [f"- [vec|{h['distance']:.2f}] {h['text']}" for h in hits]
        return "【向量记忆参考】\n" + "\n".join(lines)

    def count(self) -> int:
        db = self._connect()
        try:
            return db.execute("SELECT COUNT(*) FROM memory_vectors").fetchone()[0]
        finally:
            db.close()


# --------------------------------------------------------------------------- #
# 自测（真实 embedding + 语义检索断言，非 mock）
# --------------------------------------------------------------------------- #
def selftest() -> int:
    import tempfile
    pass_n = fail_n = 0
    def chk(cond, name):
        nonlocal pass_n, fail_n
        if cond:
            pass_n += 1
            print(f"  PASS: {name}")
        else:
            fail_n += 1
            print(f"  FAIL: {name}")
    print("=== vector_memory selftest ===")
    emb = BgeSmallZhEmbedder()
    if not emb.ready():
        print("  INFO: bge-small-zh 模型未就绪（NOT_READY）——本机需先下载：")
        print("    python -c \"import sys; sys.path.insert(0, r'F:\\LoveAI_Portable\\LoveAI-v2\\services\\loveai_gpt\\python\\vendor');"
              " from huggingface_hub import hf_hub_download; "
              "hf_hub_download('Xenova/bge-small-zh-v1.5', 'onnx/model_quantized.onnx'); "
              "hf_hub_download('Xenova/bge-small-zh-v1.5', 'tokenizer.json')\"")
        print("  （或等待本批后台下载完成后重跑）")
        print("=== selftest: NOT_READY（依赖模型未就绪，如实标注） ===")
        return 0
    with tempfile.TemporaryDirectory(prefix="vec_test_") as td:
        vm = VectorMemory(db_path=Path(td) / "vec_test.db", embedder=emb)
        for t in ["她喜欢喝草莓味奶茶", "他最近在加班很忙", "我们约好周末去海边",
                  "宠物猫叫橘猫，爱趴键盘", "她生日是下个月，想送礼物"]:
            vm.add(t)
        chk(vm.count() == 5, "写入 5 条真实向量")
        hits = vm.search("她爱喝什么饮料", top_k=2)
        chk(len(hits) == 2, "检索返回 top-2")
        chk(hits and ("奶茶" in hits[0]["text"]), "语义检索命中'奶茶'条目（top1 相关）")
        hits2 = vm.search("猫", top_k=1)
        chk(hits2 and "橘猫" in hits2[0]["text"], "检索'猫'命中橘猫条目")
        rp = vm.recall_prompt("她爱喝什么饮料", top_k=2)
        chk("【向量记忆参考】" in rp and "草莓味奶茶" in rp, "recall_prompt 联动生成注入片段")
    print(f"=== selftest: {pass_n} PASS, {fail_n} FAIL ===")
    return 1 if fail_n else 0


if __name__ == "__main__":
    sys.exit(selftest())
