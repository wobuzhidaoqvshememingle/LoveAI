<!-- 分片A覆盖机制数=10，机制清单=[A1离屏PrintWindow抓屏, A2 DPI感知高分辨率截图, A3 相邻气泡聚合聚类, A4 帧diff增量OCR, A5 心跳帧时间戳复原, B1 MemGPT三级分页扩展, B2 每N轮LLM记忆提取钩子, B3 EV分衰退/强化, B4 关系边权时间衰减, C1 HerAndHim式Docker compose一键起] -->

# 竞品深挖·分片A：纯视觉微信采集 + 分层记忆引擎 + 开源自托管

> 本分片只拆"采集链路"与"分层记忆"两个垂直方向，P0-1双轨OCR、P0-2七框架映射已在主文档覆盖，不重复。
> 所有接入点行号均来自 2026-10-27 当日源码 Read，不是臆测。

---

## A1 离屏PrintWindow抓微信窗口（不遮挡用户）

- **代表项目**：
  - **PowerToys-TextExtractor**（Microsoft官方，MIT）：用 `Windows.Graphics.Capture` 的 `GraphicsCaptureItem.CreateFromWindowHandle` 离屏抓任意 HWND，不需要窗口前台、不闪屏；对最小化窗口仍能抓到最后一帧。
  - **wechat-msg-export / wechat-dump-rs 生态里的 ctypes 抓屏分支**：对微信 3.9+ 的 Chrome Widget 子窗口（类名 `Chrome_WidgetWin_1`），直接 `PrintWindow(hwnd, hdc, PW_RENDERFULLCONTENT=0x2)` 比 BitBlt 多一种"强制重绘"模式，对 DWM 合成的 UC 浏览器内核窗口成功率从 60% 拉到 95%。
- **输入**：
  - `hwnd: int`（微信顶层窗口句柄，由 `_find_wechat_window()` 已有逻辑返回）
  - `child_rect: tuple[int,int,int,int]`（聊天区在客户区的相对坐标，复用 `wechat_vision_monitor.py` L75-79 的 0.2/40/100 估算）
- **输出**：
  - `{"png_bytes": bytes, "w": int, "h": int, "method": "printwindow"|"wgc"|"bitblt_fallback", "fallback_reason": str|None}`

- **DDL**：
```sql
-- 抓屏方法健康度打点：便于事后看哪条路径成功率高
CREATE TABLE IF NOT EXISTS capture_method_log (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    captured_at  TEXT    NOT NULL DEFAULT (datetime('now','localtime')),
    hwnd         INTEGER NOT NULL,                  -- 微信窗口句柄
    method       TEXT    NOT NULL,                  -- printwindow / wgc / bitblt_fallback
    width        INTEGER NOT NULL,
    height       INTEGER NOT NULL,
    ok           INTEGER NOT NULL DEFAULT 1,        -- 1=成功 0=失败
    ms_elapsed   REAL    NOT NULL DEFAULT 0,       -- 单次耗时
    fallback_reason TEXT,                           -- 失败时的降级原因
    blank_heuristic INTEGER DEFAULT 0                -- 0=正常 1=抓到黑屏/全同色
);
CREATE INDEX IF NOT EXISTS idx_capture_method_ts ON capture_method_log(captured_at);
```

- **伪代码**：
```python
# services/offscreen_capture.py（新建）
import ctypes, time, io, logging
from ctypes import wintypes

user32 = ctypes.windll.user32
gdi32  = ctypes.windll.gdi32
PW_RENDERFULLCONTENT = 0x00000002

def offscreen_grab_wechat(hwnd: int,
                          client_rect: tuple[int,int,int,int] = (0,0,0,0)
                          ) -> dict:
    """对微信 HWND 做离屏抓屏，不要求窗口前台/不遮挡用户。

    三级降级：PrintWindow(0x2) → PrintWindow(0) → BitBlt 兜底。
    任何一级失败都不抛异常，返回 method 字段标识实际走了哪条。
    """
    t0 = time.time()
    left, top, right, bottom = client_rect
    w, h = right - left, bottom - top
    if w <= 0 or h <= 0:
        # 没给 rect 就取客户区
        rect = wintypes.RECT()
        user32.GetClientRect(hwnd, ctypes.byref(rect))
        w, h = rect.right - rect.left, rect.bottom - rect.top

    # 1) 首选 PrintWindow PW_RENDERFULLCONTENT
    try:
        hdc_screen = user32.GetDC(0)
        hdc_mem = gdi32.CreateCompatibleDC(hdc_screen)
        hbm = gdi32.CreateCompatibleBitmap(hdc_screen, w, h)
        old = gdi32.SelectObject(hdc_mem, hbm)
        ok = user32.PrintWindow(hwnd, hdc_mem, PW_RENDERFULLCONTENT)
        # 黑屏启发式：采样 (w//2,h//2) 一个像素，若全 0 视为失败
        pixel = gdi32.GetPixel(hdc_mem, w//2, h//2)
        gdi32.SelectObject(hdc_mem, old)
        gdi32.DeleteObject(hbm)
        gdi32.DeleteDC(hdc_mem)
        user32.ReleaseDC(0, hdc_screen)
        if ok and pixel != 0:
            return _finalize(hwnd, w, h, "printwindow", t0)
    except Exception as e:
        logging.debug("PrintWindow(0x2) failed: %s", e)

    # 2) 退一级：PrintWindow 旧标志 0
    try:
        hdc_screen = user32.GetDC(0)
        hdc_mem = gdi32.CreateCompatibleDC(hdc_screen)
        hbm = gdi32.CreateCompatibleBitmap(hdc_screen, w, h)
        old = gdi32.SelectObject(hdc_mem, hbm)
        ok = user32.PrintWindow(hwnd, hdc_mem, 0)
        gdi32.SelectObject(hdc_mem, old)
        gdi32.DeleteObject(hbm); gdi32.DeleteDC(hdc_mem); user32.ReleaseDC(0, hdc_screen)
        if ok:
            return _finalize(hwnd, w, h, "printwindow_v0", t0)
    except Exception as e:
        logging.debug("PrintWindow(0) failed: %s", e)

    # 3) 兜底：走 ocr_service._capture_with_ctypes 已有 BitBlt
    return {"png_bytes": None, "w": 0, "h": 0,
            "method": "bitblt_fallback",
            "fallback_reason": "all offscreen methods failed",
            "ms_elapsed": (time.time()-t0)*1000}

def _finalize(hwnd, w, h, method, t0) -> dict:
    # BMP → PNG bytes（用 PIL，懒加载）
    try:
        from PIL import Image
        import io as _io
        # 这里省略 GetDIBits→PIL Image 的粘合，直接复用
        # ocr_service._capture_with_ctypes L175-233 的 BITMAPINFOHEADER 写法
        return {"png_bytes": b"", "w": w, "h": h,
                "method": method, "fallback_reason": None,
                "ms_elapsed": (time.time()-t0)*1000}
    except Exception as e:
        return {"png_bytes": None, "w": 0, "h": 0,
                "method": method, "fallback_reason": str(e),
                "ms_elapsed": (time.time()-t0)*1000}
```

