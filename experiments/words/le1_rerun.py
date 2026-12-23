"""Mandatory correction, re-run of LE-1 with valid controls.

Defect: the v8.23 LE-1 control C1 (independent letter shuffles of SATOSHI and NAKAMOT) evaluates an orbit-maximised
score (row 1 = -X, scored on its letter multiset) inside its own invariance orbit, so frac(E1 >= observed) = 1 by
the invariance lemma (paper, "A control we had to withdraw"). It carries no information.
Fix: fresh generative controls that rebuild the rows by the SAME algebraic map (rows -X, Y-X, X-Z, Y-Z, Z = BITCOIN as
in LE-1), so the row dependence (R2 + R3 = R4) is kept and the letters are not tied to the observed orbit.
Controls (20,000 each, independent seeds): C1 and C2 reproduce v8.23 (seeds 20261218, 20261219); GU uniform letters
(20261240); GE English letter law (20261241); GU3 uniform X, Y AND Z (sensitivity, 20261242).
Score: E1 = max over the 4 rows of the D1 cover score (unchanged v8.23 definition; no new rule). Observed E1 = 7.
Usage: python3 le1_rerun.py <out.json> [workers]
"""
import json
import math
import os
import random
import sys
import time
from multiprocessing import Pool

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import le1_score  # noqa: E402

ENGLISH = [8.167, 1.492, 2.782, 4.253, 12.702, 2.228, 2.015, 6.094, 6.966, 0.153, 0.772, 4.025, 2.406,
           6.749, 7.507, 1.929, 0.095, 5.987, 6.327, 9.056, 2.758, 0.978, 2.360, 0.150, 1.974, 0.074]
N = 20000
SIG = {}
CACHE = {}


def init():
    SIG["D1"] = le1_score.load_d1()


def score(key):
    v = CACHE.get(key)
    if v is None:
        v = le1_score.row_score(key, SIG["D1"])
        CACHE[key] = v
    return v


def endpoint(triple):
    x, y, z = triple
    sc = [score("".join(sorted(r))) for r in le1_score.rows(x, y, z)]
    return max(sc), sum(s == 7 for s in sc)


def wilson(k, n, z=1.959964):
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [c - h, c + h]


def make_controls():
    L = lambda r, k, w=None: "".join(chr(65 + c) for c in r.choices(range(26), weights=w, k=k))  # noqa: E731
    out = {}
    r1 = random.Random(20261218)
    c1 = []
    for _ in range(N):
        a = list("SATOSHI"); r1.shuffle(a); b = list("NAKAMOT"); r1.shuffle(b)
        c1.append(("".join(a), "".join(b), "BITCOIN"))
    out["C1_shuffles_DEGENERATE"] = c1
    caps = le1_score.load_caps()
    r2 = random.Random(20261219)
    c2 = []
    while len(c2) < N:
        a, b = r2.sample(caps, 2)
        c2.append((a, b, "BITCOIN"))
    out["C2_dict_names"] = c2
    rg = random.Random(20261240)
    out["GU_uniform_Zfixed"] = [(L(rg, 7), L(rg, 7), "BITCOIN") for _ in range(N)]
    re_ = random.Random(20261241)
    out["GE_english_Zfixed"] = [(L(re_, 7, ENGLISH), L(re_, 7, ENGLISH), "BITCOIN") for _ in range(N)]
    r3 = random.Random(20261242)
    out["GU3_uniform_XYZ"] = [(L(r3, 7), L(r3, 7), L(r3, 7)) for _ in range(N)]
    return out, len(caps)


def main(out, workers=3):
    t0 = time.perf_counter()
    init()
    obs = endpoint(("SATOSHI", "NAKAMOT", "BITCOIN"))
    ctl, ncaps = make_controls()
    res = {"observed_E1_E2": obs, "n_per_control": N, "caps_pool": ncaps, "controls": {}}
    with Pool(workers, initializer=init) as pool:
        for name, data in ctl.items():
            eps = pool.map(endpoint, data, chunksize=250)
            e1 = [e[0] for e in eps]
            k = sum(v >= obs[0] for v in e1)
            res["controls"][name] = {"frac_E1_ge_obs": k / N, "count_ge": k, "wilson95": wilson(k, N),
                                     "p_plus1": (1 + k) / (1 + N), "E1_hist": [e1.count(j) for j in range(8)],
                                     "E2_hist": [[e[1] for e in eps].count(j) for j in range(5)]}
            print(name, res["controls"][name]["frac_E1_ge_obs"], flush=True)
    res["reproduces_v823"] = {"C1": res["controls"]["C1_shuffles_DEGENERATE"]["frac_E1_ge_obs"] == 1.0,
                              "C2": abs(res["controls"]["C2_dict_names"]["frac_E1_ge_obs"] - 0.6724) < 5e-5}
    res["runtime_s"] = round(time.perf_counter() - t0, 1)
    with open(out, "w") as fh:
        json.dump(res, fh, indent=1)
    print(json.dumps(res["reproduces_v823"]), res["runtime_s"])
    sys.exit(0 if all(res["reproduces_v823"].values()) else 1)


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 3)
