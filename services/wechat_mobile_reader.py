# -*- coding: utf-8 -*-
"""
E类：手机端读取（ADB 退路）。

本模块把"Windows SQLCipher 走不通时"的手机端退路做实：
  - availability_check        真实探测 adb / 设备连接状态，不再写死 False
  - read_backup              adb backup 拉取微信 .ab（无 root 路线 a）
  - read_root_db             adb root 后直接 pull EnMicroMsg.db / db_storage（路线 b/c，需要 root）
  - read_xposed              通过已安装的 Xposed/LSPosed 模块跨进程取消息（需要 root + Xposed 环境）
  - read_screencast_ocr      screencap 截屏 + OCR 识屏（无 root 兜底路线 d）
  - read_notification_sync   dumpsys notification 抓通知栏新消息（无 root 兜底路线 d）

只读策略：
  - 所有方法在"未检测到 adb / 未连接设备"时优雅返回空 list + 记录 reason，不抛异常。
  - read_root_db 真的会 pull 文件到 out_dir；其他方法默认不做破坏性操作。
  - 详细分档路线见 docs/wechat_adb_fallback_20261030.md。
"""
from __future__ import annotations

import logging
import os
import shutil
import subprocess
import time
from typing import List, Optional

logger = logging.getLogger(__name__)

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUNDLED_ADB = os.path.join(PROJECT_ROOT, "tools", "platform-tools", "adb.exe")
WX_PKG = "com.tencent.mm"
# 微信 4.x 安卓端常见数据库位置（按版本演进）
WX_DB_CANDIDATES = [
    "/data/data/com.tencent.mm/MicroMsg/EnMicroMsg.db",                 # 旧版 3.x
    "/data/data/com.tencent.mm/MicroMsg/db_storage/message/MSG0.db",    # 4.x 拆分库
    "/data/data/com.tencent.mm/MicroMsg/db_storage/contact/contact.db",
    "/data/data/com.tencent.mm/MicroMsg/",
]


class AdbNotFound(RuntimeError):
    pass


def locate_adb(explicit: Optional[str] = None) -> str:
    """按 PATH -> WECHAT_ADB_PATH -> 随包 tools/platform-tools/adb.exe 顺序定位。"""
    if explicit and os.path.isfile(explicit):
        return explicit
    env = os.environ.get("WECHAT_ADB_PATH")
    if env and os.path.isfile(env):
        return env
    found = shutil.which("adb")
    if found:
        return found
    if os.path.isfile(BUNDLED_ADB):
        return BUNDLED_ADB
    raise AdbNotFound(
        "未找到 adb.exe。请安装 Android SDK Platform-Tools，或设置环境变量 "
        f"WECHAT_ADB_PATH 指向 adb.exe，或把 adb.exe 放到 {BUNDLED_ADB}"
    )


