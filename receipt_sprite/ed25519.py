"""Ed25519 (RFC 8032) in pure Python, standard library only.

Why hand-rolled: this project ships with zero dependencies, and
Ed25519 is not in the Python standard library. The implementation
follows RFC 8032 section 5.1 directly and is pinned to the RFC's
section 7.1 test vectors in tests/test_ed25519.py.

Honest limit: pure-Python scalar multiplication here is NOT
constant-time. Signing happens server-side with a high-entropy seed
derived from the deployment secret; timing side channels against a
remote HTTP endpoint are not a practical key-recovery path at this
scale, but a production system should use a vetted native library.
Verification (the public, offline path) involves no secrets at all.
"""
from __future__ import annotations

import hashlib

_Q = 2 ** 255 - 19
_L = 2 ** 252 + 27742317777372353535851937790883648493
_D = (-121665 * pow(121666, _Q - 2, _Q)) % _Q
_I = pow(2, (_Q - 1) // 4, _Q)


def _xrecover(y: int) -> int:
    xx = (y * y - 1) * pow(_D * y * y + 1, _Q - 2, _Q) % _Q
    x = pow(xx, (_Q + 3) // 8, _Q)
    if (x * x - xx) % _Q != 0:
        x = (x * _I) % _Q
    if (x * x - xx) % _Q != 0:
        raise ValueError("point does not decode")
    if x % 2 != 0:
        x = _Q - x
    return x


_BY = (4 * pow(5, _Q - 2, _Q)) % _Q
_B = (_xrecover(_BY), _BY)
_IDENTITY = (0, 1)


def _add(p, q):
    # Extended coordinates (X, Y, Z, T), a=-1 twisted Edwards formulas
    # (Hisil et al.); one inversion total at encode/decode time instead
    # of two per addition, which keeps signing fast in pure Python.
    x1, y1, z1, t1 = p
    x2, y2, z2, t2 = q
    a = (y1 - x1) * (y2 - x2) % _Q
    b = (y1 + x1) * (y2 + x2) % _Q
    c = 2 * _D * t1 * t2 % _Q
    d = 2 * z1 * z2 % _Q
    e, f, g, h = (b - a) % _Q, (d - c) % _Q, (d + c) % _Q, (b + a) % _Q
    return e * f % _Q, g * h % _Q, f * g % _Q, e * h % _Q


def _double(p):
    x, y, z, _t = p
    a = x * x % _Q
    b = y * y % _Q
    c = 2 * z * z % _Q
    d = (-a) % _Q
    e = ((x + y) ** 2 - a - b) % _Q
    g = (d + b) % _Q
    f = (g - c) % _Q
    h = (d - b) % _Q
    return e * f % _Q, g * h % _Q, f * g % _Q, e * h % _Q


def _to_ext(p):
    x, y = p
    return x, y, 1, x * y % _Q


def _to_affine(p):
    x, y, z, _t = p
    zi = pow(z, _Q - 2, _Q)
    return x * zi % _Q, y * zi % _Q


def _mul(p, e: int):
    """Scalar multiplication; p affine in, affine out."""
    result = (0, 1, 1, 0)
    addend = _to_ext(p)
    while e:
        if e & 1:
            result = _add(result, addend)
        addend = _double(addend)
        e >>= 1
    return _to_affine(result)


def _add_affine(p, q):
    return _to_affine(_add(_to_ext(p), _to_ext(q)))


def _encode_point(p) -> bytes:
    x, y = p
    bits = [(y >> i) & 1 for i in range(255)] + [x & 1]
    return bytes(sum(bits[i * 8 + j] << j for j in range(8))
                 for i in range(32))


def _decode_point(data: bytes):
    if len(data) != 32:
        raise ValueError("encoded point must be 32 bytes")
    y = int.from_bytes(data, "little") & ((1 << 255) - 1)
    sign = (data[31] >> 7) & 1
    if y >= _Q:
        raise ValueError("y coordinate out of range")
    x = _xrecover(y)
    if x == 0 and sign:
        raise ValueError("invalid encoding: x=0 with sign bit set")
    if (x & 1) != sign:
        x = _Q - x
    # On-curve check: -x^2 + y^2 == 1 + d x^2 y^2 (mod q)
    if (-x * x + y * y - 1 - _D * x * x * y * y) % _Q != 0:
        raise ValueError("point is not on the curve")
    return x, y


def _is_small_order(p) -> bool:
    return _mul(p, 8) == _IDENTITY


def _expand(seed: bytes):
    if len(seed) != 32:
        raise ValueError("seed must be 32 bytes")
    h = hashlib.sha512(seed).digest()
    a = int.from_bytes(h[:32], "little")
    a &= (1 << 254) - 8
    a |= 1 << 254
    return a, h[32:]


def _hint(data: bytes) -> int:
    return int.from_bytes(hashlib.sha512(data).digest(), "little")


def public_key(seed: bytes) -> bytes:
    """32-byte Ed25519 public key for a 32-byte seed."""
    a, _ = _expand(seed)
    return _encode_point(_mul(_B, a))


def sign(seed: bytes, message: bytes) -> bytes:
    """64-byte Ed25519 signature of `message` under `seed`."""
    a, prefix = _expand(seed)
    pub = _encode_point(_mul(_B, a))
    r = _hint(prefix + message) % _L
    r_enc = _encode_point(_mul(_B, r))
    s = (r + _hint(r_enc + pub + message) * a) % _L
    return r_enc + s.to_bytes(32, "little")


def verify(pub: bytes, message: bytes, signature: bytes) -> bool:
    """True iff `signature` is a valid Ed25519 signature of `message`
    under public key `pub`. Never raises; malformed input, small-order
    points, and S >= L are all rejected (RFC 8032 section 5.1.7)."""
    try:
        if len(pub) != 32 or len(signature) != 64:
            return False
        a_point = _decode_point(pub)
        r_enc = signature[:32]
        r_point = _decode_point(r_enc)
        s = int.from_bytes(signature[32:], "little")
        if s >= _L:
            return False
        if _is_small_order(a_point) or _is_small_order(r_point):
            return False
        k = _hint(r_enc + pub + message) % _L
        return _mul(_B, s) == _add_affine(r_point, _mul(a_point, k))
    except (ValueError, TypeError):
        return False
