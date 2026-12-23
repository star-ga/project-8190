"""The 10,000-graph rewiring test of A and B: the p-values 0.0024, 0.0016, 0.030 and 0.0002 of the paper.

Each replicate starts from the observed graph and gets 10 rounds of degree- and order-preserving edge swaps. The run
uses ONE random stream (seed 20261219). Every round draws one permutation of fixed length, so a worker can skip to its
own replicates and the result does not depend on the number of workers.
Usage: python3 rewire_10000.py out.json [--workers 4] [--replicates 10000]     (about 80 CPU minutes for 10,000)
"""
import argparse
import json
import math
import os
import sys
from multiprocessing import get_context

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rewire_matched_controls import Walker, csr, load, swap_round  # noqa: E402

SEED, ROUNDS = 20261219, 10
KEYS = ("anc_A", "anc_B", "cbanc_B", "shared_AB")


def stats(walker, graph, a, b, coinbase):
    ma, mb = walker.ancestors(graph, a), walker.ancestors(graph, b)
    return [int(ma.sum()), int(mb.sum()), int(coinbase[mb].sum()), int((ma & mb).sum())]


def work(job):
    first, last = job
    z = load()
    n, a, b = len(z["H"]), *[int(x) for x in np.nonzero(z["PATT"])[0]]
    src, dst0, cb = z["src"].astype(np.int64), z["dst"].astype(np.int64), z["CB"]
    walker, rng = Walker(n), np.random.default_rng(SEED)
    for _ in range(first * ROUNDS):
        rng.permutation(len(src))
    rows = []
    for r in range(first, last):
        dst, accepted = dst0, 0
        for _ in range(ROUNDS):
            new = swap_round(src, dst, n, rng)
            accepted += int((new != dst).sum()) // 2
            dst = new
        rows.append([accepted] + stats(walker, csr(n, src, dst), a, b, cb))
        if (r - first) % 250 == 249:
            print(f"replicates {first}-{last}: {r - first + 1} done", file=sys.stderr, flush=True)
    return rows


def tail(k, n, p):
    """P(X <= k) for X ~ Binomial(n, p)."""
    if p <= 0 or p >= 1:
        return float(p <= 0 or k >= n)
    lg = math.lgamma
    return math.fsum(math.exp(lg(n + 1) - lg(i + 1) - lg(n - i + 1) + i * math.log(p) + (n - i) * math.log1p(-p))
                     for i in range(k + 1))


def clopper_pearson(k, n, alpha=0.05):
    def root(f):
        lo, hi = 0.0, 1.0
        for _ in range(60):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if f(mid) else (lo, mid)
        return (lo + hi) / 2
    low = 0.0 if k == 0 else root(lambda p: 1 - tail(k - 1, n, p) < alpha / 2)
    high = 1.0 if k == n else root(lambda p: tail(k, n, p) > alpha / 2)
    return [round(low, 9), round(high, 9)]


def summary(observed, rows, edges):
    n, v = len(rows), np.array(rows)
    res = {"replicates": n, "rounds": ROUNDS, "seed": SEED, "mode": "independent_from_observed",
           "mean_accepted_swaps_per_replicate": float(v[:, 0].mean()), "edges": edges,
           "min_possible_p_two_sided": 2 / (n + 1), "tests": {}}
    for i, key in enumerate(KEYS):
        x, obs = v[:, i + 1], observed[i]
        ge, le = int((x >= obs).sum()), int((x <= obs).sum())
        res["tests"][key] = {
            "observed": obs, "null_median": float(np.median(x)),
            "null_q1_q3": [float(np.percentile(x, 25)), float(np.percentile(x, 75))], "null_max": int(x.max()),
            "k_null_ge_obs": ge, "frac_null_ge": ge / n,
            "cp95_frac_null_ge": clopper_pearson(ge, n), "p_ge": (1 + ge) / (n + 1),
            "p_two_sided": min(1.0, 2 * min(1 + ge, 1 + le) / (n + 1))}
    return res


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("out"); p.add_argument("--workers", type=int, default=4)
    p.add_argument("--replicates", type=int, default=10000)
    a = p.parse_args()
    z = load()
    n, (ta, tb) = len(z["H"]), [int(x) for x in np.nonzero(z["PATT"])[0]]
    src, dst = z["src"].astype(np.int64), z["dst"].astype(np.int64)
    observed = stats(Walker(n), csr(n, src, dst), ta, tb, z["CB"])
    cuts = [a.replicates * k // a.workers for k in range(a.workers + 1)]
    with get_context("spawn").Pool(a.workers) as pool:
        rows = [r for part in pool.map(work, list(zip(cuts, cuts[1:])), chunksize=1) for r in part]
    res = summary(observed, rows, len(src))
    with open(a.out, "w", encoding="ascii") as fh:
        json.dump(res, fh, indent=1)
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
