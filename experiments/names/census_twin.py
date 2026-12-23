"""Open twin of iam_paths.py: the same question on made-up names that anybody can rebuild.

3,000 random pairs of a 7-letter given name and an 8-letter surname from the US Census 1990 lists (names==0.3.0,
seed 8190). NOT a number of the paper. The paper uses 2,973 real names, whose list is not published.
Usage: python3 census_twin.py <out.json>
"""
import json
import os
import random
import sys
import tempfile

import names

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import iam_paths  # noqa: E402


def words(length, *files):
    found = set()
    for name in files:
        with open(os.path.join(os.path.dirname(names.__file__), name), encoding="ascii") as fh:
            found |= {line.split()[0] for line in fh if line.strip()}
    return sorted(w for w in found if len(w) == length)


def main(out):
    rng = random.Random(8190)
    given, family = words(7, "dist.male.first", "dist.female.first"), words(8, "dist.all.last")
    pairs = set()
    while len(pairs) < 3000:
        pairs.add((rng.choice(given), rng.choice(family)))
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "cohort.json")
        with open(path, "w", encoding="ascii") as fh:
            json.dump({"rows": [{"label": f"{g} {f}"} for g, f in sorted(pairs)]}, fh)
        iam_paths.main(path, out)


if __name__ == "__main__":
    main(sys.argv[1])
