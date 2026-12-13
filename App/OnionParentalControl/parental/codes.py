# -*- coding: utf-8 -*-
"""Button codes: validation, salted hash, recovery code."""
import binascii
import os

from .sha256 import sha256_hex

# These names are part of the stored hash: renaming one invalidates existing codes.
FRONT_BUTTONS = ("UP", "DOWN", "LEFT", "RIGHT", "A", "B", "X", "Y")
BUTTONS = FRONT_BUTTONS + ("L", "R")
MIN_LENGTH, MAX_LENGTH, RECOVERY_LENGTH = 6, 8, 8


def is_valid(sequence):
    return MIN_LENGTH <= len(sequence) <= MAX_LENGTH and all(b in BUTTONS for b in sequence)


def _digest(sequence, salt):
    return sha256_hex((salt + ":" + ",".join(sequence)).encode("utf-8"))


def hash_code(sequence, salt=None):
    if salt is None:
        salt = binascii.hexlify(os.urandom(16)).decode("ascii")
    return {"salt": salt, "sha256": _digest(sequence, salt)}


def matches(sequence, hashed):
    if not hashed or "salt" not in hashed or "sha256" not in hashed:
        return False
    return _digest(sequence, hashed["salt"]) == hashed["sha256"]


def new_recovery_code(urandom=os.urandom):
    """Front buttons only: L/R are easily confused with L2/R2 when read from paper.

    Not based on `random`, which imports hashlib (see sha256.py).
    """
    return [FRONT_BUTTONS[n % len(FRONT_BUTTONS)] for n in bytearray(urandom(RECOVERY_LENGTH))]