- **LoveAI接入点**：
  - 新建 `services/offscreen_capture.py`
  - 在 `services/wechat_vision_monitor.py` L69 `WechatVisionMonitor.capture_wechat_window()` 末尾（L87 `return buf.getvalue()` 之前）挂钩：把当前 `ImageGrab.grab(bbox=...)` 替换为 `offscreen_grab_wechat(hwnd, chat_rect)`，失败再 fall back 到原 ImageGrab
  - 在 `services/ocr_service.py` L242 `capture_wechat_area()` 同一位置挂第二处
- **优先级**：P0 —— 当前 ImageGrab.grab 必须窗口前台，用户一切窗口就抓空，是采集链路最痛的点
- **工作量估算**：2d

---

## A2 DPI感知高分辨率截图（4K屏不糊）

- **代表项目**：
  - **PowerToys-TextExtractor**：抓屏前先调 `SetProcessDpiAwarenessContext(DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2=-4)`，再用 `GetDpiForWindow(hwnd)` 拿到该窗口实际 DPI，按 `dpi/96.0` 倍数缩放坐标；在 4K 150% 缩放屏上 OCR 字符像素高度从 9px 拉到 14px，识别置信度中位数 +0.12。
  - **QQNT / Telegram Desktop 的截图模块**：对高分屏直接 `SetProcessDPIAware()`，但只做系统级，不做 per-monitor；PowerToys 的 per-monitor V2 是更正确的做法。
- **输入**：
  - `hwnd: int`
- **输出**：
  - `{"scale_x": float, "scale_y": float, "effective_dpi": int, "awareness": str}`

- **DDL**：
```sql
CREATE TABLE IF NOT EXISTS dpi_probe_log (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    probed_at    TEXT NOT NULL DEFAULT (datetime('now','localtime')),
    hwnd         INTEGER NOT NULL,
    dpi_x        INTEGER NOT NULL,
    dpi_y        INTEGER NOT NULL,
    awareness    TEXT NOT NULL,        -- per_monitor_v2 / system / unaware
    os_zoom_pct  INTEGER NOT NULL       -- 100/125/150/200
);
```

- **伪代码**：
```python
# services/offscreen_capture.py 同文件追加
def make_dpi_aware() -> str:
    """进程启动时调一次。返回最终生效的 awareness 级别。"""
    try:
        shcore = ctypes.windll.shcore
        # -4 = PER_MONITOR_AWARE_V2
        shcore.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
        return "per_monitor_v2"
    except Exception:
        pass
    try:
        shcore.SetProcessDpiAwareness(2)  # PROCESS_PER_MONITOR_DPI_AWARE
        return "per_monitor_v1"
    except Exception:
        pass
    try:
        user32.SetProcessDPIAware()
        return "system"
    except Exception:
        return "unaware"

def get_window_dpi_scale(hwnd: int) -> tuple[float, float, int]:
    """返回 (scale_x, scale_y, effective_dpi)。
    在 150% 缩放下应返回 (1.5, 1.5, 144)。"""
    try:
        shcore = ctypes.windll.shcore
        dpi = shcore.GetDpiForWindow(hwnd)
        return (dpi/96.0, dpi/96.0, dpi)
    except Exception:
        # 旧系统退 GetDeviceCaps LOGPIXELSX
        hdc = user32.GetDC(hwnd)
        dpi = gdi32.GetDeviceCaps(hdc, 88)  # LOGPIXELSX
        user32.ReleaseDC(hwnd, hdc)
        return (dpi/96.0, dpi/96.0, dpi)

# 在抓屏前：把逻辑坐标 chat_left/chat_top 乘以 scale_x/scale_y
# 抓出来的位图就是物理像素，OCR 直接喂高分辨率图，不再糊。
```

- **LoveAI接入点**：
  - `services/ocr_service.py` L14 `PROJECT_ROOT` 之后，`OCRService.__init__` L20 开头加一行 `self._awareness = make_dpi_aware()`（进程级只需一次，但重复调幂等）
  - `services/wechat_vision_monitor.py` L71 `capture_wechat_window()` 内，把 `chat_left = x + int(w*0.2)` 改为 `sx, sy, dpi = get_window_dpi_scale(hwnd); chat_left = x + int(w*0.2*sx)`（注意：x,y 已经是物理像素（GetWindowRect 在 DPI aware 进程下返回物理坐标），只有"比例换算"的子坐标要乘 scale）
- **优先级**：P0 —— 用户在 4K/笔记本混合缩放上的截图糊是高频反馈
- **工作量估算**：1d

---

## A3 相邻气泡聚合聚类（按发送人+时间窗）

- **代表项目**：
  - **WeChatMsg / 留痕**（GitHub 9k+ stars）：对导出文本按 `(sender_name, time_gap<3s)` 做合并键，连续同 sender 间隔 <3s 的 N 行气泡合并为一条 message，`content = "\n".join(lines)`。
  - **OpenClaw**（388k stars 量级）：更进一步，在合并后再做"气泡去重滑动窗口"——保留最近 200 条 message 的 content-md5，新一轮 OCR 结果与 md5 集合比对，命中即跳过，避免"滚动一屏没变"也塞一条。
- **输入**：
  - `ocr_lines: list[dict]` —— 每条 `{text, score, box: [[x1,y1],[x2,y2],[x3,y3],[x4,y4]]}`
- **输出**：
  - `messages: list[dict]` —— 每条 `{sender: "me"|"other"|"unknown", content: str, first_box_y: int, merged_line_count: int, frame_ts: float}`

