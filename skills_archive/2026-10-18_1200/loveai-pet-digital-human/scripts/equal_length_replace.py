#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""asar 等长原位替换器（唯一正解：全量重建必撞 d3dcompiler_47.dll 占用）

为什么必须是"等长原位"：
  重新打包会把 win-unpacked 整体覆盖，而 d3dcompiler_47.dll 被运行中的 electron 映射，
  覆盖必然 Access is denied / EPERM（本机历史上连死 7 次，目标都是这一个 dll）。
  所以正确做法是：不重建，只在原包里把目标条目的载荷按**等长**覆盖，并把该条目
  integrity 的 hash / blocks[*] 一起等长刷新（hex 串定长 64 字符，改完 header 长度不变）。

能力与安全：
  - 只写 --out 指定的新文件；绝不改 --in（生产包只读）
  - 载荷长度不等 → 直接报错退出（3），不做任何写入
  - 写完立刻回读校验：目标条目 integrity 必须与新载荷一致；其余条目
    (offset/size/unpacked/integrity) 必须逐条与输入相同，否则判失败并退出（5）

用法：
  # 从另一个包取同长度载荷，做替换
  python equal_length_replace.py --in A.asar --out B.asar --entry renderer/js/app.js --reuse-from C.asar
  # 或直接给载荷文件（长度必须与条目 size 相等）
  python equal_length_replace.py --in A.asar --out B.asar --entry renderer/js/app.js --payload new.bin
  # 只做条目级比对（用于 diff=0 举证）
  python equal_length_replace.py --compare A.asar B.asar
