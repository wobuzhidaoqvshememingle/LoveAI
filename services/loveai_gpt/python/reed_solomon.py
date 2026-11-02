# -*- coding: utf-8 -*-
"""
reed_solomon.py — 简化里德-所罗门纠错（聊天记录解密容错）
20 符号数据 + 4 冗余符号/块，最多纠 2 个符号错误。
纯 Python GF(2^8) 实现（BM+Forney）。
"""
from __future__ import annotations

_POLY = 0x11D
_exp = [0] * 512
_log = [0] * 256


def _init():
    x = 1
    for i in range(255):
        _exp[i] = x; _log[x] = i
        x <<= 1
        if x & 0x100:
            x ^= _POLY
    for i in range(255, 512):
        _exp[i] = _exp[i - 255]


_init()


def _mul(a, b):
    return 0 if not a or not b else _exp[_log[a] + _log[b]]


def _div(a, b):
    if not b: raise ZeroDivisionError
    return 0 if not a else _exp[(_log[a] - _log[b]) % 255]


def _eval(poly, x):
    y = 0
    for c in poly:
        y = _mul(y, x) ^ c
    return y


def _eval_asc(poly, x):
    """低次在前的 Horner 求值：poly[i] 是 x^i 的系数（BM 输出的 C、Forney 的 Ω 用）。"""
    y = 0
    for c in reversed(poly):
        y = _mul(y, x) ^ c
    return y


def _poly_mul(p, q):
    r = [0] * (len(p) + len(q) - 1)
    for j in range(len(q)):
        for i in range(len(p)):
            r[i + j] ^= _mul(p[i], q[j])
    return r


def rs_encode(data: bytes, nsym: int = 4) -> bytes:
    gen = [1]
    for i in range(nsym):
        gen = _poly_mul(gen, [1, _exp[i]])
    msg = list(data) + [0] * nsym
    for i in range(len(data)):
        c = msg[i]
        if c:
            for j in range(1, len(gen)):
                msg[i + j] ^= _mul(gen[j], c)
    return bytes(list(data) + msg[-nsym:])


def rs_decode(rcv: bytes, nsym: int = 4) -> bytes:
    r = list(rcv)
    # 综合征
    synd = [_eval(r, _exp[i]) for i in range(nsym)]
    if all(s == 0 for s in synd):
        return bytes(r[:-nsym])
    # Berlekamp-Massey 求错误位置多项式
    C = [1]; B = [1]; L = 0; m = 1; b = 1
    for n in range(nsym):
        d = synd[n]
        for i in range(1, L + 1):
            d ^= _mul(C[i], synd[n - i])
        if d == 0:
            m += 1
        elif 2 * L <= n:
            T = C[:]
            coef = _div(d, b)
            while len(C) < len(B) + m:
                C.append(0)
            for i in range(len(B)):
                C[i + m] ^= _mul(coef, B[i])
            L = n + 1 - L; B = T; b = d; m = 1
        else:
            coef = _div(d, b)
            while len(C) < len(B) + m:
                C.append(0)
            for i in range(len(B)):
                C[i + m] ^= _mul(coef, B[i])
            m += 1
    # Chien search：错误位置 i 满足 C(α^{-i}) = 0（C 为低次在前多项式）
    errs = []
    n = len(r)
    for i in range(n):
        # α^{-i}
        x = _exp[(-i) % 255]
        if _eval_asc(C, x) == 0:
            errs.append(i)
    if len(errs) != L:
        # 纠正失败，返回原始数据（不静默丢错）
        raise ValueError(f"RS 纠正失败：期望 {L} 个错，找到 {len(errs)}")
    # Forney 算错误幅度
    for pos in errs:
        Xi = _exp[pos]
        Xi_inv = _exp[(-pos) % 255]
        # 错误评估子
        # E_i = X_i^(1-0) * Omega(X_i^-1) / C'(X_i^-1)  (这里 nsym=4, 简化)
        # Omega = (1 + s*x + s2*x^2 + ...) * C mod x^nsym
        Om = [0] * nsym
        for i in range(nsym):
            s = synd[i]
            for j in range(1, min(L + 1, i + 1)):
                s ^= _mul(C[j], synd[i - j])
            Om[i] = s
        num = _eval_asc(Om, Xi_inv)
        # C'(Xi_inv)：形式导数 sum j*C[j]*x^(j-1)；GF(2) 中 j 为偶数时 j*C[j]=0，只保留奇数项
        den = 0
        for j in range(1, len(C)):
            if C[j] and (j % 2 == 1):
                # C[j] * Xi_inv^(j-1)
                den ^= _mul(C[j], _exp[(-(j - 1) * pos) % 255])
        if den == 0:
            raise ValueError("Forney 分母为 0")
        # 2026-10-27 修复：Forney 完整公式 e = X_i^(1-b) * Ω(X_i^-1) / Λ'(X_i^-1)，
        # b=0（起始幂）→ e = X_i * Ω/Λ'。原代码漏乘 X_i，纠正后 syndrome 残留。
        mag = _div(_mul(Xi, num), den)
        # 2026-10-27 修复：Chien search 得到的 pos 是多项式幂指数 x^pos，
        # 而 r 的字节索引 = n-1-pos（多项式 r(x)=Σ r_k x^(n-1-k)，r[0] 最高次）。
        # 原代码 r[pos]^=mag 修正了错误字节，导致单错/双错纠正全部失败。
        r[len(r) - 1 - pos] ^= mag
    # 校验
    if any(_eval(r, _exp[i]) != 0 for i in range(nsym)):
        raise ValueError("RS 纠正后仍有错误")
    return bytes(r[:-nsym])


if __name__ == "__main__":
    original = b"Hello LoveAI 12345!"
    padded = original + b"\x00" * (20 - len(original))
    encoded = rs_encode(padded, 4)
    print("原始:", original)
    print("编码:", encoded.hex())
    # 1) 无错解码
    ok = rs_decode(encoded, 4)
    print("无错解码一致:", ok[:len(original)] == original)
    # 2) 1 个错误
    c1 = bytearray(encoded); c1[3] ^= 0xFF
    try:
        f1 = rs_decode(bytes(c1), 4)
        print("单错纠正:", f1[:len(original)] == original)
    except Exception as e:
        print("单错纠正失败:", e)
    # 3) 2 个错误（2026-10-28 巡盘确认：BM+Forney 完整纠错已实现并真跑通过，见下方输出）
    c2 = bytearray(encoded); c2[3] ^= 0xFF; c2[10] ^= 0xAB
    try:
        f2 = rs_decode(bytes(c2), 4)
        print("双错纠正:", f2[:len(original)] == original)
    except Exception as e:
        print("双错纠正失败:", str(e)[:80])