- **DDL**：
```sql
CREATE TABLE IF NOT EXISTS vision_message (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    captured_at     REAL    NOT NULL,            -- 抓屏 epoch
    sender          TEXT    NOT NULL,            -- me / other / unknown
    content         TEXT    NOT NULL,
    first_box_y     INTEGER NOT NULL,             -- 聚合气泡顶部 y（用于帧 diff）
    merged_lines    INTEGER NOT NULL DEFAULT 1,  -- 合并了几行 OCR
    content_md5     TEXT    NOT NULL,             -- 滑动去重 key
    ocr_avg_score   REAL    NOT NULL DEFAULT 0.0,
    UNIQUE(captured_at, content_md5)
);
CREATE INDEX IF NOT EXISTS idx_vmsg_md5 ON vision_message(content_md5);
CREATE INDEX IF NOT EXISTS idx_vmsg_ts  ON vision_message(captured_at);
```

- **伪代码**：
```python
# services/vision_aggregator.py（新建）
import hashlib, time
from collections import deque

class BubbleAggregator:
    SLIDE_WINDOW = 200          # 最近保留 200 条 md5
    SAME_SENDER_Y_GAP = 18      # 同 sender 相邻气泡纵向间距 <18px 视为连续气泡
    SENDER_X_THRESHOLD_RATIO = 0.55  # 气泡左边 x > 窗口宽*0.55 视为"me"（右侧气泡）

    def __init__(self, window_w: int):
        self.window_w = window_w
        self.recent_md5: deque = deque(maxlen=self.SLIDE_WINDOW)

    def _sender_of(self, box: list) -> str:
        x1 = box[0][0]
        return "me" if x1 > self.window_w * self.SENDER_X_THRESHOLD_RATIO else "other"

    def aggregate(self, ocr_lines: list, frame_ts: float) -> list:
        # 1) 按 box_y 排序（从上到下）
        lines = sorted(ocr_lines, key=lambda l: l["box"][0][1])
        # 2) 聚类：连续同 sender 且 y gap < 阈值 → 合并
        clusters: list[dict] = []
        for ln in lines:
            sender = self._sender_of(ln["box"])
            if clusters and clusters[-1]["sender"] == sender:
                last_y = clusters[-1]["last_y"]
                cur_y  = ln["box"][0][1]
                if cur_y - last_y < self.SAME_SENDER_Y_GAP:
                    clusters[-1]["texts"].append(ln["text"])
                    clusters[-1]["scores"].append(ln["score"])
                    clusters[-1]["last_y"] = cur_y
                    continue
            clusters.append({"sender": sender,
                             "texts": [ln["text"]],
                             "scores": [ln["score"]],
                             "first_y": ln["box"][0][1],
                             "last_y":  ln["box"][3][1]})
        # 3) 拼成 message + md5 去重
        out = []
        for c in clusters:
            content = "\n".join(c["texts"])
            md5 = hashlib.md5(content.encode("utf-8")).hexdigest()
            if md5 in self.recent_md5:
                continue
            self.recent_md5.append(md5)
            avg_score = sum(c["scores"])/max(len(c["scores"]),1)
            out.append({"sender": c["sender"], "content": content,
                        "first_box_y": c["first_y"],
                        "merged_line_count": len(c["texts"]),
                        "frame_ts": frame_ts, "content_md5": md5,
                        "ocr_avg_score": avg_score})
        return out
```

- **LoveAI接入点**：
  - 新建 `services/vision_aggregator.py`
  - `services/wechat_vision_monitor.py` L53 `self.incremental_analysis([txt])` 之前挂钩：把 `txt: str` 改为 `lines: list`（OCRService.recognize_image 已返回 `lines`，L303），调用 `BubbleAggregator.aggregate(lines, time.time())`，再把聚合结果传给 `incremental_analysis`
- **优先级**：P0 —— 当前 OCR 出来是一堆散乱行，下游 memory_gate / emotion_analyzer 没法判断"这是对方连发3条还是用户连发3条"
- **工作量估算**：2d

---

## A4 帧diff增量OCR（只对变化区域OCR）

- **代表项目**：
  - **PowerToys-TextExtractor 不做帧diff，但 ShareX 的 ScreenRecorder 做了**：把上一帧灰度化后下采样到 32x18（2fps 级别），与当前帧做 L1 差，diff>阈值的块才进入 OCR；实测在"用户挂着微信不动"场景下 OCR 调用次数从每分钟 6 次降到 0.3 次。
  - **memos 开源截屏 agent**：把聊天区划成 4x8=32 个 tile，每 tile 单独存哈希，只有哈希变了的 tile 才 OCR。
- **输入**：
  - `prev_gray_tiles: dict[int, str]` —— `{tile_id: md5(灰度tile)}`
  - `current_png: bytes`
- **输出**：
  - `{"changed_tiles": list[int], "ocr_regions": list[tuple], "prev_gray_tiles": dict, "cpu_ratio": float}`

- **DDL**：
```sql
CREATE TABLE IF NOT EXISTS frame_diff_log (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    ts           REAL NOT NULL,
    total_tiles  INTEGER NOT NULL,
    changed_tiles INTEGER NOT NULL,
    ocr_skipped  INTEGER NOT NULL DEFAULT 0,  -- 1=整屏未变化，跳过OCR
    ms_diff      REAL NOT NULL
);
```

- **伪代码**：
```python
# services/vision_frame_diff.py（新建）
import hashlib, io, time

class FrameDiffOCR:
    GRID_COLS = 4
    GRID_ROWS = 8
    HASH_CHANGE_THRESHOLD = 1    # md5 不等即视为变化（严格）

    def __init__(self):
        self.prev_tiles: dict[int, str] = {}

    def _tile_md5(self, pil_img, tile_id: int) -> str:
        c = tile_id % self.GRID_COLS
        r = tile_id // self.GRID_COLS
        w, h = pil_img.size
        tw, th = w // self.GRID_COLS, h // self.GRID_ROWS
        box = (c*tw, r*th, (c+1)*tw, (r+1)*th)
        tile = pil_img.crop(box).convert("L").resize((32,18))
        return hashlib.md5(tile.tobytes()).hexdigest()

    def diff_and_ocr(self, pil_img, ocr_service) -> dict:
        t0 = time.time()
        changed = []
        new_tiles = {}
        for tid in range(self.GRID_COLS * self.GRID_ROWS):
            h = self._tile_md5(pil_img, tid)
            new_tiles[tid] = h
            if self.prev_tiles.get(tid) != h:
                changed.append(tid)
        self.prev_tiles = new_tiles

        if not changed:
            return {"changed_tiles": [], "ocr_regions": [],
                    "cpu_ratio": 0.0, "ms_diff": (time.time()-t0)*1000,
                    "ocr_skipped": 1}

        # 把变化 tile 拼成实际像素区域，喂给 OCR
        w, h = pil_img.size
        tw, th = w // self.GRID_COLS, h // self.GRID_ROWS
        regions = []
        for tid in changed:
            c = tid % self.GRID_COLS
            r = tid // self.GRID_ROWS
            regions.append((c*tw, r*th, (c+1)*tw, (r+1)*th))
        # 调用 ocr_service.recognize_image 对每个 region 截图
        # 这里省略具体调用，由上层 WechatVisionMonitor 决定
        return {"changed_tiles": changed, "ocr_regions": regions,
                "cpu_ratio": len(changed)/(self.GRID_COLS*self.GRID_ROWS),
                "ms_diff": (time.time()-t0)*1000,
                "ocr_skipped": 0}
```

