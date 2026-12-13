import hashlib

from parental.codes import BUTTONS, FRONT_BUTTONS, hash_code, is_valid, matches, new_recovery_code
from parental.sha256 import sha256_hex

CODE = ["UP", "UP", "DOWN", "DOWN", "A", "B"]


def test_valid_codes():
    assert is_valid(CODE)
    assert is_valid(CODE + ["L", "R"])
    assert not is_valid(CODE[:5])
    assert not is_valid(CODE + ["L", "R", "X"])
    assert not is_valid(CODE[:5] + ["START"])


def test_hash_is_salted_and_verifiable():
    h1, h2 = hash_code(CODE), hash_code(CODE)
    assert h1["salt"] != h2["salt"]
    assert matches(CODE, h1) and matches(CODE, h2)
    assert not matches(CODE[:-1] + ["A"], h1)
    assert not matches(CODE, None)


def test_recovery_code_uses_front_buttons_only():
    codes = [new_recovery_code() for _ in range(200)]
    assert all(len(c) == 8 and is_valid(c) for c in codes)
    assert {b for c in codes for b in c} == set(FRONT_BUTTONS) < set(BUTTONS)


def test_sha256_same_as_hashlib():
    for n in list(range(0, 130)) + [1000]:  # every block boundary (55, 56, 63, 64...)
        data = bytes(bytearray(i * 7 % 256 for i in range(n)))
        assert sha256_hex(data) == hashlib.sha256(data).hexdigest()
