# -*- coding: utf-8 -*-
"""
wechat_db_export.py — 微信数据库查看器（通宵活C 真实实现）

流程：
  ① 自动探测微信数据目录：环境变量/常见路径（WeChat Files / Documents / AppData）
  ② 探测密钥 cor.config：WeChat Files\\<wxid>\\config\\cor.config（微信 3.x+ 加密密钥）
  ③ 只读 sqlite3（uri mode=ro）打开 MSG.db / 消息库，导出最近 N 条
     {sender, time, text} → data\\wechat_export_sample.jsonl + 统计
  ④ 无库/库加密/无密钥 → 优雅降级写日志，不崩、不造假样本

运行：
  python wechat_db_export.py            # 默认导出最近 20 条
  python wechat_db_export.py -n 100     # 指定条数
  python wechat_db_export.py --probe    # 只探测环境不导出
"""
import argparse
import json
import logging
import os
import sqlite3
import sys
import traceback
from datetime import datetime, timezone
from pathlib import Path

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("wechat_db_export")

PROJ = Path(r"F:\LoveAI_Portable\LoveAI-v2")
OUT = PROJ / "data" / "wechat_export_sample.jsonl"
LOG = PROJ / "logs" / "wechat_db_export_out.txt"


def probe_wechat_roots() -> list:
    """候选微信数据根目录（按存在性排序返回）

    覆盖：Documents 默认路径（3.x WeChat Files / 4.x xwechat_files）、
    AppData WMPF、F:/D:/E: 迁移根，以及自动扫描各盘根目录下
    xwechat_files / WeChat Files（防止漏盘，如 E:\\xwechat_files 自定义路径）。
    """
    cands = []
    home = Path.home()
    for p in [
        home / "Documents" / "xwechat_files",          # 微信4.x 默认数据目录（直接在Documents下，无WeChat Files层）
        home / "Documents" / "WeChat Files",           # 微信3.x 默认
        home / "Documents" / "WeChat Files" / "xwechat_files",
        home / "AppData" / "Roaming" / "Tencent" / "WeChat" / "XPlugin" / "Plugins" / "WMPF" / "wxdata",
        Path(r"F:\WeChat Files"),
        Path(r"D:\WeChat Files"),
        Path(r"F:\xwechat_files"),                    # 迁移后可能的位置
        Path(r"D:\xwechat_files"),
        Path(r"E:\xwechat_files"),                    # 2026-10-28 实测：用户自定义数据根在 E 盘
        Path(r"E:\WeChat Files"),
    ]:
        cands.append(p)
    # 自动发现：扫描常见盘根目录下的 xwechat_files / WeChat Files
    for drv in ("C:", "D:", "E:", "F:"):
        try:
            base = Path(drv + "\\")
            for sub in ("xwechat_files", "WeChat Files"):
                q = base / sub
                if q.exists() and q not in cands:
                    cands.append(q)
        except Exception:
            continue
    return [p for p in cands if p.exists()]


def find_config_dir(roots: list) -> Path | None:
    """在 WeChat Files 下找 <wxid>/config/cor.config（微信 3.x+ 加密密钥）"""
    for root in roots:
        try:
            for acc in root.iterdir():
                cfg = acc / "config" / "cor.config"
                if cfg.exists():
                    return cfg
        except Exception:
            continue
    return None


def find_key_info(roots: list) -> list:
    """微信 4.x 登录密钥库：<root>/all_users/login/<wxid>/key_info.db

    返回 [(key_info_path, wxid, rows)]；rows>0 即该账号存在有效登录密钥
    （LoginKeyInfoTable 明文 SQLite，含 32 字节 DB 密钥的 protobuf）。
    """
    found = []
    for root in roots:
        login = root / "all_users" / "login"
        if not login.is_dir():
            continue
        try:
            for acc in login.iterdir():
                if not acc.is_dir():
                    continue
                kf = acc / "key_info.db"
                if not kf.is_file():
                    continue
                rows = 0
                try:
                    con = sqlite3.connect(f"file:{kf.as_posix()}?mode=ro", uri=True, timeout=3)
                    cur = con.cursor()
                    cur.execute("SELECT COUNT(*) FROM LoginKeyInfoTable")
                    rows = cur.fetchone()[0]
                    con.close()
                except Exception:
                    rows = -1  # 库存在但不可读（异常）
                found.append({"path": str(kf), "wxid": acc.name, "rows": rows})
        except Exception:
            continue
    return found


def find_msg_db(roots: list) -> list:
    """找消息库：微信 3.x <wxid>/Msg/*.db；微信 4.x <wxid>/db_storage/message/*.db"""
    dbs = []
    for root in roots:
        try:
            for acc in root.iterdir():
                if not acc.is_dir():
                    continue
                for msgdir_name in ("Msg", "db_storage/message"):
                    msgdir = acc / msgdir_name
                    if not msgdir.is_dir():
                        continue
                    for f in msgdir.iterdir():
                        if f.is_file() and f.suffix.lower() == ".db":
                            dbs.append(f)
        except Exception:
            continue
    return dbs


