"""Build graph.npz, the transaction graph of heights 0-100,409, from the chain files of 2009 and 2010.

Nodes are transactions in (height, index) order. Edges go from a transaction to each distinct parent. A reused id
(BIP30) resolves to its latest occurrence before the spender. PATT marks scripts that hold 2,354,411 in a byte order.
Usage: python3 build_graph.py <raw folder> <out.npz> [--compare graph.npz]
"""
import glob
import json
import lzma
import os
import re
import sys

import numpy as np

P2PKH = re.compile(r"76a914[0-9a-f]{40}88ac")
PATTERNS = (bytes.fromhex("23eceb"), bytes.fromhex("ebec23"))


def script_class(s):
    """1 = pay to public key, 2 = pay to public key hash, 3 = other. A coinbase transaction has class 0."""
    if s is None:
        return 3
    if s.endswith("ac") and ((s.startswith("41") and len(s) == 134) or (s.startswith("21") and len(s) == 70)):
        return 1
    return 2 if P2PKH.fullmatch(s) else 3


def record(t):
    cb, outs = bool(t["is_coinbase"]), t["outputs"]
    ins = [] if cb else t["inputs"]
    own = len(ins) == 1 and len(outs) == 1 and ins[0].get("addresses") and ins[0]["addresses"] == outs[0].get("addresses")
    scripts = [bytes.fromhex(x.get("script_hex") or "") for x in ins + outs]
    value = t["output_value"] if t.get("output_value") is not None else sum(o["value"] for o in outs)
    return {"H": t["block_number"], "I": t["index"], "CB": cb, "NIN": len(ins), "NOUT": len(outs), "FEE": t.get("fee") or 0,
            "OUTV": value, "CLS": 0 if cb else script_class(outs[0]["script_hex"] if outs else None), "SELF": bool(own),
            "PATT": any(p in s for s in scripts for p in PATTERNS), "hash": t["hash"],
            "parents": [i["spent_transaction_hash"] for i in ins]}


def main(raw, out, compare=None):
    rows = []
    for year in ("2009", "2010"):
        for path in sorted(glob.glob(os.path.join(raw, year, "**", "enriched_transactions_*.json.xz"), recursive=True)):
            with lzma.open(path, "rt") as fh:
                rows += [record(json.loads(line)) for line in fh if line.strip()]
    rows.sort(key=lambda r: (r["H"], r["I"]))
    last, src, dst, depth = {}, [], [], np.zeros(len(rows), dtype=np.int32)
    for k, r in enumerate(rows):
        parents = list(dict.fromkeys(last[h] for h in r["parents"]))   # KeyError = a parent is missing from the files
        src += [k] * len(parents)
        dst += parents
        depth[k] = 1 + max(depth[j] for j in parents) if parents else 0
        last[r["hash"]] = k
    arrays = {c: np.array([r[c] for r in rows]) for c in ("H", "I", "CB", "NIN", "NOUT", "FEE", "OUTV", "CLS", "SELF", "PATT")}
    arrays |= {"src": np.array(src, dtype=np.int32), "dst": np.array(dst, dtype=np.int32), "depth": depth}
    np.savez_compressed(out, **arrays)
    print(f"{len(rows)} transactions, {len(src)} edges")
    if compare:
        ref = np.load(compare)
        bad = [k for k in ref.files if not np.array_equal(ref[k], arrays[k])]
        print("differs from the stored graph: " + ", ".join(bad) if bad else "identical to the stored graph")
        sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[4] if sys.argv[3:4] == ["--compare"] else None)
