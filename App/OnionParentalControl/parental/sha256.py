# -*- coding: utf-8 -*-
"""Pure Python SHA-256: hashlib is unusable in Onion's Python 2.7 (libssl is missing)."""
import binascii
import struct


def _primes(n):
    found, candidate = [], 2
    while len(found) < n:
        if all(candidate % p for p in found):
            found.append(candidate)
        candidate += 1
    return found


def _root_bits(p, degree):
    """First 32 bits of the fractional part of the square/cube root of p, using exact integers."""
    target, low, high = p << (32 * degree), 0, p << 32
    while high - low > 1:
        middle = (low + high) // 2
        if middle ** degree <= target:
            low = middle
        else:
            high = middle
    return low & 0xffffffff


_K = [_root_bits(p, 3) for p in _primes(64)]
_H = [_root_bits(p, 2) for p in _primes(8)]


def _rotr(x, n):
    return ((x >> n) | (x << (32 - n))) & 0xffffffff


def sha256_hex(data):
    bits = len(data) * 8
    data += b"\x80" + b"\x00" * ((55 - len(data)) % 64) + struct.pack(">Q", bits)
    state = list(_H)
    for start in range(0, len(data), 64):
        w = list(struct.unpack(">16L", data[start:start + 64]))
        for i in range(16, 64):
            s0 = _rotr(w[i - 15], 7) ^ _rotr(w[i - 15], 18) ^ (w[i - 15] >> 3)
            s1 = _rotr(w[i - 2], 17) ^ _rotr(w[i - 2], 19) ^ (w[i - 2] >> 10)
            w.append((w[i - 16] + s0 + w[i - 7] + s1) & 0xffffffff)
        a, b, c, d, e, f, g, h = state
        for i in range(64):
            s1 = _rotr(e, 6) ^ _rotr(e, 11) ^ _rotr(e, 25)
            t1 = (h + s1 + ((e & f) ^ (~e & 0xffffffff & g)) + _K[i] + w[i]) & 0xffffffff
            s0 = _rotr(a, 2) ^ _rotr(a, 13) ^ _rotr(a, 22)
            t2 = (s0 + ((a & b) ^ (a & c) ^ (b & c))) & 0xffffffff
            a, b, c, d, e, f, g, h = (t1 + t2) & 0xffffffff, a, b, c, (d + t1) & 0xffffffff, e, f, g
        state = [(x + y) & 0xffffffff for x, y in zip(state, (a, b, c, d, e, f, g, h))]
    return binascii.hexlify(struct.pack(">8L", *state)).decode("ascii")
