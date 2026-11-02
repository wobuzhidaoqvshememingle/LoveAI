# -*- coding: utf-8 -*-
"""权限演练 #22：只读探测「全进程内存 dump 读取」链路的每一步权限。

逐步如实记录到 _wx_verify\\drill_dump_perm_out.txt：
  1. Weixin.exe 是否在跑（列出全部 PID）
  2. 选主窗口 PID（复用 key_controller.find_main_wechat_pid，只读）
  3. 当前是否管理员 / SeDebugPrivilege 是否启用
  4. OpenProcess(PROCESS_VM_READ | PROCESS_QUERY_INFORMATION) 成败 + 错误码
  5. EnumProcessModules 成败 + 错误码（psapi）
  6. ReadProcessMemory 一段（从主模块基址读 64 字节）成败 + 错误码 + 读到字节数

红线：不注入、不写微信目录、不写盘任何密钥；权限不够只记录错误码，不硬试、不提权。
"""
import os
import sys
import ctypes
from ctypes import wintypes

ROOT = r"F:\LoveAI_Portable\LoveAI-v2"
sys.path.insert(0, os.path.join(ROOT, ".venv", "Lib", "site-packages"))
sys.path.insert(0, ROOT)
os.chdir(ROOT)

OUT = os.path.join(ROOT, "_wx_verify", "drill_dump_perm_out.txt")
lines = []


def log(s: str = "") -> None:
    print(s)
    lines.append(s)


PROCESS_VM_READ = 0x0010
PROCESS_QUERY_INFORMATION = 0x0400
LIST_MODULES = 0x0008  # psapi EnumProcessModules 需要


class LUID(ctypes.Structure):
    # ctypes.wintypes 在 3.14 已无 LUID，本地定义
    _fields_ = [("LowPart", wintypes.DWORD), ("HighPart", wintypes.LONG)]