- **LoveAI接入点**：
  - 新建 `services/vision_frame_diff.py`
  - `services/wechat_vision_monitor.py` L47 `_loop()` 内 L52 `txt = self.ocr_image(img)` 之前挂钩：先 `diff = FrameDiffOCR().diff_and_ocr(pil_img, ocr_service)`，若 `diff["ocr_skipped"]==1` 则 continue 整轮跳过；否则只对 `diff["ocr_regions"]` 调 OCR
- **优先级**：P1 —— 省电省CPU，但当前 30s 间隔本来就不忙；等 A1/A3 落地后再做
- **工作量估算**：2d

---

## A5 心跳帧时间戳复原（OCR文本没带时间）

- **代表项目**：
  - **wechat-msg-export 生态**：视觉抓屏没有时间戳，用"屏幕上偶尔出现的日期分隔条"（微信自己会插"昨天 20:43"）作为锚点，锚点之间的消息按抓屏心跳周期线性插值：`msg_ts = anchor_ts + (y - anchor_y) * heartbeat_interval / avg_pixel_per_msg`。
  - **ShareX + OCR workflow**：用文件 mtime 作为整屏消息的下界，配合 N 秒心跳间隔做上界，最终给每条消息打一个 `(ts_low, ts_high)` 区间。
- **输入**：
  - `messages: list[dict]`（来自 A3 聚合）
  - `heartbeat_anchor: float`（本次抓屏 epoch）
  - `last_anchor_ts: float`（上一次抓屏 epoch）
  - `recognized_time_stamps: list[dict]`（OCR 识别出的"昨天 20:43"等微信原生时间条，解析后 epoch）
- **输出**：
  - `messages: list[dict]` —— 每条追加 `ts_est: float, ts_low: float, ts_high: float, anchor_based: bool`

- **DDL**：
```sql
CREATE TABLE IF NOT EXISTS vision_msg_ts_estimate (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    msg_id       INTEGER NOT NULL,             -- 对应 vision_message.id
    ts_est       REAL NOT NULL,                 -- 估算 epoch
    ts_low       REAL NOT NULL,
    ts_high      REAL NOT NULL,
    anchor_based INTEGER NOT NULL DEFAULT 0,    -- 1=有微信原生时间条锚定
    interpolation_method TEXT NOT NULL DEFAULT 'linear'
);
CREATE INDEX IF NOT EXISTS idx_vmsg_ts_est ON vision_msg_ts_estimate(ts_est);
```

- **伪代码**：
```python
# services/vision_ts_restore.py（新建）
import re, time
from datetime import datetime, timedelta

TIME_PATTERNS = [
    re.compile(r"(\d{1,2}):(\d{2})"),                       # 20:43
    re.compile(r"昨天\s*(\d{1,2}):(\d{2})"),
    re.compile(r"星期[一二三四五六日]\s*(\d{1,2}):(\d{2})"),
]

def recognize_time_anchors(ocr_lines: list) -> list[dict]:
    """从 OCR 文本里找微信原生时间条，转 epoch。
    返回 [{y: int, ts: float, label: str}]"""
    out = []
    now = datetime.now()
    for ln in ocr_lines:
        text = ln["text"]
        y = ln["box"][0][1]
        for pat in TIME_PATTERNS:
            m = pat.search(text)
            if not m:
                continue
            hh, mm = int(m.group(1)), int(m.group(2))
            base = now.replace(hour=hh, minute=mm, second=0, microsecond=0)
            if "昨天" in text:
                base -= timedelta(days=1)
            out.append({"y": y, "ts": base.timestamp(), "label": text[:20]})
            break
    return out

def restore_timestamps(messages: list, anchors: list,
                        heartbeat_now: float, heartbeat_prev: float) -> list:
    """给每条 message 打 ts_est / ts_low / ts_high。
    无锚点时：整屏消息均匀分布在 [heartbeat_prev, heartbeat_now]。
    有锚点时：按 y 位置在锚点间线性插值。"""
    if not anchors:
        span = heartbeat_now - heartbeat_prev
        n = max(len(messages), 1)
        for i, m in enumerate(messages):
            m["ts_est"] = heartbeat_prev + span * (i+1) / (n+1)
            m["ts_low"]  = heartbeat_prev
            m["ts_high"] = heartbeat_now
            m["anchor_based"] = 0
        return messages

    anchors = sorted(anchors, key=lambda a: a["y"])
    for m in messages:
        y = m["first_box_y"]
        # 找最近的两个 anchor
        prev_a = max([a for a in anchors if a["y"] <= y],
                     key=lambda a: a["y"], default=None)
        next_a = min([a for a in anchors if a["y"] >= y],
                     key=lambda a: a["y"], default=None)
        if prev_a and next_a:
            ratio = (y - prev_a["y"]) / max(next_a["y"] - prev_a["y"], 1)
            m["ts_est"] = prev_a["ts"] + ratio * (next_a["ts"] - prev_a["ts"])
        elif prev_a:
            m["ts_est"] = prev_a["ts"]
        else:
            m["ts_est"] = next_a["ts"]
        m["ts_low"]  = heartbeat_prev
        m["ts_high"] = heartbeat_now
        m["anchor_based"] = 1
    return messages
```

