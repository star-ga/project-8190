"""The two byte-order matches (blocks 84,201 and 93,091) and their reported ancestry.

Reads the 2009-2010 enriched-transaction files and recomputes:
  - the byte positions of 23 EC EB / EB EC 23 in the two target transactions,
  - ancestor counts, shared ancestors, the nearest common ancestor by combined distance,
  - the downstream meeting point of B and the block-170 payment output.
The archives hold the FairOnChain files (see README.md) in the folders 2009/ and 2010/.
Usage: python3 ancestry_check.py <folder with the four archives> <out.json>
"""
from __future__ import annotations

import io
import json
import lzma
import os
import sys
import zipfile
from collections import deque

ZIPS = ["SATOSHI_2009_part01.zip", "SATOSHI_2010_01-06_part01.zip", "SATOSHI_2010_07-12_part01.zip",
        "SATOSHI_2010_12_part01.zip"]
A_TX = "e5d2ec9b70f333b85127702b4c337aaecd9e422e6e22d072ea261e5df0e14a5a"
B_TX = "180fa54461f71b306df4631f36b48adce21f18fb83cfc74bedf2e12b42db829f"
F_TX = "f4184fc596403b9d638783cf57adfe4c75c605f6356fbc91338530e9831e9e16"
PATTERNS = {"23eceb": "big-endian 23 EC EB", "ebec23": "little-endian EB EC 23"}


def byte_hits(hexs: str) -> list[tuple[str, int]]:
    out = []
    for pat in PATTERNS:
        i = hexs.find(pat)
        while i >= 0:
            if i % 2 == 0:
                out.append((pat, i // 2))
            i = hexs.find(pat, i + 1)
    return out


def load(arch: str) -> tuple[dict, dict]:
    txs: dict = {}  # (height, index) -> record (slim)
    for zn in ZIPS:
        with zipfile.ZipFile(os.path.join(arch, zn)) as z:
            for name in z.namelist():
                if "enriched_transactions" not in name or not name.startswith(("2009/", "2010/")):
                    continue
                raw = lzma.decompress(z.read(name))
                for line in io.BytesIO(raw):
                    d = json.loads(line)
                    key = (d["block_number"], d["index"])
                    if key in txs:
                        continue
                    txs[key] = {"hash": d["hash"], "h": d["block_number"], "ts": d["block_timestamp"],
                                "parents": [(i["spent_transaction_hash"], i["spent_output_index"])
                                            for i in d["inputs"] if i.get("spent_transaction_hash")],
                                # scripts kept only for the two targets (memory)
                                "in_scripts": [i.get("script_hex") or "" for i in d["inputs"]]
                                if d["hash"] in (A_TX, B_TX) else [],
                                "out_scripts": [o.get("script_hex") or "" for o in d["outputs"]]
                                if d["hash"] in (A_TX, B_TX) else [],
                                "nout": len(d["outputs"])}
    occ: dict = {}
    for key, t in txs.items():
        occ.setdefault(t["hash"], []).append(key)
    for v in occ.values():
        v.sort()
    return txs, occ


def resolve(occ: dict, txid: str, height: int):
    best = None
    for key in occ.get(txid, []):
        if key[0] <= height:
            best = key
    return best


def build(txs: dict, occ: dict):
    parents, children, unresolved = {}, {}, 0
    out_children: dict = {}  # (parent key, vout) -> child keys
    for key, t in txs.items():
        ps = []
        for txid, vout in t["parents"]:
            pk = resolve(occ, txid, key[0])
            if pk is None:
                unresolved += 1
                continue
            ps.append(pk)
            children.setdefault(pk, []).append(key)
            out_children.setdefault((pk, vout), []).append(key)
        parents[key] = ps
    return parents, children, out_children, unresolved


def bfs(start_keys, nbrs: dict) -> dict:
    dist = {k: 0 for k in start_keys}
    q = deque(start_keys)
    while q:
        u = q.popleft()
        for v in nbrs.get(u, ()):
            if v not in dist:
                dist[v] = dist[u] + 1
                q.append(v)
    return dist


def main(arch: str, out_path: str) -> None:
    txs, occ = load(arch)
    parents, children, out_children, unresolved = build(txs, occ)
    a, b, f = occ[A_TX][-1], occ[B_TX][-1], occ[F_TX][-1]
    res = {"tx_records": len(txs), "distinct_txids": len(occ), "unresolved_parent_refs": unresolved,
           "max_height": max(k[0] for k in txs)}
    for lab, k in (("A", a), ("B", b)):
        t = txs[k]
        res[lab] = {"key": list(k), "txid": t["hash"],
                    "input_hits": [[j, p, o] for j, s in enumerate(t["in_scripts"]) for p, o in byte_hits(s)],
                    "output_hits": [[j, p, o] for j, s in enumerate(t["out_scripts"]) for p, o in byte_hits(s)]}
    da = bfs([a], parents)
    db = bfs([b], parents)
    anc_a, anc_b = set(da) - {a}, set(db) - {b}
    shared = anc_a & anc_b
    coin = lambda s: sum(1 for k in s if not txs[k]["parents"])  # noqa: E731
    best = min(shared, key=lambda k: (da[k] + db[k], k)) if shared else None
    res["ancestry"] = {"ancestors_A": len(anc_a), "ancestors_B": len(anc_b), "shared": len(shared),
                       "coinbase_ancestors_A": coin(anc_a), "coinbase_ancestors_B": coin(anc_b),
                       "shared_coinbase": coin(shared),
                       "descendants_A": len(bfs([a], children)) - 1, "descendants_B": len(bfs([b], children)) - 1,
                       "nearest_common_ancestor": None if best is None else {
                           "key": list(best), "txid": txs[best]["hash"], "ts": txs[best]["ts"],
                           "dist_A": da[best], "dist_B": db[best]}}
    # downstream: B and F output 0 (10 BTC payment)
    f0 = out_children.get((f, 0), [])
    dfo = bfs(f0, children)
    dfo = {k: v + 1 for k, v in dfo.items()}
    dbd = bfs([b], children)
    common = (set(dfo) & set(dbd)) - {b}
    meet = min(common, key=lambda k: (dfo[k] + dbd[k], k)) if common else None
    res["downstream_B_F0"] = {"shared_descendants": len(common), "meet": None if meet is None else {
        "key": list(meet), "txid": txs[meet]["hash"], "ts": txs[meet]["ts"], "dist_F": dfo[meet],
        "dist_B": dbd[meet]}, "F_output0_first_spend_heights": sorted(k[0] for k in f0),
        "F_output1_first_spend_heights": sorted(k[0] for k in out_children.get((f, 1), []))}
    with open(out_path, "w") as fh:
        json.dump(res, fh, indent=1)
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