def export_from_db(db_path: Path, n: int) -> tuple:
    """只读打开库并导出最近 n 条消息。返回 (records, stats)

    微信 2.x 结构：Message/Contact 表（未加密老版本可直接读）。
    微信 3.x+ 为 SQLCipher 加密：标准 sqlite3 打开抛异常 → 降级。
    """
    uri = f"file:{db_path.as_posix()}?mode=ro"
    conn = sqlite3.connect(uri, uri=True, timeout=5)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    # 探测表结构
    cur.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = {r[0] for r in cur.fetchall()}
    records = []
    stats = {"db": str(db_path), "tables": sorted(tables)[:10]}
    if {"Message", "Contact"}.issubset(tables):
        try:
            cur.execute("""
                SELECT m.msgId, m.localId, c.userName, c.remark, m.createTime, m.content
                FROM Message m LEFT JOIN Contact c ON m.talker=c.userName
                ORDER BY m.createTime DESC LIMIT ?
            """, (n,))
            for row in cur.fetchall():
                records.append({
                    "sender": row["remark"] or row["userName"] or "unknown",
                    "time": datetime.fromtimestamp(int(row["createTime"]) / 1000,
                                                  tz=timezone.utc).isoformat() if row["createTime"] else None,
                    "text": (row["content"] or "")[:500],
                })
        except sqlite3.Error as e:
            raise RuntimeError(f"Message/Contact 读取失败: {e}")
    elif "msg" in tables or any(t.lower().startswith("msg") for t in tables):
        # 3.x 未加密兜底：尝试常见列名
        try:
            cols = [r[1] for r in cur.execute("PRAGMA table_info(msg)" if "msg" in tables else
                                              "PRAGMA table_info(" + next(t for t in tables if t.lower().startswith("msg")) + ")")]
            cur.execute("SELECT * FROM " + ("msg" if "msg" in tables else
                                            next(t for t in tables if t.lower().startswith("msg"))) +
                        " ORDER BY rowid DESC LIMIT ?", (n,))
            for row in cur.fetchall():
                d = dict(zip(cols, row))
                records.append({
                    "sender": str(d.get("talker") or d.get("sender") or d.get("from") or "unknown"),
                    "time": str(d.get("createTime") or d.get("time") or "")[:40],
                    "text": str(d.get("content") or d.get("text") or "")[:500],
                })
        except sqlite3.Error as e:
            raise RuntimeError(f"msg 表读取失败: {e}")
    else:
        raise RuntimeError(f"未知表结构: {sorted(tables)[:10]}")
    conn.close()
    stats["exported"] = len(records)
    return records, stats


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("-n", type=int, default=20, help="导出最近 N 条（默认 20）")
    ap.add_argument("--probe", action="store_true", help="只探测环境不导出")
    args = ap.parse_args()

    log_lines = []
    def log(msg):
        logger.info(msg)
        log_lines.append(msg)

    log("=== wechat_db_export 运行开始 ===")
    roots = probe_wechat_roots()
    log(f"探测微信数据根目录：{len(roots)} 个存在 {[str(r) for r in roots]}")

    cfg = find_config_dir(roots)
    if cfg:
        log(f"找到 cor.config（微信3.x 密钥）：{cfg}")
        # 密钥本身是 SQLCipher 的 key（32字节 hex），导出脚本不落盘不打印
    else:
        log("未找到 cor.config（微信3.x 密钥不可得；继续探测微信4.x key_info）")

    keys = find_key_info(roots)
    if keys:
        for k in keys:
            log(f"微信4.x 登录密钥库：wxid={k['wxid']} rows={k['rows']} → {k['path']}")
    else:
        log("未找到微信4.x key_info.db（登录密钥不可得）")

    dbs = find_msg_db(roots)
    log(f"找到消息库：{len(dbs)} 个 {[str(d) for d in dbs]}")
    enc = 0
    for db in dbs:
        try:
            with open(db, "rb") as fh:
                hdr = fh.read(16)
            if not hdr.startswith(b"SQLite format 3"):
                enc += 1
        except Exception:
            pass
    if dbs:
        log(f"加密判定：{enc}/{len(dbs)} 个库非明文（SQLCipher 加密，标准 sqlite3 不可读）")

    if args.probe:
        print("\n".join(log_lines))
        return 0

    if not dbs:
        log("【优雅降级】未找到任何微信消息库：不导出、不崩、无伪造样本")
        OUT.parent.mkdir(parents=True, exist_ok=True)
        with open(LOG, "w", encoding="utf-8") as f:
            f.write("\n".join(log_lines) + "\n")
        print(json.dumps({"ok": False, "reason": "no_msg_db",
                          "probed_roots": [str(r) for r in roots]}, ensure_ascii=False, indent=1))
        return 0

    # 尝试逐个打开
    records = []
    last_err = None
    for db in dbs:
        try:
            recs, stats = export_from_db(db, args.n)
            log(f"成功导出 {db}：{len(recs)} 条（表 {stats['tables']}）")
            records.extend(recs)
        except sqlite3.DatabaseError as e:
            last_err = f"库加密或格式不支持（{db}）: {e}"
            log(f"【降级】{last_err}")
        except Exception as e:
            last_err = f"{db}: {e}"
            log(f"【降级】{last_err}")

    OUT.parent.mkdir(parents=True, exist_ok=True)
    if records:
        seen = set()
        uniq = []
        for r in records:
            k = (r["sender"], r["time"], r["text"])
            if k not in seen:
                seen.add(k)
                uniq.append(r)
        with open(OUT, "w", encoding="utf-8", newline="\n") as f:
            for r in uniq:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
        summary = {"ok": True, "exported": len(uniq), "file": str(OUT),
                   "dup_dropped": len(records) - len(uniq),
                   "sample": uniq[:2] if uniq else []}
        log(f"导出完成：{len(uniq)} 条（去重 {len(records) - len(uniq)} 条）→ {OUT}")
    else:
        summary = {"ok": False, "exported": 0,
                   "reason": last_err or "无可用消息库"}
        log(f"最终：0 条导出（{last_err or '无可用消息库'}）——不伪造样本")

    with open(LOG, "w", encoding="utf-8") as f:
        f.write("\n".join(log_lines) + "\n")
    print(json.dumps(summary, ensure_ascii=False, indent=1))
    return 0 if records else 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception:
        logger.error("wechat_db_export 异常:\n%s", traceback.format_exc())
        raise SystemExit(1)