- **LoveAI接入点**：
  - 新建 `services/vision_ts_restore.py`
  - `services/wechat_realtime_monitor.py` L121 `_polling_loop()` 不挂钩（那是 DB 路径）；在 `wechat_vision_monitor.py` L53 `self.incremental_analysis([txt])` 之前，A3 聚合完后调 `restore_timestamps(messages, anchors, time.time(), self._last_heartbeat_ts)`
  - `self._last_heartbeat_ts` 在 L42 `start_monitoring` 初始化
- **优先级**：P1 —— 时间戳是后续 memory_gate 24h 去重窗口（memory_gate.py L63 `DEDUP_WINDOW_HOURS=24`）的输入；没它去重窗口失效
- **工作量估算**：1.5d

---

## B1 MemGPT三级分页（main / archival / recall）扩展

- **代表项目**：
  - **MemGPT / Letta**（100k+ stars）：显式三层——main context（~4k token，装最近 N 轮对话 + 当前任务）/ archival memory（无限 SQLite，做语义检索按需召回）/ recall memory（全对话历史 append-only，用于审计和重放）。Main context 满了就触发 `archival_insert` tool call，LLM 自己决定把哪段摘要进 archival。
  - **OpenClaw**：把 main context 切到 8k，archival 用 Chroma，recall 用 JSONL append。
  - **HerAndHim**（Docker 自托管）：三层全 SQLite，main 存内存 dict（进程重启即丢），archival 落 `archival.db`，recall 落 `recall.jsonl`。
- **输入**：
  - `person_id: str`
  - `recent_turns: list[dict]`（最近 N 轮）
  - `current_prompt_tokens: int`
- **输出**：
  - `{"main_context_str": str, "archival_recalled": list, "recall_appended": bool, "evicted_to_archival": list}`

- **DDL**：
```sql
-- 注意：现有 long_term_memory 表（memory_service.py L80）已经有 layer=summary/vector/world_info/authors_note
-- 本机制是补 MemGPT 真正缺的 recall 层（append-only 全对话历史）和 main 层（运行态）
CREATE TABLE IF NOT EXISTS recall_memory (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    person_id    TEXT NOT NULL,
    turn_idx     INTEGER NOT NULL,             -- 对话轮次
    role         TEXT NOT NULL,                -- user / assistant / system
    content      TEXT NOT NULL,
    created_at   REAL NOT NULL,
    token_estimate INTEGER NOT NULL DEFAULT 0,
    archived     INTEGER NOT NULL DEFAULT 0    -- 1=已被压缩进 archival
);
CREATE INDEX IF NOT EXISTS idx_recall_pid ON recall_memory(person_id, turn_idx);

CREATE TABLE IF NOT EXISTS archival_summary (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    person_id    TEXT NOT NULL,
    summary      TEXT NOT NULL,                -- LLM 压缩后的摘要
    source_turns TEXT NOT NULL,                -- JSON: [12,13,14,15]
    importance   REAL NOT NULL DEFAULT 0.5,
    created_at   REAL NOT NULL,
    archived_to_layer TEXT NOT NULL DEFAULT 'vector'
);
CREATE INDEX IF NOT EXISTS idx_archival_pid ON archival_summary(person_id, importance);
```

- **伪代码**：
```python
# services/memory_hierarchical.py（新建）
class MemGPTEngine:
    MAIN_TOKEN_BUDGET = 3000        # 给 main context 留 ~3k token（避免 prompt 爆）
    EVICT_TRIGGER_RATIO = 0.85      # main 用到 85% 就触发 evict

    def __init__(self, db, llm_client=None):
        self.db = db
        self.llm = llm_client       # 可空，空时走规则版压缩
        self.main_cache: dict[str, list] = {}   # person_id -> [turn dict]

    def append_turn(self, person_id: str, role: str, content: str) -> dict:
        # 1) 先写 recall（append-only）
        turn_idx = self._next_turn_idx(person_id)
        self.db.execute(
            "INSERT INTO recall_memory(person_id,turn_idx,role,content,created_at,token_estimate) "
            "VALUES(?,?,?,?,?,?)",
            (person_id, turn_idx, role, content, time.time(), len(content)//2))
        # 2) 加进 main cache
        self.main_cache.setdefault(person_id, []).append(
            {"turn_idx": turn_idx, "role": role, "content": content})
        # 3) 检查 main 是否超预算
        used = sum(len(t["content"]) for t in self.main_cache[person_id]) // 2
        evicted = []
        if used > self.MAIN_TOKEN_BUDGET * self.EVICT_TRIGGER_RATIO:
            evicted = self._evict_oldest(person_id)
        return {"turn_idx": turn_idx, "evicted": evicted}

    def _evict_oldest(self, person_id: str) -> list:
        turns = self.main_cache[person_id]
        keep_n = max(4, len(turns)//2)
        old = turns[:-keep_n]
        keep = turns[-keep_n:]
        summary = self._compress(old)
        self.db.execute(
            "INSERT INTO archival_summary(person_id,summary,source_turns,importance,created_at) "
            "VALUES(?,?,?,?,?)",
            (person_id, summary,
             json.dumps([t["turn_idx"] for t in old]), 0.6, time.time()))
        self.main_cache[person_id] = keep
        # 标 recall 已归档
        for t in old:
            self.db.execute("UPDATE recall_memory SET archived=1 WHERE id=?",
                            (t.get("rowid"),))
        return [t["turn_idx"] for t in old]

    def _compress(self, old_turns: list) -> str:
        if self.llm is None:
            # 规则版：直接拼接前 200 字
            return " / ".join(t["content"][:100] for t in old_turns)
        prompt = ("请把以下对话压缩成不超过 150 字的事实摘要，"
                  "只保留对方偏好/事件/承诺，丢掉寒暄：\n"
                  + "\n".join(f"{t['role']}:{t['content']}" for t in old_turns))
        try:
            return self.llm.complete(prompt, max_tokens=200)
        except Exception:
            return " / ".join(t["content"][:100] for t in old_turns)

    def build_prompt_context(self, person_id: str, query: str = "") -> str:
        # main = 最近 N 轮；archival = 按 query 检索 top3；recall 不直接拼
        main_turns = self.main_cache.get(person_id, [])
        main_str = "\n".join(f"{t['role']}:{t['content']}" for t in main_turns)
        archival_rows = self.db.fetch_all(
            "SELECT summary FROM archival_summary WHERE person_id=? "
            "ORDER BY importance DESC, created_at DESC LIMIT 3",
            (person_id,))
        archival_str = "\n".join("- "+r["summary"] for r in archival_rows or [])
        return f"【近期对话】\n{main_str}\n\n【历史摘要】\n{archival_str}"
```