def main() -> int:
    log("=" * 72)
    log("权限演练 #22：Weixin.exe 内存 dump 读取权限逐步探测")
    log("=" * 72)

    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    psapi = ctypes.WinDLL("psapi", use_last_error=True)
    advapi32 = ctypes.WinDLL("advapi32", use_last_error=True)

    # 64 位原型，避免指针被当 32 位 int 溢出
    kernel32.OpenProcess.restype = wintypes.HANDLE
    kernel32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    kernel32.ReadProcessMemory.restype = wintypes.BOOL
    kernel32.ReadProcessMemory.argtypes = [
        wintypes.HANDLE, ctypes.c_void_p, ctypes.c_void_p,
        ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
    psapi.EnumProcessModules.restype = wintypes.BOOL
    psapi.EnumProcessModules.argtypes = [
        wintypes.HANDLE, ctypes.POINTER(wintypes.HMODULE),
        wintypes.DWORD, ctypes.POINTER(wintypes.DWORD)]
    psapi.GetModuleBaseNameW.restype = wintypes.DWORD
    psapi.GetModuleBaseNameW.argtypes = [
        wintypes.HANDLE, wintypes.HMODULE, wintypes.LPWSTR, wintypes.DWORD]

    # ---- Step1: 枚举微信进程 ----
    log("\n[Step1] 枚举 Weixin.exe / WeChat.exe / WeChatAppEx.exe")
    import psutil
    wx = []
    for p in psutil.process_iter(["pid", "name", "exe"]):
        nm = (p.info.get("name") or "").lower()
        if nm in ("weixin.exe", "wechat.exe", "wechatappex.exe"):
            wx.append((p.info["pid"], p.info.get("name") or "", p.info.get("exe") or ""))
            log("  命中 pid=%-6d name=%-16s exe=%s" % (p.info["pid"], p.info.get("name"),
                                                      p.info.get("exe")))
    main_pids = [w for w in wx if w[1].lower() in ("weixin.exe", "wechat.exe")]
    log("  主进程(Weixin/WeChat.exe)数量 = %d" % len(main_pids))
    if not main_pids:
        log("  >> 微信未运行：后续 OpenProcess/ReadProcessMemory 全部跳过（如实记录）。")
        _flush()
        return 0

    # ---- Step2: 选主窗口 PID ----
    log("\n[Step2] 选主窗口 PID（find_main_wechat_pid，只读枚举窗口）")
    try:
        from services.wechat_key_controller import find_main_wechat_pid
        target = find_main_wechat_pid()
        log("  find_main_wechat_pid() -> %s" % target)
    except Exception as e:  # noqa: BLE001
        log("  find_main_wechat_pid 异常(%s)，回退用第一个主进程 pid=%d" % (e, main_pids[0][0]))
        target = main_pids[0][0]
    if target is None:
        target = main_pids[0][0]
    log("  目标 PID = %d" % target)

    # ---- Step3: 管理员 / SeDebugPrivilege ----
    log("\n[Step3] 当前进程权限画像")
    try:
        is_admin = bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:  # noqa: BLE001
        is_admin = False
    log("  IsUserAnAdmin() = %s" % is_admin)

    # 查 SeDebugPrivilege 是否启用
    class LUID_AND_ATTRIBUTES(ctypes.Structure):
        _fields_ = [("Luid", LUID), ("Attributes", wintypes.DWORD)]

    se_debug_on = False
    hToken = wintypes.HANDLE()
    if advapi32.OpenProcessToken(kernel32.GetCurrentProcess(), 0x0008,
                                 ctypes.byref(hToken)):  # TOKEN_QUERY
        luid = LUID()
        if advapi32.LookupPrivilegeValueW(None, "SeDebugPrivilege", ctypes.byref(luid)):
            needed = wintypes.DWORD(0)
            advapi32.GetTokenInformation(hToken, 3, None, 0, ctypes.byref(needed))
            if needed.value:
                buf = (ctypes.c_byte * needed.value)()
                if advapi32.GetTokenInformation(hToken, 3, buf, needed.value,
                                                ctypes.byref(needed)):
                    cnt = wintypes.DWORD.from_buffer(buf).value
                    esz = ctypes.sizeof(LUID) + ctypes.sizeof(wintypes.DWORD)
                    base = ctypes.addressof(buf) + ctypes.sizeof(wintypes.DWORD)
                    for i in range(cnt):
                        la = LUID_AND_ATTRIBUTES.from_address(base + i * esz)
                        if (la.Luid.LowPart == luid.LowPart
                                and la.Luid.HighPart == luid.HighPart):
                            se_debug_on = bool(la.Attributes & 0x2)  # SE_PRIVILEGE_ENABLED
        kernel32.CloseHandle(hToken)
    log("  SeDebugPrivilege 已启用 = %s" % se_debug_on)

    # ---- Step4: OpenProcess(PROCESS_VM_READ | PROCESS_QUERY_INFORMATION) ----
    log("\n[Step4] OpenProcess(PROCESS_VM_READ|PROCESS_QUERY_INFORMATION) pid=%d" % target)
    h = kernel32.OpenProcess(PROCESS_VM_READ | PROCESS_QUERY_INFORMATION, False, target)
    err = ctypes.get_last_error()
    if not h:
        log("  >> OpenProcess 失败 handle=NULL err=%d" % err)
        log("  >> 权限不足，后续 EnumProcessModules / ReadProcessMemory 不再硬试。")
        _flush()
        return 0
    log("  >> OpenProcess 成功 handle=0x%x" % int(h))

    try:
        # ---- Step5: EnumProcessModules ----
        log("\n[Step5] EnumProcessModules（psapi）取主模块基址")
        arr = (wintypes.HMODULE * 1024)()
        needed = wintypes.DWORD(0)
        ok = psapi.EnumProcessModules(h, arr, ctypes.sizeof(arr), ctypes.byref(needed))
        err5 = ctypes.get_last_error()
        if not ok:
            log("  >> EnumProcessModules 失败 ok=%s err=%d（可能需要 LIST_MODULES 权限）"
                % (ok, err5))
            base = 0
        else:
            nmods = needed.value // ctypes.sizeof(wintypes.HMODULE)
            base = int(arr[0])
            modname = ctypes.create_unicode_buffer(260)
            psapi.GetModuleBaseNameW(h, arr[0], modname, 260)
            log("  >> EnumProcessModules 成功，模块数=%d，主模块=%s base=0x%x"
                % (nmods, modname.value, base))

        # ---- Step6: ReadProcessMemory 一段 ----
        log("\n[Step6] ReadProcessMemory 从主模块基址读 64 字节")
        if not base:
            log("  >> 无基址，跳过 ReadProcessMemory。")
        else:
            buf = (ctypes.c_char * 64)()
            read = ctypes.c_size_t(0)
            ok6 = kernel32.ReadProcessMemory(h, ctypes.c_void_p(base), buf, 64,
                                             ctypes.byref(read))
            err6 = ctypes.get_last_error()
            if not ok6:
                log("  >> ReadProcessMemory 失败 ok=%s err=%d（未读到任何字节）" % (ok6, err6))
            else:
                head = bytes(buf.raw[:min(16, read.value)])
                log("  >> ReadProcessMemory 成功，读到 %d 字节，前16字节=%s"
                    % (read.value, head.hex()))
                log("  >> 判定：具备只读读取微信进程内存的能力（不注入、不改写）。")
    finally:
        kernel32.CloseHandle(h)
        log("\n  已 CloseHandle(hProcess)。演练结束。")

    _flush()
    return 0


def _flush() -> None:
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("\n[已写入] %s" % OUT)


if __name__ == "__main__":
    sys.exit(main())
