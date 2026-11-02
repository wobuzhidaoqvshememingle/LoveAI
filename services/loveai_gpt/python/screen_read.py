"""screen_read.py - 三级 fallback 调度"""
import sys, os

PROJ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PROJ)

def screen_read():
    """三级 fallback: UI树 -> OCR -> 图像匹配"""
    result = {"sender": "", "preview": "", "method": ""}

    # 第一级: UIAutomation
    try:
        from ui_tree import find_wechat, read_session_list
        win = find_wechat()
        if win:
            sessions = read_session_list(win)
            if sessions:
                result["sender"] = sessions[0]
                result["preview"] = sessions[0][:20]
                result["method"] = "uia"
                return result
    except Exception as e:
        print(f"[screen_read] uia failed: {e}")

    # 第二级: OCR（真实实现：前台窗口抓屏 + RapidOCR，2026-10-27 通宵接上）
    try:
        import ctypes
        from vision_collector import WeChatVisionCollector

        vc = WeChatVisionCollector()
        user32 = ctypes.windll.user32
        hwnd = user32.GetForegroundWindow()
        if not hwnd:
            raise RuntimeError("no foreground window")
        img = vc.capture_bgr(int(hwnd))
        if img.size == 0:
            raise RuntimeError("capture_bgr empty")

        from rapidocr_onnxruntime import RapidOCR
        ocr = RapidOCR()
        out, _ = ocr(img)
        if not out:
            result["method"] = "ocr"
            result["preview"] = "(ocr no text)"
            return result
        text = "".join(line[1] for line in out if len(line) >= 2)
        result["method"] = "ocr"
        result["preview"] = text[:20]
        return result
    except Exception as e:
        print(f"[screen_read] ocr failed: {e}")

    # 第三级: 图像匹配（真实实现：前台窗口红点徽标检测，2026-10-27 通宵接上）
    try:
        import ctypes
        from vision_collector import WeChatVisionCollector, detect_red_badge

        vc = WeChatVisionCollector()
        hwnd = ctypes.windll.user32.GetForegroundWindow()
        if hwnd:
            img = vc.capture_bgr(int(hwnd))
            if img.size:
                badges = detect_red_badge(img)
                if badges:
                    result["method"] = "image_match"
                    result["sender"] = f"badge@{badges[0][0]},{badges[0][1]}"
                    result["preview"] = f"{len(badges)} 个未读红点"
                    return result
        result["method"] = "image_match"
        result["preview"] = "(no red badge detected)"
        return result
    except Exception as e:
        print(f"[screen_read] image_match failed: {e}")

    result["method"] = "image_match"
    result["preview"] = "(image match not implemented)"
    return result

if __name__ == "__main__":
    r = screen_read()
    print(f"[screen_read] method={r['method']} sender={r['sender']} preview={r['preview']}")