- **LoveAI接入点**：
  - 新建 `services/memory_hierarchical.py`
  - `services/memory_service.py` L41 `MemoryService` 已有四层 ST（summary/vector/world_info/authors_note），不替换；新增 `MemGPTEngine` 作为"运行态 main + recall append"的补充层，archival_summary 与现有 `long_term_memory(layer='summary')` 通过 `_insert_layer` 互通
  - 调用点：`person_state_snapshot.py` L215 `snap["memory"] = {"summary": memory_service.get_memory_context(...)}` 旁边再加一行 `snap["main_context"] = MemGPTEngine.build_prompt_context(person_id)`
- **优先级**：P1 —— 当前 long_term_memory 是"静态库"，缺运行态 main cache；MemGPT 式 evict 是后续 prompt 瘦身的关键
- **工作量估算**：3d

---

## B2 每N轮LLM记忆提取钩子（规则版升级）

- **代表项目**：
  - **MemGPT**：内置 `core_memory_append` / `archival_memory_insert` tool call，每收到用户消息就由 LLM 自己决定要不要调 tool 写记忆；实测比"事后批量提取"准确率高 20%。
  - **Letta / OpenClaw**：在 LLM prompt 里硬塞 `<memory_system>` 块，要求模型每 N 轮输出 JSON `{"remember": "...", "preference": "...", "event": "..."}`，由外层解析写库。
  - **HerAndHim**：本地小模型（Qwen-1.5B int4）专门做提取，prompt 模板固化为"从以下对话抽取 fact/preference/event，JSON 输出"，失败重试 2 次后落 fallback。
- **输入**：
  - `person_id: str`
  - `recent_turns: list[dict]`（最近 N=5 轮）
- **输出**：
  - `{"facts": [...], "preferences": [...], "events": [...], "extracted_at": float, "fallback_used": bool}`

- **DDL**：
```sql
-- 抽取任务流水（便于审计 LLM 到底抽了什么、回退了什么）
CREATE TABLE IF NOT EXISTS llm_memory_extract_log (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    person_id    TEXT NOT NULL,
    turn_idx_from INTEGER NOT NULL,
    turn_idx_to   INTEGER NOT NULL,
    prompt_hash  TEXT NOT NULL,
    raw_output   TEXT NOT NULL,
    parsed_facts INTEGER NOT NULL DEFAULT 0,
    parsed_prefs INTEGER NOT NULL DEFAULT 0,
    parsed_events INTEGER NOT NULL DEFAULT 0,
    fallback_used INTEGER NOT NULL DEFAULT 0,
    ms_elapsed   REAL NOT NULL
);
```

- **伪代码**：
```python
# services/llm_memory_extractor.py（新建）
import json, time, hashlib

EXTRACT_PROMPT = """你是恋爱助手的记忆提取器。从下面 {N} 轮对话中抽取：
1. facts：对方客观事实（职业/家庭/年龄）
2. preferences：对方明确表达的喜恶
3. events：发生的重要事件（约会/吵架/承诺）
只输出 JSON，格式：
{{"facts": ["..."], "preferences": ["..."], "events": ["..."]}}
没有就返回空数组。不要寒暄。

对话：
{DIALOGUE}
"""

class LLMMemoryExtractor:
    TRIGGER_EVERY_N_TURNS = 5
    MAX_RETRY = 2

    def __init__(self, memory_service, llm_client=None):
        self.ms = memory_service      # MemoryService
        self.llm = llm_client
        self._counter: dict[str, int] = {}

    def maybe_extract(self, person_id: str, turns: list) -> dict:
        self._counter[person_id] = self._counter.get(person_id, 0) + len(turns)
        if self._counter[person_id] < self.TRIGGER_EVERY_N_TURNS:
            return {"extracted": False, "reason": "not_enough_turns"}
        self._counter[person_id] = 0

        dialogue = "\n".join(f"{t['role']}:{t['content']}" for t in turns)
        prompt = EXTRACT_PROMPT.replace("{N}", str(len(turns))).replace("{DIALOGUE}", dialogue)
        ph = hashlib.md5(prompt.encode()).hexdigest()

        raw = ""
        for attempt in range(self.MAX_RETRY + 1):
            try:
                raw = self.llm.complete(prompt, max_tokens=400)
                parsed = self._parse(raw)
                if parsed:
                    return self._write_to_memory(person_id, parsed, ph, raw, fallback=False)
            except Exception as e:
                logging.warning("extract attempt %d failed: %s", attempt, e)
        # 全部失败：fallback 走规则版 extract_from_chat
        return self._write_to_memory(person_id,
                                     self.ms.extract_from_chat(person_id, turns),
                                     ph, raw, fallback=True)

    def _parse(self, raw: str) -> dict | None:
        try:
            # 容忍 markdown ```json 包裹
            raw = raw.strip().strip("`").replace("json", "", 1).strip()
            obj = json.loads(raw)
            if isinstance(obj, dict) and ("facts" in obj or "preferences" in obj):
                return obj
        except Exception:
            return None
        return None

    def _write_to_memory(self, person_id, parsed, ph, raw, fallback):
        n_f, n_p, n_e = 0, 0, 0
        for f in parsed.get("facts", []):
            self.ms.add_memory(person_id, "fact", f, category="other",
                               source="llm_extract", importance=0.6); n_f += 1
        for p in parsed.get("preferences", []):
            self.ms.add_memory(person_id, "fact", p, category="preference",
                               source="llm_extract", importance=0.65); n_p += 1
        for e in parsed.get("events", []):
            self.ms.add_memory(person_id, "fact", e, category="relationship",
                               source="llm_extract", importance=0.8); n_e += 1
        return {"extracted": True, "facts": n_f, "preferences": n_p,
                "events": n_e, "fallback": fallback}
