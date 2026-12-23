"""How often does another name pass the name rule?  A1: T mod (g x f) = 365.  A3: gcd(26 g f, 210000) = 420.

g and f are the letter sums (A = 1) of the given and the family name. The cohorts C1 and C2 are real people from
Wikidata, so letter_sums.json holds their letter sums only, not the names. That is all the rule needs.
C3 pairs the 7-letter given names and the 8-letter family names of C2 (500,000 random pairs, seed 20261213).
Usage: python3 name_rule_rates.py [out.json]                       exact rerun from letter_sums.json
       python3 name_rule_rates.py --cohorts C1.json C2.json [out.json]   from name lists (see fetch_names.py)
"""
import json
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from iam_paths import norm  # noqa: E402

T = 1231006505
SELF = ("SATOSHI", "NAKAMOTO")


def total(word):
    return sum(ord(c) - 64 for c in word)


def cohort(path):
    with open(path, encoding="utf-8") as fh:
        found = {norm(r["label"]) for r in json.load(fh)["rows"]}
    return sorted(found - {None, SELF})


def sums_from_cohorts(p1, p2):
    c1, c2 = cohort(p1), cohort(p2)
    c278 = [p for p in c2 if len(p[0]) == 7 and len(p[1]) == 8]
    given, family = sorted({g for g, _ in c2 if len(g) == 7}), sorted({f for _, f in c2 if len(f) == 8})
    pairs = lambda c: sorted([total(g), total(f)] for g, f in c)  # noqa: E731
    skip = [given.index(SELF[0]), family.index(SELF[1])] if SELF[0] in given and SELF[1] in family else None
    return {"C1": pairs(c1), "C2": pairs(c2), "C2_7_plus_8_letters": pairs(c278),
            "C3_given_sums": [total(g) for g in given], "C3_family_sums": [total(f) for f in family], "C3_skip": skip}


def rates(pairs):
    a1 = both = 0
    for g, f in pairs:
        hit = T % (g * f) == 365
        a1 += hit
        both += hit and math.gcd(26 * g * f, 210000) == 420
    return {"names": len(pairs), "A1": a1, "A1_percent": round(100 * a1 / len(pairs), 3),
            "A1_and_A3": both, "A1_and_A3_percent": round(100 * both / len(pairs), 3)}


def main(s):
    given, family, skip = s["C3_given_sums"], s["C3_family_sums"], s["C3_skip"]
    cross = [(g, f) for i, g in enumerate(given) for j, f in enumerate(family) if [i, j] != skip]
    c3 = random.Random(20261213).sample(cross, 500000)
    return {"C1": rates(s["C1"]), "C2": rates(s["C2"]), "C2_7_plus_8_letters": rates(s["C2_7_plus_8_letters"]),
            "C3_synthetic": rates(c3)}


if __name__ == "__main__":
    args = sys.argv[1:]
    if args[:1] == ["--cohorts"]:
        data, args = sums_from_cohorts(args[1], args[2]), args[3:]
    else:
        with open(os.path.join(HERE, "letter_sums.json"), encoding="ascii") as fh:
            data = json.load(fh)
    text = json.dumps(main(data), indent=1)
    print(text)
    if args:
        with open(args[0], "w", encoding="ascii") as fh:
            fh.write(text + "\n")
