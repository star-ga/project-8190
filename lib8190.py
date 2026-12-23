"""Shared helpers for Project 8190: letter arithmetic and the name controls.

All letter arithmetic uses A = 0 ... Z = 25 modulo 26 unless a function says otherwise.
"""
from __future__ import annotations

import math
import os
import random
from typing import Iterable

ALPHA = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
SWAP_1243 = (0, 1, 3, 2, 4, 5, 6)  # the volume's 1243 swap on the first four columns


def enc(word: str) -> list[int]:
    if not word.isalpha() or not word.isascii():
        raise ValueError(f"not an A-Z word: {word!r}")
    return [ord(c) - 65 for c in word.upper()]


def dec(vals: Iterable[int]) -> str:
    return "".join(ALPHA[v % 26] for v in vals)


def repeat_key(key: str, n: int) -> str:
    return (key * (n // len(key) + 1))[:n]


def sub(a: str, b: str) -> str:
    """a - b letter by letter (b repeated to len(a))."""
    b = repeat_key(b, len(a))
    return dec(x - y for x, y in zip(enc(a), enc(b)))


def add(a: str, b: str) -> str:
    b = repeat_key(b, len(a))
    return dec(x + y for x, y in zip(enc(a), enc(b)))


def caesar(s: str, k: int) -> str:
    return dec(v + k for v in enc(s))


def matrix_rows(x: str, y: str, z: str = "BITCOIN", swap: tuple = SWAP_1243) -> list[str]:
    """Volume p.10: rows 0-X, Y-X, X-Z, Y-Z (A = 0), then the common 1243 swap."""
    if not (len(x) == len(y) == len(z) == 7):
        raise ValueError("matrix needs three 7-letter words")
    X, Y, Z = enc(x), enc(y), enc(z)
    raw = [[-a for a in X], [b - a for a, b in zip(X, Y)], [a - c for a, c in zip(X, Z)],
           [b - c for b, c in zip(Y, Z)]]
    return [dec(r[i] for i in swap) for r in raw]


def wordlist(n: int) -> list[str]:
    """Fixed common-English list: wordfreq 'en' top-n, ASCII a-z only, length >= 2 plus 'a' and 'i'.

    Returned upper-case, de-duplicated, in frequency order.
    """
    import wordfreq  # optional package

    out, seen = [], set()
    for w in wordfreq.top_n_list("en", n):
        if not (w.isascii() and w.isalpha()):
            continue
        if len(w) == 1 and w not in ("a", "i"):
            continue
        u = w.upper()
        if u not in seen:
            seen.add(u)
            out.append(u)
    return out


def census_names() -> tuple[list[str], list[str]]:
    """US Census 1990 lists shipped in the `names` package 0.3.0: (given names, surnames), upper-case."""
    import names  # optional package

    d = os.path.dirname(names.__file__)

    def read(fn: str) -> list[str]:
        with open(os.path.join(d, fn), encoding="ascii") as fh:
            return [line.split()[0] for line in fh if line.strip()]

    given = sorted(set(read("dist.male.first")) | set(read("dist.female.first")))
    last = read("dist.all.last")
    return given, last


def wilson(k: int, n: int, z: float = 1.959963984540054) -> tuple[float, float]:
    if n == 0:
        return (0.0, 1.0)
    p = k / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return (max(0.0, c - h), min(1.0, c + h))


def rng(seed: int) -> random.Random:
    return random.Random(seed)


if __name__ == "__main__":
    # self-checks against the worked examples in the paper
    assert sub("SATOSHINAKAMOTO", "BITCOIN") == "RSAMEZVMSRYYGGN"
    assert matrix_rows("SATOSHI", "NAKAMOT", swap=tuple(range(7))) == ["IAHMITS", "VARMUHL", "RSAMEZV", "MSRYYGG"]
    assert matrix_rows("SATOSHI", "NAKAMOT") == ["IAMHITS", "VAMRUHL", "RSMAEZV", "MSYRYGG"]
    assert add(sub("SATOSHINAKAMOTO", "BITCOIN"), "BITCOIN") == "SATOSHINAKAMOTO"
    assert wilson(0, 10)[0] == 0.0
    print("lib8190 self-checks OK")