class WechatMobileReader:
    def __init__(self, adb_path: Optional[str] = None) -> None:
        self.adb_path: Optional[str]
        try:
            self.adb_path = locate_adb(adb_path)
        except AdbNotFound as e:
            self.adb_path = None
            self._adb_error = str(e)
        else:
            self._adb_error = ""

    # ---------- 底层 adb 调用 ----------
    def _run(self, args: List[str], timeout: int = 30) -> subprocess.CompletedProcess:
        """同步跑 adb 命令，永不抛 FileNotFoundError。"""
        if not self.adb_path:
            raise AdbNotFound(self._adb_error or "adb 未定位")
        cmd = [self.adb_path] + args
        logger.debug("adb exec: %s", cmd)
        return subprocess.run(
            cmd, capture_output=True, text=True,
            timeout=timeout, encoding="utf-8", errors="replace",
        )

    def _list_devices(self) -> List[str]:
        """返回处于 device 就绪态的序列号列表。"""
        try:
            p = self._run(["devices"], timeout=10)
        except (AdbNotFound, subprocess.TimeoutExpired, FileNotFoundError) as e:
            logger.warning("adb devices 失败: %s", e)
            return []
        serials: List[str] = []
        for line in (p.stdout or "").splitlines():
            line = line.strip()
            if not line or line.startswith("List of devices"):
                continue
            parts = line.split()
            if len(parts) >= 2 and parts[1] == "device":
                serials.append(parts[0])
        return serials

    def _shell(self, serial: Optional[str], cmd: str, timeout: int = 15) -> str:
        args = []
        if serial:
            args += ["-s", serial]
        args += ["shell"] + cmd.split()
        try:
            p = self._run(args, timeout=timeout)
            return (p.stdout or "").strip()
        except Exception as e:  # noqa: BLE001
            logger.warning("adb shell %s 失败: %s", cmd, e)
            return ""

    # ---------- 对外接口 ----------
    def availability_check(self) -> dict:
        """真实探测 adb 与设备状态，替代原来的写死 False。"""
        if not self.adb_path:
            return {
                "available": False,
                "reason": f"adb 不可用：{self._adb_error}",
                "adb_path": None,
                "devices": [],
            }
        devs = self._list_devices()
        if not devs:
            return {
                "available": False,
                "reason": "未检测到 adb 设备（adb 已就绪，但手机未连/未授权/USB调试未开）",
                "adb_path": self.adb_path,
                "devices": [],
            }
        # 挑第一台跑 root/微信安装探测，给出更细的档位判断
        s0 = devs[0]
        id_out = self._shell(s0, "id")
        is_root = "uid=0" in id_out
        wx_path = self._shell(s0, f"pm path {WX_PKG}")
        wx_installed = "package:" in wx_path
        return {
            "available": True,
            "reason": f"adb 设备就绪：{len(devs)} 台；root={is_root}；微信已装={wx_installed}",
            "adb_path": self.adb_path,
            "devices": devs,
            "root": is_root,
            "wechat_installed": wx_installed,
        }

    def read_backup(self, serial: Optional[str] = None,
                    out_ab: Optional[str] = None) -> List[dict]:
        """路线 (a)：无 root，用 `adb backup` 把微信整包数据导成 .ab。

        注意：
          - adb backup 需要在手机屏幕上手动点"备份我的数据"按钮（无密码也要点一下）。
          - 现代微信 4.x 很多版本 allowBackup=false，backup 会得到一个几乎空的 .ab。
          - .ab 解开还需要 Android backup extractor (abe.jar)，本方法只负责把 .ab 落到磁盘。
        """
        if not self.adb_path:
            logger.warning("read_backup 跳过：%s", self._adb_error)
            return []
        serial = serial or (self._list_devices() or [None])[0]
        if not serial:
            logger.warning("read_backup：未检测到 adb 设备")
            return []
        out_ab = out_ab or os.path.join(
            PROJECT_ROOT, "_wx_verify", f"wechat_backup_{int(time.time())}.ab")
        os.makedirs(os.path.dirname(out_ab), exist_ok=True)
        # adb backup 需要 -f <file> -apk false -shared false -obb false <pkg>
        cmd = [self.adb_path]
        if serial:
            cmd += ["-s", serial]
        cmd += ["backup", "-f", out_ab, "-noapk", "-noshared", WX_PKG]
        logger.info("启动 adb backup，请在手机屏幕上点'备份我的数据'：%s", cmd)
        try:
            p = self._run(cmd, timeout=300)
        except subprocess.TimeoutExpired:
            logger.warning("adb backup 超时（用户可能没在手机上点确认）")
            return []
        if not os.path.isfile(out_ab) or os.path.getsize(out_ab) < 1024:
            logger.warning("adb backup 产出为空或过小：%s（微信 4.x 大概率 allowBackup=false）",
                           out_ab)
            return []
        return [{
            "type": "adb_backup",
            "path": out_ab,
            "size": os.path.getsize(out_ab),
            "note": "需用 abe.jar 解包后再走微信备份解析；本方法不解析内容",
        }]

    def read_root_db(self, serial: Optional[str] = None,
                     out_dir: Optional[str] = None) -> List[dict]:
        """路线 (b)/(c)：需要 root。adb root 后直接 pull 微信私有数据库。

        路线 b：pull 明文库（旧版微信 + 已 root）。
        路线 c：pull 加密库后，交回 Windows 侧 SQLCipher 离线解密（另一个代理在攻）。
        """
        if not self.adb_path:
            logger.warning("read_root_db 跳过：%s", self._adb_error)
            return []
        serial = serial or (self._list_devices() or [None])[0]
        if not serial:
            logger.warning("read_root_db：未检测到 adb 设备")
            return []
        # root 自检
        id_out = self._shell(serial, "id")
        if "uid=0" not in id_out:
            # 尝试 adb root（userdebug/eng 固件才行）
            try:
                self._run(["-s", serial, "root"], timeout=10)
                time.sleep(2)
            except Exception as e:  # noqa: BLE001
                logger.warning("adb root 失败: %s", e)
            id_out = self._shell(serial, "id")
        if "uid=0" not in id_out:
            logger.warning("read_root_db：当前 shell 非 root（id=%r），无法直接读 /data/data。"
                           "请刷 userdebug 固件或用 su 授权。", id_out)
            return []

        out_dir = out_dir or os.path.join(PROJECT_ROOT, "_wx_verify", "wx_mobile_db")
        os.makedirs(out_dir, exist_ok=True)
        results: List[dict] = []
        for remote in WX_DB_CANDIDATES:
            # 先探测是否存在
            ls = self._shell(serial, f"ls -ld {remote}")
            if "No such file" in ls or not ls:
                continue
            local = os.path.join(out_dir, remote.replace("/", "_").strip("_"))
            try:
                p = self._run(
                    ["-s", serial, "pull", remote, local], timeout=120)
                if os.path.isfile(local) and os.path.getsize(local) > 0:
                    results.append({
                        "type": "root_pull",
                        "remote": remote,
                        "local": local,
                        "size": os.path.getsize(local),
                        "note": "若为加密库，交回 wechat_db_decryptor 走 SQLCipher 离线解密",
                    })
            except Exception as e:  # noqa: BLE001
                logger.warning("pull %s 失败: %s", remote, e)
        return results

    def read_xposed(self, serial: Optional[str] = None) -> List[dict]:
        """需要 root + 已安装 LSPosed 模块（如 wechat-xposed）跨进程 hook 出消息。

        本方法只做"模块是否在线"的探测；真正取数据依赖模块侧暴露的 ContentProvider
        或广播。骨架留好调用点，模块就绪后改 QUERY_URI 即可。
        """
        if not self.adb_path:
            return []
        serial = serial or (self._list_devices() or [None])[0]
        if not serial:
            return []
        # 探测 LSPosed 管理器是否存在
        out = self._shell(serial, "pm path org.lsposed.manager")
        if "package:" not in out:
            logger.info("read_xposed：未检测到 LSPosed 环境，跳过")
            return []
        # TODO: 模块就绪后，这里走 content query --uri content://<authority>/messages
        # 例如: adb shell content query --uri content://com.example.wxhook/messages
        logger.info("read_xposed：LSPosed 在线，但未配置具体 hook 模块 authority，返回空骨架")
        return [{
            "type": "xposed_probe",
            "lsposed_detected": True,
            "note": "LSPosed 在线；接入具体 hook 模块后在此接 content query。",
        }]

    def read_screencast_ocr(self, serial: Optional[str] = None,
                            shots: int = 3, interval: float = 1.5) -> List[dict]:
        """路线 (d) 无 root 兜底：screencap 截屏 -> pull -> 交给本地 OCR。

        这里只负责"截屏 + pull"，OCR 文本解析由 services/ocr_service 完成（避免本类
        硬依赖 PIL/pytesseract）。返回每张截图的本地路径。
        """
        if not self.adb_path:
            return []
        serial = serial or (self._list_devices() or [None])[0]
        if not serial:
            return []
        out_dir = os.path.join(PROJECT_ROOT, "_wx_verify", "wx_screencap")
        os.makedirs(out_dir, exist_ok=True)
        results: List[dict] = []
        for i in range(shots):
            remote_png = f"/sdcard/loveai_wx_shot_{i}.png"
            local_png = os.path.join(out_dir, f"shot_{int(time.time())}_{i}.png")
            self._shell(serial, f"screencap -p {remote_png}")
            try:
                self._run(["-s", serial, "pull", remote_png, local_png], timeout=30)
                self._shell(serial, f"rm -f {remote_png}")
            except Exception as e:  # noqa: BLE001
                logger.warning("screencap pull 失败: %s", e)
                continue
            if os.path.isfile(local_png) and os.path.getsize(local_png) > 0:
                results.append({
                    "type": "screencap",
                    "path": local_png,
                    "size": os.path.getsize(local_png),
                    "note": "交 ocr_service 识别微信聊天界面文本",
                })
            time.sleep(interval)
        return results

    def read_notification_sync(self, serial: Optional[str] = None) -> List[dict]:
        """路线 (d)：通过 dumpsys notification 抓微信通知栏新消息（无 root 可读）。

        局限：只能拿到"最近弹过通知"的消息，用户已读/已收起通知的拿不到；
        且需要在手机上允许"通知访问"或直接用 dumpsys（shell 默认可看）。
        """
        if not self.adb_path:
            return []
        serial = serial or (self._list_devices() or [None])[0]
        if not serial:
            return []
        out = self._shell(serial, f"dumpsys notification --noredact | grep -A2 {WX_PKG}",
                          timeout=20)
        if not out:
            return []
        # 粗解析：每行含 android.title / android.text 即视为一条通知文本
        records: List[dict] = []
        cur: dict = {}
        for ln in out.splitlines():
            ln = ln.strip()
            if "android.title" in ln:
                cur["title"] = ln.split("=", 1)[-1].strip()
            elif "android.text" in ln:
                cur["text"] = ln.split("=", 1)[-1].strip()
                if cur.get("text"):
                    records.append({"type": "notification", **cur})
                cur = {}
        return records

    def import_chats(self) -> list:
        """对外聚合入口：按权限从高到低尝试，谁先出数据用谁。"""
        merged: List[dict] = []
        merged += self.read_root_db()       # b/c：要 root，能拿纯文本库
        if not merged:
            merged += self.read_backup()    # a：无 root backup
        if not merged:
            merged += self.read_xposed()    # root+Xposed
        if not merged:
            merged += self.read_notification_sync()  # d：通知栏
        if not merged:
            merged += self.read_screencast_ocr()     # d：投屏 OCR
        return merged
