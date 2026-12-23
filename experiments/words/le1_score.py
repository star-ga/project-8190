"""Score of the word control.
row_score(sorted letters, dictionary signatures) = largest number of the row's letters that can be covered by
disjoint dictionary words in any letter order. It depends on the letter multiset only: it is maximised over ALL orderings of the row.
"""
import os
from functools import lru_cache

DICT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "american-english")
SHORT = "a i am an as at be by do go he if in is it me my no of on or so to up us we".split()


def _words():
    with open(DICT, encoding="utf-8", errors="ignore") as fh:
        return [w.strip() for w in fh]


def load_d1():
    low = [w for w in _words() if w.isascii() and w.isalpha() and w.islower()]
    d1 = {w for w in low if 3 <= len(w) <= 7} | set(SHORT)
    return {"".join(sorted(w.upper())) for w in d1}


def load_caps():
    words = _words()
    return sorted({w[:7].upper() for w in words if w.isascii() and w.isalpha() and w[0].isupper()
                   and w[1:].islower() and len(w) >= 7})


def row_score(row, sig):
    letters = sorted(row)
    n = len(letters)

    @lru_cache(None)
    def cover(mask):
        if mask == 0:
            return True
        sub = mask
        while sub:
            if "".join(letters[i] for i in range(n) if sub >> i & 1) in sig and cover(mask & ~sub):
                return True
            sub = (sub - 1) & mask
        return False
    best = 0
    for mask in range(1 << n):
        k = bin(mask).count("1")
        if k > best and cover(mask):
            best = k
    return best


def rows(x, y, z="BITCOIN"):
    e = lambda w: [ord(c) - 65 for c in w]  # noqa: E731
    X, Y, Z = e(x), e(y), e(z)
    d = lambda v: "".join(chr(t % 26 + 65) for t in v)  # noqa: E731
    return [d([-a for a in X]), d([b - a for a, b in zip(X, Y)]), d([a - c for a, c in zip(X, Z)]),
            d([b - c for b, c in zip(Y, Z)])]