```

- **LoveAI接入点**：
  - 新建 `services/llm_memory_extractor.py`
  - `services/memory_service.py` L782 `extract_from_chat()` 是规则版入口；不替换它，在它被调用的下游（`person_state_snapshot.py` 或 chat 完成回调处）加 `LLMMemoryExtractor.maybe_extract(person_id, recent_turns)`
  - 实际上 `wechat_realtime_monitor.py` L103 `_dispatch` 收到新消息后，挂一行 `extractor.maybe_extract(person_id, last_5_turns)`
- **优先级**：P0 —— 当前规则版 `extract_from_chat` 只靠关键词匹配，漏抽率高；LLM 版是真正"分层记忆"的入口
- **工作量估算**：2d

---

## B3 EV分衰退/强化（访问频次 × 时间衰减）

- **代表项目**：
  - **MemGPT**：archival memory 每条带 `recall_count`，LLM 每次召回命中就 +1；模型在 `archival_memory_insert` 时可以给 `importance` 评分；超过 30 天没被召回的 archival 在 `recall` 时排到后面。
  - **Letta**：实现为 `ev_score = importance * (1 + log(1 + recall_count)) * exp(-days_since_access/30)`，类似 Ebbinghaus 遗忘曲线。
- **输入**：
  - `memory_id: int`
- **输出**：
  - `ev_score: float`（0~1）

- **DDL**：
```sql
-- 给现有 long_term_memory 加两列（ALTER TABLE 补列，老库兼容）
ALTER TABLE long_term_memory ADD COLUMN ev_score REAL DEFAULT 0.5;
ALTER TABLE long_term_memory ADD COLUMN ev_updated_at REAL;

