"""verify_named_pipe.py - 独立验证 named pipe 本地回环链路（监工亲自验证用）
单进程双线程：server 生成 JPEG 测试帧写 pipe，client 读 pipe 解码。
所有日志同时输出到 stderr 和本地文件，保证可审计。
"""
import threading, time, io, sys, struct
from PIL import Image, ImageDraw
import win32pipe, win32file, pywintypes
from pathlib import Path

LOG_PATH = str(Path(__file__).resolve().parents[3] / "services" / "loveai_gpt" / "python" / "named_pipe_verify.log")

def log(m):
    line = "[%s] %s" % (time.strftime("%H:%M:%S"), m)
    print(line, file=sys.stderr, flush=True)
    with open(LOG_PATH, "a", encoding="utf-8") as f:
        f.write(line + "\n")

PIPE_NAME = r"\\.\pipe\LoveAI_rdp_verify"
STOP = threading.Event()
results = {"frames": 0}

def server():
    try:
        pipe = win32pipe.CreateNamedPipe(
            PIPE_NAME, win32pipe.PIPE_ACCESS_DUPLEX,
            win32pipe.PIPE_TYPE_MESSAGE | win32pipe.PIPE_READMODE_MESSAGE | win32pipe.PIPE_WAIT,
            1, 65536, 65536, 0, None)
        log("[server] pipe created, waiting client...")
        win32pipe.ConnectNamedPipe(pipe, None)
        log("[server] client connected")
        n = 0
        while not STOP.is_set():
            img = Image.new("RGB", (320, 200), (40, 80, 120))
            d = ImageDraw.Draw(img)
            d.text((10, 10), "LoveAI verify " + str(n), fill=(255, 255, 255))
            buf = io.BytesIO()
            img.save(buf, format="JPEG", quality=60)
            data = buf.getvalue()
            win32file.WriteFile(pipe, struct.pack("<I", len(data)) + data)
            n += 1
            if n % 20 == 0:
                log("[server] wrote frame %d: %d bytes" % (n, len(data)))
            time.sleep(0.1)
    except pywintypes.error as e:
        log("[server] error: %s" % e)
    finally:
        try:
            win32file.CloseHandle(pipe)
        except Exception:
            pass

def client():
    try:
        pipe = win32file.CreateFile(
            PIPE_NAME, win32file.GENERIC_READ | win32file.GENERIC_WRITE,
            0, None, win32file.OPEN_EXISTING, 0, None)
        win32pipe.SetNamedPipeHandleState(pipe, win32pipe.PIPE_READMODE_MESSAGE, None, None)
        log("[client] connected")
        n = 0
        while not STOP.is_set():
            hdr = b""
            while len(hdr) < 4:
                hr, d = win32file.ReadFile(pipe, 4 - len(hdr))
                hdr += d
            (sz,) = struct.unpack("<I", hdr)
            body = b""
            while len(body) < sz:
                hr, d = win32file.ReadFile(pipe, sz - len(body))
                body += d
            img = Image.open(io.BytesIO(body))
            n += 1
            if n % 20 == 0:
                log("[client] decoded frame %d: %s %d bytes" % (n, str(img.size), sz))
        results["frames"] = n
        log("[client] total decoded frames: %d" % n)
    except pywintypes.error as e:
        log("[client] error: %s" % e)

if __name__ == "__main__":
    # 清空旧日志
    open(LOG_PATH, "w", encoding="utf-8").close()
    log("=== named pipe 本地回环验证开始 ===")
    ts = threading.Thread(target=server, daemon=True)
    tc = threading.Thread(target=client, daemon=True)
    ts.start()
    time.sleep(0.5)
    tc.start()
    time.sleep(5)
    STOP.set()
    time.sleep(1)
    log("=== 验证结束：client 成功解码 %d 帧（详细日志见 named_pipe_verify.log）===" % results["frames"])