退出码：0 成功；2 解析失败；3 参数/长度不符；4 IO 失败；5 回读校验失败
"""
import argparse
import hashlib
import json
import os
import shutil
import struct
import sys


def read_header(f):
    """asar 头 = Chromium Pickle：[0:4]=4 [4:8]=jlen [8:12]=payload_size [12:16]=str_len
       [16:16+str_len]=JSON；数据区 base = 8 + jlen。"""
    f.seek(0)
    head = f.read(8)
    if len(head) != 8:
        raise ValueError("文件太小，不是 asar")
    v0, jlen = struct.unpack("<II", head)
    if v0 != 4:
        raise ValueError("asar 头校验失败：前 4 字节应为 4，实为 %d" % v0)
    hb = f.read(jlen)
    if len(hb) != jlen:
        raise ValueError("header 被截断")
    payload_size, str_len = struct.unpack("<II", hb[:8])
    raw = hb[8:8 + str_len]
    return json.loads(raw.decode("utf-8")), 8 + jlen, raw.decode("utf-8"), jlen, str_len


def get_entry(header, entry):
    cur = header
    for part in entry.split("/"):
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
    if e.get("offset") is None:
        return None
    f.seek(base + int(e["offset"]))
    return f.read(int(e.get("size", 0)))


def snapshot(header):
    snap = {}
    def walk(node, prefix):
        for name, child in (node.get("files") or {}).items():
            p = prefix + "/" + name
            if "files" in child:
                walk(child, p)
            else:
                snap[p.lstrip("/")] = {
                    "offset": child.get("offset"),
                    "size": child.get("size"),
                    "unpacked": bool(child.get("unpacked")),
                    "integrity": (child.get("integrity") or {}).get("hash"),
                    "blocks": [(b.get("offset"), b.get("size")) for b in (child.get("blocks") or [])],
                    "blockhash": ((child.get("integrity") or {}).get("blocks") or [None])[0],
                }
    walk(header, "")
    return snap


def do_compare(a, b):
    with open(a, "rb") as fa, open(b, "rb") as fb:
        ha, basea, _, _, _ = read_header(fa)
        hb, baseb, _, _, _ = read_header(fb)
    sa, sb = snapshot(ha), snapshot(hb)
    only_a = sorted(set(sa) - set(sb))
    only_b = sorted(set(sb) - set(sa))
    diff = []
    for k in sorted(set(sa) & set(sb)):
        if sa[k] != sb[k]:
            diff.append((k, sa[k], sb[k]))
    print("compare A=%s (base=%d, entries=%d)" % (a, basea, len(sa)))
    print("        B=%s (base=%d, entries=%d)" % (b, baseb, len(sb)))
    print("only_in_A=%d only_in_B=%d entry_diff=%d" % (len(only_a), len(only_b), len(diff)))
    for k in only_a[:10]:
        print("  A-only %s" % k)
    for k in only_b[:10]:
        print("  B-only %s" % k)
    for k, x, y in diff[:10]:
        print("  DIFF %s\n     A=%s\n     B=%s" % (k, json.dumps(x, ensure_ascii=False), json.dumps(y, ensure_ascii=False)))
    return 0 if (not only_a and not only_b and not diff) else 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="src")
    ap.add_argument("--out", dest="dst")
    ap.add_argument("--entry")
    ap.add_argument("--payload")
    ap.add_argument("--reuse-from")
    ap.add_argument("--compare", nargs=2)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--probe", help="打印该条目在 header 里的原始 JSON 文本段（用于按真实格式锚定，不猜）")
    args = ap.parse_args()

    if args.probe:
        src = args.src or (args.compare[0] if args.compare else None)
        if not src:
            print("--probe 需要 --in <asar>")
            return 3
        with open(src, "rb") as pf:
            h, base0, tx, _, _ = read_header(pf)
        pe = get_entry(h, args.probe)
        if not pe:
            print("条目不存在：%s" % args.probe)
            return 3
        print("entry_json = %s" % json.dumps(pe, ensure_ascii=False))
        offs = pe.get("offset")
        for a in ('"offset":"%s",' % offs, '"offset":%s,' % offs, '"offset":"%s"}' % offs, '"offset":%s}' % offs):
            p = tx.find(a)
            if p >= 0:
                print("anchor=%r at %d occurrences=%d" % (a, p, tx.count(a)))
                print("raw_segment = %s" % tx[p:p + 300])
                break
        else:
            p = -1
            for token in ('"%s"' % args.probe.split("/")[-1],):
                p = tx.find(token)
                if p >= 0:
                    print("entry-name token %r at %d occurrences=%d" % (token, p, tx.count(token)))
                    print("raw_segment = %s" % tx[p:p + 320])
                    break
            if p < 0:
                print("既没找到 offset 锚点，也没找到条目名 token")
        return 0

    if args.compare:
        return do_compare(args.compare[0], args.compare[1])

    if not (args.src and args.dst and args.entry and (args.payload or args.reuse_from)):
        ap.print_help()
        return 3

    try:
        f = open(args.src, "rb")
    except OSError as ex:
        print("读文件失败：%s" % ex)
        return 4

    try:
        header, base, text, jlen, str_len = read_header(f)
    except Exception as ex:
        print("解析失败：%s" % ex)
        f.close()
        return 2

    e = get_entry(header, args.entry)
    if not e:
        print("条目不存在：%s" % args.entry)
        f.close()
        return 3

    old = entry_bytes(f, base, e)
    if old is None:
        print("条目为 unpacked 或不可读，等长原位替换不适用：%s" % args.entry)
        f.close()
        return 3
    size = len(old)

    if args.reuse_from:
        with open(args.reuse_from, "rb") as g:
            h2, base2, _, _, _ = read_header(g)
            e2 = get_entry(h2, args.entry)
            if not e2:
                print("来源包里没有同条目：%s" % args.entry)
                g.close(); f.close(); return 3
            new = entry_bytes(g, base2, e2)
        g.close() if not g.closed else None
    else:
        with open(args.payload, "rb") as g:
            new = g.read()

    if new is None:
        print("取不到新载荷")
        f.close()
        return 3
    if len(new) != size:
        print("长度不等，拒绝执行：条目 %d B，新载荷 %d B（差 %d）" % (size, len(new), len(new) - size))
        f.close()
        return 3
    if new == old:
        print("新载荷与旧载荷逐字节相同，无需替换（条目 %d B）" % size)
        f.close()
        return 0

    new_hex = hashlib.sha256(new).hexdigest()
    it = e.get("integrity") or {}
    old_hex = str(it.get("hash") or "")
    ib = it.get("blocks") or []
    old_blockhash = str(ib[0]) if ib else ""

    if e.get("blocks"):
        print("目标条目为多块存储，本工具只支持单区存储，拒绝执行")
        f.close()
        return 3
    if len(old_hex) != 64 or len(old_blockhash) != 64:
        print("目标条目 integrity 形状不支持（hash=%r, integrity.blocks=%r），拒绝执行" % (it.get("hash"), ib[:1]))
        f.close()
        return 3

    # 锚定该条目：本机实测该包 header 里 offset 以**字符串**形式存储（如 "offset":"786930"），两种写法都试；
    # 锚点必须全局唯一，否则拒绝执行（防止误改内容相同的其它条目）
    offs = e.get("offset")
    pos = -1
    anchor = None
    for a in ('"offset":"%s",' % offs, '"offset":%s,' % offs, '"offset":"%s"}' % offs, '"offset":%s}' % offs):
        p = text.find(a)
        if p >= 0 and text.find(a, p + 1) < 0:
            pos = p
            anchor = a
            break
    if pos < 0:
        print("锚点缺失或不唯一（offset=%r）—— 用 --probe 查看真实文本后再改，不用猜测" % offs)
        f.close()
        return 3
    hpos = text.find('"hash":"', pos)
    bpos = text.find('"blocks":["', pos)
    if hpos < 0 or bpos < 0 or hpos > bpos:
        print("在条目 JSON 段内未找到 hash/blocks：hpos=%d bpos=%d" % (hpos, bpos))
        f.close()
        return 3
    hval_off = hpos + len('"hash":"')
    bval_off = bpos + len('"blocks":["')

    if text[hval_off:hval_off + 64].lower() != old_hex.lower():
        print("锚点后 hash 与条目 hash 不一致，拒绝执行（避免改错条目）")
        f.close()
        return 3

    patches = []
    for off, oldval, newval in ((hval_off, old_hex, new_hex), (bval_off, old_blockhash or old_hex, new_hex)):
        if text[off:off + 64].lower() != oldval.lower():
            print("值不匹配：位置 %d 处为 %r" % (off, text[off:off + 64]))
            f.close()
            return 3
        patches.append((off, newval))

    print("plan: entry=%s size=%d" % (args.entry, size))
    print("      payload -> abs offset %d..%d" % (base + int(e["offset"]), base + int(e["offset"]) + size))
    print("      integrity.hash   header char %d -> %s" % (hval_off, new_hex))
    print("      integrity.blocks header char %d -> %s" % (bval_off, new_hex))
    if args.dry_run:
        f.close()
        print("dry-run：未写入任何文件")
        return 0

    f.close()
    try:
        shutil.copyfile(args.src, args.dst)
        with open(args.dst, "r+b") as w:
            w.seek(base + int(e["offset"]))
            w.write(new)
            # header 文本在文件中的绝对起点 = 16（8 字节 sizePickle + header Pickle 的 4+4 前缀）
            header_text_abs = 16
            for off, val in patches:
                w.seek(header_text_abs + off)
                w.write(val.encode("ascii"))
    except OSError as ex:
        print("写入失败：%s" % ex)
        return 4

    # 回读校验
    with open(args.dst, "rb") as v:
        h2, base2, _, _, _ = read_header(v)
        e2 = get_entry(h2, args.entry)
        got = entry_bytes(v, base2, e2)
        ok_payload = (hashlib.sha256(got).hexdigest() == new_hex)
        ok_hash = str((e2.get("integrity") or {}).get("hash", "")).lower() == new_hex
        ok_block = str(((e2.get("integrity") or {}).get("blocks") or [""])[0]).lower() == new_hex
        sa, sb = snapshot(header), snapshot(h2)
        others = [k for k in sa if k != args.entry and sa[k] != sb.get(k)]
    print("verify: payload_sha_match=%s integrity_hash_match=%s integrity_block_match=%s" % (ok_payload, ok_hash, ok_block))
    print("        other_entries_changed=%d %s" % (len(others), others[:5]))
    print("        out=%s bytes=%d sha256=%s" % (args.dst, os.path.getsize(args.dst),
                                                hashlib.sha256(open(args.dst, "rb").read()).hexdigest()))
    if not (ok_payload and ok_hash and ok_block) or others:
        print("回读校验失败")
        return 5
    print("OK：等长原位替换完成，条目级 diff 仅限目标条目")
    return 0


if __name__ == "__main__":
    sys.exit(main())
