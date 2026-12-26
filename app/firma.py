# StkComp. Copyright (C) 2026 Edoardo Gardelli
# SPDX-License-Identifier: GPL-3.0-only
"""Verifica delle firme Ed25519 (RFC 8032) in Python puro: qui passano solo dati pubblici, quindi non servono librerie in piu'."""
import hashlib

P = 2 ** 255 - 19
L = 2 ** 252 + 27742317777372353535851937790883648493
D = -121665 * pow(121666, P - 2, P) % P
RADICE = pow(2, (P - 1) // 4, P)


def _somma(a, b):
    x, y, u, v = (a[1] - a[0]) * (b[1] - b[0]) % P, (a[1] + a[0]) * (b[1] + b[0]) % P, 2 * a[3] * b[3] * D % P, 2 * a[2] * b[2] % P
    e, f, g, h = y - x, v - u, v + u, y + x
    return e * f % P, g * h % P, f * g % P, e * h % P


def _per(n, a):
    r = (0, 1, 1, 0)
    while n:
        if n & 1:
            r = _somma(r, a)
        a, n = _somma(a, a), n >> 1
    return r


def _x(y, segno):
    if y >= P:
        return None
    x2 = (y * y - 1) * pow(D * y * y + 1, P - 2, P) % P
    if not x2:
        return None if segno else 0
    x = pow(x2, (P + 3) // 8, P)
    if (x * x - x2) % P:
        x = x * RADICE % P
    if (x * x - x2) % P:
        return None
    return P - x if x & 1 != segno else x


def _leggi(b):
    y = int.from_bytes(b, "little")
    segno, y = y >> 255, y & (1 << 255) - 1
    x = _x(y, segno)
    return None if x is None else (x, y, 1, x * y % P)


_gy = 4 * pow(5, P - 2, P) % P
_gx = _x(_gy, 0)
G = (_gx, _gy, 1, _gx * _gy % P)


def verifica(pubblica, messaggio, firma):
    if len(pubblica) != 32 or len(firma) != 64:
        return False
    a, r, s = _leggi(pubblica), _leggi(firma[:32]), int.from_bytes(firma[32:], "little")
    if a is None or r is None or s >= L:
        return False
    h = int.from_bytes(hashlib.sha512(firma[:32] + pubblica + messaggio).digest(), "little") % L
    q, t = _per(s, G), _somma(r, _per(h, a))
    return (q[0] * t[2] - t[0] * q[2]) % P == 0 and (q[1] * t[2] - t[1] * q[2]) % P == 0


def messaggio(versione, impronta):
    """Cio' che si firma: nome, versione e impronta SHA-256 del file, cosi' una firma non vale per un'altra versione."""
    return f"StkComp\n{versione}\n{impronta}\n".encode()
