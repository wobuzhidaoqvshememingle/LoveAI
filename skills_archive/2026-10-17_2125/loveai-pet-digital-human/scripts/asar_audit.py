#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""asar 体检器（只读，不改任何文件）

功能：
  1) 解析 asar header（Chromium Pickle 布局），枚举全部条目
  2) 逐条目校验 integrity（SHA256：整体 hash + 逐 block）
  3) --snapshot  导出条目级快照（path/offset/size/unpacked/integrity），用于"条目级 diff=0"比对
  4) --extract   抽取指定条目载荷到文件
  5) --defectb   在 digital-human/SMOKE_TEST.md 与 VERIFICATION.md 里探测 '#' 等长填充段

用法：
  python asar_audit.py --asar <app.asar> [--snapshot out.json] [--extract <entry> <out>] [--defectb] [--json out.json]
退出码：0 体检完成（integrity_bad 可能非 0，看输出）；2 解析失败；3 条目不存在；4 读文件失败
"""
import argparse
import hashlib
import json
import os
import struct
import sys

TARGETS = ["renderer/js/app.js", "digital-human/SMOKE_TEST.md", "digital-human/VERIFICATION.md"]


def read_header(f):
    """asar 头 = Chromium Pickle，实测布局（本机 263,117,156 B 包）：
      [0:4]   = 4                （sizePickle 的 payload 长度）
      [4:8]   = jlen             （header Pickle 总长，实测 930520）
      [8:12]  = payload_size     （实测 930516 = 4 + 字符串对齐后长度）
      [12:16] = str_len          （JSON 字节数，实测 930511）
      [16:16+str_len] = JSON 文本
      数据区起点 base = 8 + jlen（实测 930528）
    """
    f.seek(0)
    head = f.read(8)
    if len(head) != 8:
        raise ValueError("文件太小，不是 asar")
    v0, jlen = struct.unpack("<II", head)
    if v0 != 4:
        raise ValueError("asar 头校验失败：前 4 字节应为 4，实为 %d" % v0)
    hb = f.read(jlen)
    if len(hb) != jlen:
        raise ValueError("header 被截断：需 %d 字节，实读 %d" % (jlen, len(hb)))
    payload_size, str_len = struct.unpack("<II", hb[:8])
    if str_len > jlen:
        raise ValueError("header 内 str_len 非法：%d > %d" % (str_len, jlen))
    raw = hb[8:8 + str_len]
    text = raw.decode("utf-8")
    return json.loads(text), 8 + jlen, text


def walk(node, prefix=""):
    out = []
    for name, child in (node.get("files") or {}).items():
        p = prefix + "/" + name
        if "files" in child:
            out.extend(walk(child, p))
        else:
            out.append((p.lstrip("/"), child))
    return out


def get_entry(header, entry):
    cur = header
    parts = entry.split("/")
    for i, part in enumerate(parts):
        files = cur.get("files") or {}
        if part not in files:
            return None
        cur = files[part]
    return cur


def entry_bytes(f, base, e):
    if e.get("unpacked"):
        return None
    blocks = e.get("blocks")
    if blocks:
        buf = bytearray()
        for blk in blocks:
            f.seek(base + int(blk["offset"]))
            buf += f.read(int(blk["size"]))
        return bytes(buf)
    off = e.get("offset")
    if off is None:
        return None
    f.seek(base + int(off))
    return f.read(int(e.get("size", 0)))


def sha_block(f, base, off, size):
    f.seek(base + int(off))
    return hashlib.sha256(f.read(int(size))).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--asar", required=True)
    ap.add_argument("--snapshot")
    ap.add_argument("--extract", nargs=2, metavar=("ENTRY", "OUT"))
    ap.add_argument("--defectb", action="store_true")
    ap.add_argument("--json")
    args = ap.parse_args()

    try:
        f = open(args.asar, "rb")
    except OSError as ex:
        print("读文件失败：%s" % ex)
        return 4

    try:
        header, base, text = read_header(f)
    except Exception as ex:
        print("解析失败：%s" % ex)
        f.close()
        return 2

    entries = walk(header)
    report = {
        "asar": args.asar,
        "bytes": os.path.getsize(args.asar),
        "header_json_len": len(text),
        "data_base": base,
        "entries_total": len(entries),
        "entries_unpacked": 0,
        "integrity_present": 0,
        "integrity_bad": 0,
        "integrity_bad_list": [],
        "targets": {},
        "defectb": None,
    }

    snap = {}
    for path, e in entries:
        snap[path] = {
            "offset": e.get("offset"),
            "size": e.get("size"),
            "unpacked": bool(e.get("unpacked")),
            "integrity": (e.get("integrity") or {}).get("hash"),
            "blocks": len(e.get("blocks") or []),
        }

        if e.get("unpacked"):
            report["entries_unpacked"] += 1

    # integrity 校验
    for path, e in entries:
        it = e.get("integrity")
        if not it:
            continue
        report["integrity_present"] += 1
        blocks = e.get("blocks")
        if blocks:
            bad = False
            for i, blk in enumerate(blocks):
                got = sha_block(f, base, blk["offset"], blk["size"])
                want = (it.get("blocks") or [None] * (i + 1))[i] if it.get("blocks") else None
                if want and got.lower() != str(want).lower():
                    bad = True
            if bad:
                report["integrity_bad"] += 1
                report["integrity_bad_list"].append(path)
        else:
            if e.get("unpacked"):
                continue
            data = entry_bytes(f, base, e)
            if data is None:
                continue
            got = hashlib.sha256(data).hexdigest()
            want = str(it.get("hash") or "").lower()
            if want and got != want:
                report["integrity_bad"] += 1
                report["integrity_bad_list"].append(path)

    # 目标条目
    for t in TARGETS:
        e = get_entry(header, t)
        if not e:
            report["targets"][t] = None
            continue
        info = {
            "size": e.get("size"),
            "offset": e.get("offset"),
            "blocks": len(e.get("blocks") or []),
            "integrity_hash": (e.get("integrity") or {}).get("hash"),
            "unpacked": bool(e.get("unpacked")),
        }
        data = entry_bytes(f, base, e)
        if data is not None:
            info["sha256_actual"] = hashlib.sha256(data).hexdigest()
            info["integrity_ok"] = (info["sha256_actual"] == str(info["integrity_hash"]).lower())
        report["targets"][t] = info

    # 缺陷B 标记：'#' 等长填充段
    if args.defectb:
        res = {}
        for t in ["digital-human/SMOKE_TEST.md", "digital-human/VERIFICATION.md"]:
            e = get_entry(header, t)
            if not e:
                res[t] = None
                continue
            data = entry_bytes(f, base, e)
            txt = data.decode("utf-8", "replace")
            runs = []
            cur = 0
            for ch in txt:
                if ch == "#":
                    cur += 1
                else:
                    if cur >= 40:
                        runs.append(cur)
                    cur = 0
            if cur >= 40:
                runs.append(cur)
            res[t] = {"size": e.get("size"), "hash_runs_ge40": runs, "hash_run_total": sum(runs)}
        report["defectb"] = res

    if args.snapshot:
        with open(args.snapshot, "w", encoding="utf-8") as w:
            json.dump(snap, w, ensure_ascii=False, indent=1, sort_keys=True)
        report["snapshot_written"] = args.snapshot

    if args.extract:
        entry, outp = args.extract
        e = get_entry(header, entry)
        if not e:
            print("条目不存在：%s" % entry)
            f.close()
            return 3
        data = entry_bytes(f, base, e)
        if data is None:
            print("条目为 unpacked 或不可读：%s" % entry)
            f.close()
            return 3
        with open(outp, "wb") as w:
            w.write(data)
        report["extracted"] = {"entry": entry, "out": outp, "bytes": len(data),
                               "sha256": hashlib.sha256(data).hexdigest()}
        print("extracted %s -> %s (%d B, sha256=%s)" % (entry, outp, len(data), report["extracted"]["sha256"]))

    if args.json:
        with open(args.json, "w", encoding="utf-8") as w:
            json.dump(report, w, ensure_ascii=False, indent=2)

    print("asar              : %s" % report["asar"])
    print("bytes             : %d" % report["bytes"])
    print("data_base         : %d" % report["data_base"])
    print("entries_total     : %d  (unpacked=%d)" % (report["entries_total"], report["entries_unpacked"]))
    print("integrity_present : %d" % report["integrity_present"])
    print("integrity_bad     : %d %s" % (report["integrity_bad"], report["integrity_bad_list"][:5]))
    for t in TARGETS:
        print("  target %-34s : %s" % (t, json.dumps(report["targets"][t], ensure_ascii=False)))
    if report["defectb"]:
        for k, v in report["defectb"].items():
            print("  defectB %-30s : %s" % (k, json.dumps(v, ensure_ascii=False)))
    f.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
