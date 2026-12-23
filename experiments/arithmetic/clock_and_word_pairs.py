"""The clock rule, why its count is not evidence, and how many word pairs pass the second rule.

Usage: python3 clock_and_word_pairs.py [out.json]      (standard library; about 1 s)
"""
import itertools
import json
import random
import sys

T, DAY = 1231006505, 86400
WORDS = ("THE TIMES CHANCELLOR ON BRINK OF SECOND BAILOUT FOR BANKS ALISTAIR DARLING SATOSHI NAKAMOTO BITCOIN").split()


def total(word):
    return sum(ord(c) - 64 for c in word)


def seconds(day, modulus, remainder):
    return set(range(day + (remainder - day) % modulus, day + DAY, modulus))


def main():
    day = T - T % DAY
    rule = seconds(day, total("SATOSHI") * total("NAKAMOTO"), 365)
    pairs = [(a, b, total(a) * total(b)) for a, b in itertools.combinations(WORDS, 2)]
    passing = [{"pair": [a, b], "modulus": m} for a, b, m in pairs if T % m == 365]
    second = {p["pair"][1]: len(rule & seconds(day, p["modulus"], 365)) for p in passing if p["pair"][0] == "CHANCELLOR"}
    # any timestamp, tested with its own remainder, passes the same kind of rule
    rng, kept, sizes = random.Random(8190), 0, {}
    for _ in range(20000):
        t = rng.randrange(1230768000, 1262304000)
        s = seconds(t - t % DAY, 8190, t % 8190)
        kept += t in s
        sizes[len(s)] = sizes.get(len(s), 0) + 1
    return {"totals": {w: total(w) for w in WORDS}, "remainder_8190": T % 8190, "remainder_5915": T % 5915,
            "seconds_after_name_rule": len(rule), "seconds_after_both_rules": sorted(rule & seconds(day, 5915, 365)),
            "word_pairs": len(pairs), "word_pairs_leaving_365": len(passing), "passing_pairs": passing,
            "seconds_left_with_CHANCELLOR_and": second,
            "random_timestamps": {"tested": 20000, "own_second_kept": kept,
                                  "matching_seconds_in_day": {str(k): sizes[k] for k in sorted(sizes)}}}


if __name__ == "__main__":
    text = json.dumps(main(), indent=1)
    print(text)
    if len(sys.argv) > 1:
        with open(sys.argv[1], "w", encoding="ascii") as fh:
            fh.write(text + "\n")
