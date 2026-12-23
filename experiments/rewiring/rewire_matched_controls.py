"""Does the rewiring null also reject ordinary transactions?

The paper reports small p values for A and B under a rewired transaction graph. If real transactions matched to A and
B get p values of the same size, the null is a poor model for any real transaction, and the small p says nothing
special about A and B. One set of rewired graphs is used for all targets.

Two matched pools per target. M1: within 1,000 blocks of the target, same input and output counts, script class,
zero-fee flag and self-transfer flag. M2: M1, and chain length within 10% (or 5 steps).
Usage: python3 rewire_matched_controls.py all 250 <out.json>          four workers with 250 graphs each, then the merge
       python3 rewire_matched_controls.py <worker 0..k> <replicates> <part.json>      one worker
       python3 rewire_matched_controls.py merge <out.json> <part.json>...
"""
import ctypes
import json
import os
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SEED, N_CONTROLS, ROUNDS = 8190, 20, 10


def load():
    z = np.load(os.path.join(HERE, "graph.npz"))
    return {k: z[k] for k in z.files}


def csr(n, frm, to):
    order = np.argsort(frm, kind="stable")
    ptr = np.zeros(n + 1, dtype=np.int32)
    np.add.at(ptr, frm + 1, 1)
    return np.cumsum(ptr).astype(np.int32), np.ascontiguousarray(to[order].astype(np.int32))


def pool(z, t, chain_length):
    h, dep = z["H"].astype(np.int64), z["depth"].astype(np.int64)
    m = np.abs(h - h[t]) <= 1000
    if chain_length:
        m &= np.abs(dep - dep[t]) <= max(5, 0.1 * dep[t])
    for k in ("NIN", "NOUT", "CLS", "SELF"):
        m &= z[k] == z[k][t]
    m &= (z["FEE"] == 0) == (z["FEE"][t] == 0)
    m[t] = False
    return np.nonzero(m)[0]


