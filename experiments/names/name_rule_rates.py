"""How often does another name pass the name rule?  A1: T mod (g x f) = 365.  A3: gcd(26 g f, 210000) = 420.

Cohorts C1 and C2 are lists of real people from Wikidata, so the lists are not published here. Their queries and
SHA-256 values are in README.md. C3 pairs the 7-letter given names and 8-letter surnames of C2 (seed 20261213).
Usage: python3 name_rule_rates.py <C1.json> <C2.json> [out.json]     (needs iam_paths.py beside this file)
"""
import json
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from iam_paths import norm  # noqa: E402

T = 1231006505


def cohort(path):
    with open(path, encoding="utf-8") as fh:
        found = {norm(r["label"]) for r in json.load(fh)["rows"]}
    return sorted(found - {None, ("SATOSHI", "NAKAMOTO")})


def rates(pairs):
    a1 = both = 0
    for g, f in pairs:
        m = sum(ord(c) - 64 for c in g) * sum(ord(c) - 64 for c in f)
        hit = T % m == 365
        a1 += hit
        both += hit and math.gcd(26 * m, 210000) == 420
    return {"names": len(pairs), "A1": a1, "A1_percent": round(100 * a1 / len(pairs), 3),
            "A1_and_A3": both, "A1_and_A3_percent": round(100 * both / len(pairs), 3)}


def main(p1, p2):
    c1, c2 = cohort(p1), cohort(p2)
    c278 = [p for p in c2 if len(p[0]) == 7 and len(p[1]) == 8]
    given, family = sorted({g for g, _ in c2 if len(g) == 7}), sorted({f for _, f in c2 if len(f) == 8})
    cross = [(g, f) for g in given for f in family if (g, f) != ("SATOSHI", "NAKAMOTO")]
    c3 = sorted(random.Random(20261213).sample(cross, 500000))
    return {"C1": rates(c1), "C2": rates(c2), "C2_7_plus_8_letters": rates(c278), "C3_synthetic": rates(c3)}


if __name__ == "__main__":
    text = json.dumps(main(sys.argv[1], sys.argv[2]), indent=1)
    print(text)
    if len(sys.argv) > 3:
        with open(sys.argv[3], "w", encoding="ascii") as fh:
            fh.write(text + "\n")