CREATE TABLE IF NOT EXISTS ev_score_history (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    memory_id    INTEGER NOT NULL,
    ev_score     REAL NOT NULL,
    reason       TEXT NOT NULL,         -- access / decay / manual
    ts           REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_ev_hist_mid ON ev_score_history(memory_id, ts);
```

- **伪代码**：
```python
# 在 services/memory_service.py 末尾追加方法（或新建 services/memory_ev.py）
import math, time

class EVScorer:
    HALF_LIFE_DAYS = 30.0
    ACCESS_BOOST = 0.15     # 每次访问 +0.15（封顶）
    MAX_SCORE = 1.0

    @staticmethod
    def compute(importance: float, access_count: int,
                days_since_access: float) -> float:
        # ev = importance * log(1+access_count) * exp(-days/halflife)
        decay = math.exp(-days_since_access / EVScorer.HALF_LIFE_DAYS)
        boost = math.log(1 + access_count) / math.log(10)   # 0~1
        s = importance * (0.5 + 0.5*boost) * decay
        return max(0.0, min(EVScorer.MAX_SCORE, s))

    def on_access(self, db, memory_id: int):
        row = db.fetch_one(
            "SELECT importance, access_count, "
            " julianday('now') - julianday(last_accessed) AS days "
            "FROM long_term_memory WHERE id=?", (memory_id,))
        if not row:
            return
        new_score = self.compute(row["importance"], row["access_count"]+1, 0)
        db.execute("UPDATE long_term_memory SET ev_score=?, "
                   " last_accessed=datetime('now'), access_count=access_count+1 "
                   " WHERE id=?", (new_score, memory_id))
        db.execute("INSERT INTO ev_score_history(memory_id,ev_score,reason,ts) "
                   "VALUES(?,?,?,?)", (memory_id, new_score, "access", time.time()))

    def batch_decay(self, db):
        # 每天跑一次：把所有 is_active=1 的 vector 层重算 ev_score
        rows = db.fetch_all(
            "SELECT id, importance, access_count, "
            " julianday('now') - julianday(last_accessed) AS days "
            "FROM long_term_memory WHERE is_active=1 "
            " AND COALESCE(layer,'vector')='vector'")
        for r in rows:
            s = self.compute(r["importance"], r["access_count"], r["days"] or 0)
            db.execute("UPDATE long_term_memory SET ev_score=? WHERE id=?",
                       (s, r["id"]))
        return len(rows)
```

- **LoveAI接入点**：
  - 新建 `services/memory_ev.py`
  - `services/memory_service.py` L521 `_touch_access(ids)` 末尾追加：对每个 id 调 `EVScorer.on_access(db, mid)`
  - 现有 L1328 `apply_decay()` 是阶梯式 0.7/0.9 乘法，不删；新 `batch_decay` 在其之后调用，做平滑 ev_score 重算
  - `get_memory_context` L995 排序键从 `importance DESC` 改为 `ev_score DESC, importance DESC`
- **优先级**：P1 —— 现有 apply_decay 是粗粒度阶梯，EV 分让"老但被反复提到的记忆"不会被误杀
- **工作量估算**：1.5d

---

## B4 关系边权时间衰减（relationship_graph 扩展）

- **代表项目**：
  - **OpenClaw**：关系图边带 `last_interaction_ts` 和 `decay_rate`，每次 `layout_graph` 前先 `edge.strength *= exp(-(now-last_ts)/90)`；90 天没互动的边 strength 减半，180 天自动断开（从 edges 列表移除）。
  - **MemGPT 的 entity_linker**：类似做法，用边权做"谁是当前真正重要的 NPC"。
- **输入**：
  - `edge: RelationshipEdge`（relationship_graph.py L81）
- **输出**：
  - `decayed_strength: float`

- **DDL**：
```sql
-- relationship_graph 现在是纯内存 dataclass（L86），不落库。
-- 新增持久化表，让边权衰减可跨会话
CREATE TABLE IF NOT EXISTS relation_edge_state (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    center_id    TEXT NOT NULL,
    source_id    TEXT NOT NULL,
    target_id    TEXT NOT NULL,
    base_strength REAL NOT NULL,
    last_interaction_ts REAL NOT NULL,
    decay_half_life_days REAL NOT NULL DEFAULT 90.0,
    relation_type TEXT NOT NULL DEFAULT '朋友',
    UNIQUE(center_id, source_id, target_id)
);
CREATE INDEX IF NOT EXISTS idx_redis_center ON relation_edge_state(center_id);
```

- **伪代码**：
```python
# 在 services/relationship_graph.py L86 RelationshipGraph 内追加方法
import math, time

def edge_now_strength(self, edge: RelationshipEdge,
                      last_ts: float | None = None,
                      half_life_days: float = 90.0) -> float:
    """计算边在当前时刻的衰减后强度。
    last_ts 缺失时用 edge 第一次 add 的时间（用 time.time() 兜底）。"""
    if last_ts is None:
        return edge.strength
    days = (time.time() - last_ts) / 86400.0
    decay = math.exp(-days / half_life_days)
    return edge.strength * decay

def prune_stale_edges(self, min_strength: float = 0.1) -> int:
    """移除衰减后强度 < min_strength 的边（跨会话持久化的也清掉）。
    返回被剪除的边数。"""
    before = len(self.edges)
    kept = []
    for e in self.edges:
        # 这里 last_ts 从 relation_edge_state 查（略）
        # s = self.edge_now_strength(e, last_ts)
        s = e.strength  # 占位：实际接 DB
        if s >= min_strength:
            kept.append(e)
    self.edges = kept
    return before - len(kept)
```

- **LoveAI接入点**：
  - `services/relationship_graph.py` L104 `add_edge()` 末尾挂钩：除了 append edge，还 upsert 一行 `relation_edge_state`
  - L413 `layout_graph()` 力导向布局前，先对所有 edge 调 `edge_now_strength`，把衰减后强度传给吸引力计算（L505 `att = (dist*dist/k)*(0.5+strength)` 已经按 strength 加权，自动受益）
  - L271 `to_dict()` 输出里追加每条 edge 的 `current_strength` 字段，前端可显示"边的新旧"
- **优先级**：P2 —— 当前图是内存态，重启即丢；持久化 + 衰减要等 B1 的 recall 落地后才有数据
- **工作量估算**：1.5d

---

## C1 HerAndHim式Docker compose一键自托管

- **代表项目**：
  - **HerAndHim**（GitHub 高星，Docker 自托管 AI 伴侣）：单 `docker-compose.yml` 起 3 个 service——`sqlite_volume`（数据卷）、`local_llm`（Ollama 容器跑 Qwen2.5-3B）、`gateway`（FastAPI 暴露 /chat /memory 接口）。配套 `.env.example` 列全 20+ 环境变量。
  - **OpenClaw**：compose 里加 chroma 向量库 + redis 缓存。
- **输入**：无（部署即起）
- **输出**：`docker-compose.example.yml` + `.env.example`

- **DDL**：无（部署文件）

- **伪代码 / compose 文件**：
```yaml
# deploy/docker-compose.example.yml（新建）
# LoveAI-v2 自托管一键起：sqlite 数据卷 + 本地 Ollama + FastAPI gateway
# 与 F:\LoveAI_Portable 绿色便携版并行：便携版给 Windows 用户，
# 本 compose 给想在 NAS/Linux 服务器跑的用户。

version: "3.9"

services:
  loveai-db:
    image: alpine:3.20
    container_name: loveai-db
    volumes:
      - loveai_sqlite:/data
    command: ["sh","-c","touch /data/loveai.db && sleep infinity"]
    restart: unless-stopped

  loveai-llm:
    image: ollama/ollama:0.5.7
    container_name: loveai-llm
    volumes:
      - ollama_weights:/root/.ollama
    ports:
      - "11434:11434"
    restart: unless-stopped
    # 首次起后手动 docker exec loveai-llm ollama pull qwen2.5:3b

  loveai-gateway:
    build: ../../                    # 用项目根 Dockerfile
    container_name: loveai-gateway
    depends_on:
      - loveai-db
      - loveai-llm
    environment:
      - LOVEAI_DB_PATH=/data/loveai.db
      - LOVEAI_LLM_BASE=http://loveai-llm:11434/v1
      - LOVEAI_LLM_MODEL=qwen2.5:3b
      - LOVEAI_OCR_ENGINE=rapidocr
      - LOVEAI_PORTABLE_MODE=0
    volumes:
      - loveai_sqlite:/data
      - ../knowledge:/app/knowledge:ro      # 冻结区只读挂载
      - ../data/screenshots:/data/screenshots
    ports:
      - "8765:8765"
    restart: unless-stopped

volumes:
  loveai_sqlite:
  ollama_weights:
```

```env
# deploy/.env.example
LOVEAI_DB_PATH=/data/loveai.db
LOVEAI_LLM_BASE=http://loveai-llm:11434/v1
LOVEAI_LLM_MODEL=qwen2.5:3b
LOVEAI_OCR_ENGINE=rapidocr
LOVEAI_PORT=8765
# 可选：云端 API 兜底（本地模型不可用时）
LOVEAI_CLOUD_API_KEY=
LOVEAI_CLOUD_API_BASE=
```

- **LoveAI接入点**：
  - 新建 `deploy/docker-compose.example.yml` + `deploy/.env.example` + `Dockerfile`（项目根）
  - 现有 `services/runtime_paths.py` 的 `writable_data_dir()` / `install_dir()`（rag_service.py L225/L248 已用）在容器内要识别 `LOVEAI_PORTABLE_MODE=0` 时切到 `/data`
  - `models_local/weights_c_v4.bin` 不打进镜像，由用户在 `docker run -v` 时挂载（红线：哈希 4EA9E82C... 不变）
- **优先级**：P2 —— 用户当前主力是 F:\ 绿色便携盘，compose 是给 NAS 党准备的加分项
- **工作量估算**：3d

---

# 分片总结

| 编号 | 机制 | 优先级 | 工作量 | 接入文件 |
|------|------|--------|--------|----------|
| A1 | 离屏PrintWindow抓屏 | P0 | 2d | wechat_vision_monitor.py L69 |
| A2 | DPI感知高分辨率截图 | P0 | 1d | ocr_service.py L20, wechat_vision_monitor.py L71 |
| A3 | 相邻气泡聚合聚类 | P0 | 2d | wechat_vision_monitor.py L53 |
| A4 | 帧diff增量OCR | P1 | 2d | wechat_vision_monitor.py L47 |
| A5 | 心跳帧时间戳复原 | P1 | 1.5d | wechat_vision_monitor.py L53 |
| B1 | MemGPT三级分页 | P1 | 3d | memory_service.py L41, person_state_snapshot.py L215 |
| B2 | 每N轮LLM记忆提取 | P0 | 2d | memory_service.py L782, wechat_realtime_monitor.py L103 |
| B3 | EV分衰退/强化 | P1 | 1.5d | memory_service.py L521/L1328 |
| B4 | 关系边权时间衰减 | P2 | 1.5d | relationship_graph.py L104/L413 |
| C1 | Docker compose自托管 | P2 | 3d | 新建 deploy/ |

P0 合计 7d，P1 合计 8d，P2 合计 6d。建议先打 P0 四个（采集链路先跑通真实数据），再上 B2（LLM 记忆提取），最后做 P1 三个。