def swap_round(src, dst, n, rng):
    """Degree- and order-preserving edge swaps (same rule as the 10,000-replicate run)."""
    e = len(src)
    p = rng.permutation(e)
    e1, e2 = p[: e // 2 * 2: 2], p[1: e // 2 * 2: 2]
    c1, p1, c2, p2 = src[e1], dst[e1], src[e2], dst[e2]
    k1, k2 = c1 * n + p2, c2 * n + p1
    exist = np.sort(src * n + dst)

    def has(k):
        i = np.searchsorted(exist, k)
        i[i == len(exist)] = 0
        return exist[i] == k
    ok = (p2 < c1) & (p1 < c2) & (c1 != c2) & ~has(k1) & ~has(k2) & (k1 != k2)
    u, cnt = np.unique(np.concatenate([k1[ok], k2[ok]]), return_counts=True)
    bad = u[cnt > 1]
    if len(bad):
        ok &= ~np.isin(k1, bad) & ~np.isin(k2, bad)
    out = dst.copy()
    out[e1[ok]], out[e2[ok]] = p2[ok], p1[ok]
    return out


class Walker:
    def __init__(self, n):
        self.n = n
        self.lib = ctypes.CDLL(os.path.join(HERE, "libbfs.so"))
        self.lib.bfs.restype = ctypes.c_int64
        self.lib.bfs.argtypes = [ctypes.c_void_p] * 2 + [ctypes.c_int32] * 3 + [ctypes.c_void_p] * 2
        self.dist, self.q = np.empty(n, dtype=np.int32), np.empty(n, dtype=np.int32)

    def ancestors(self, graph, x):
        ptr, idx = graph
        c = self.lib.bfs(ptr.ctypes.data, idx.ctypes.data, self.n, int(x), 10 ** 9, self.dist.ctypes.data,
                         self.q.ctypes.data)
        m = np.zeros(self.n, bool)
        m[self.q[1:c + 1]] = True
        return m


def measure(walker, graph, la, lb):
    ma, mb = [walker.ancestors(graph, x) for x in la], [walker.ancestors(graph, x) for x in lb]
    return [[int(m.sum()) for m in ma], [int(m.sum()) for m in mb], [int((a & b).sum()) for a, b in zip(ma, mb)]]


def setup():
    z = load()
    targets = [int(x) for x in np.nonzero(z["PATT"])[0]]
    pick = np.random.default_rng(SEED)
    lists, sizes = [], []
    for t in targets:
        pools = [pool(z, t, True), pool(z, t, False)]
        chosen = [sorted(int(x) for x in pick.choice(p, N_CONTROLS, replace=False)) for p in pools]
        lists.append([t] + chosen[0] + chosen[1])
        sizes.append([len(p) for p in pools])
    return z, lists[0], lists[1], sizes


def run(worker, reps, out):
    z, la, lb, sizes = setup()
    n = len(z["H"])
    src, dst0 = z["src"].astype(np.int64), z["dst"].astype(np.int64)
    w = Walker(n)
    obs = measure(w, csr(n, src, dst0), la, lb)
    rng = np.random.default_rng([SEED, worker])
    ge = np.zeros((3, 2 * N_CONTROLS + 1), dtype=int)
    le = ge.copy()
    for _ in range(reps):
        dst = dst0
        for _ in range(ROUNDS):
            dst = swap_round(src, dst, n, rng)
        v = np.array(measure(w, csr(n, src, dst), la, lb))
        ge += v >= np.array(obs)
        le += v <= np.array(obs)
    with open(out, "w") as fh:
        json.dump({"worker": worker, "reps": reps, "pools": sizes, "obs": obs, "ge": ge.tolist(), "le": le.tolist()}, fh)


def merge(out, parts):
    ds = [json.load(open(p)) for p in parts]
    n = sum(d["reps"] for d in ds)
    ge, le = (sum(np.array(d[k]) for d in ds) for k in ("ge", "le"))
    p = np.minimum(1, 2 * np.minimum(1 + ge, 1 + le) / (n + 1))
    names = ["all ancestors, A-like", "all ancestors, B-like", "shared ancestors, pair"]
    floor = 2 / (n + 1)
    pools = dict(zip("AB", ds[0]["pools"]))
    res = {"replicates": n, "workers": len(ds), "seed": SEED, "swap_rounds": ROUNDS, "controls_per_pool": N_CONTROLS,
           "pool_sizes": {k: {"M2": v[0], "M1": v[1]} for k, v in pools.items()}, "smallest_possible_p": floor, "tests": {}}
    for i, nm in enumerate(names):
        res["tests"][nm] = {"target_observed": ds[0]["obs"][i][0], "target_p": float(p[i][0])}
        for scheme, lo in (("M2", 1), ("M1", 1 + N_CONTROLS)):
            c = p[i][lo:lo + N_CONTROLS]
            res["tests"][nm][scheme] = {"observed": ds[0]["obs"][i][lo:lo + N_CONTROLS],
                                        "p": [round(float(x), 6) for x in c], "p_below_0.05": int((c < 0.05).sum()),
                                        "p_below_0.01": int((c < 0.01).sum()), "at_smallest_p": int((c <= floor + 1e-12).sum())}
    json.dump(res, open(out, "w"), indent=1)
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    if sys.argv[1] == "merge":
        merge(sys.argv[2], sys.argv[3:])
    elif sys.argv[1] == "all":
        parts = [f"{sys.argv[3]}.part{w}" for w in range(4)]
        jobs = [subprocess.Popen([sys.executable, os.path.abspath(__file__), str(w), sys.argv[2], part])
                for w, part in enumerate(parts)]
        if any([j.wait() for j in jobs]):
            sys.exit("a worker failed")
        merge(sys.argv[3], parts)
    else:
        run(int(sys.argv[1]), int(sys.argv[2]), sys.argv[3])
