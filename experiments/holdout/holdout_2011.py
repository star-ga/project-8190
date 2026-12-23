"""2011 holdout test: scanner and v8.23 control generator.

Usage:
  python3 -I holdout_2011.py freeze <out_controls.json>
  python3 -I holdout_2011.py selftest
  python3 -I holdout_2011.py run <raw_dir> <controls.json> <out.json> [workers]
"""
import glob
import json
import lzma
import os
import random
import sys
from multiprocessing import Pool

import numpy as np

TARGET = 0x23ECEB
START_TS, END_TS = 1293840000, 1325376000
N_CONTROLS = 10000
SEED = 20261216


def rev24(x):
    return ((x & 0xFF) << 16) | (x & 0xFF00) | (x >> 16)


def make_controls():
    rng = random.Random(SEED)
    target_cls = {TARGET, rev24(TARGET)}
    seen, out = set(), []
    while len(out) < N_CONTROLS:
        x = rng.getrandbits(24)
        if (x >> 16) == (x & 0xFF):
            continue
        cls = frozenset((x, rev24(x)))
        if cls == target_cls or cls in seen:
            continue
        seen.add(cls)
        out.append(x)
    return out


def build_lookup(controls):
    lut = np.zeros(1 << 24, dtype=np.int16)
    lut[TARGET] = 1
    lut[rev24(TARGET)] = 1
    for j, x in enumerate(controls):
        lut[x] = j + 2
        lut[rev24(x)] = j + 2
    return lut


def scan_scripts(scripts, tx_ids, lut):
    """scripts: list of bytes; tx_ids: list of int per script.
    Returns unique (tx, cls) pairs as two arrays and the window positions of class 1."""
    lengths = np.fromiter((len(s) for s in scripts), dtype=np.int64, count=len(scripts))
    total = int(lengths.sum())
    if total < 3:
        return np.empty(0, np.int64), np.empty(0, np.int64), [], total, 0
    buf = np.frombuffer(b"".join(scripts), dtype=np.uint8).astype(np.int32)
    win = (buf[:-2] << 16) | (buf[1:-1] << 8) | buf[2:]
    valid = np.ones(total - 2, dtype=bool)
    ends = np.cumsum(lengths)
    starts = ends - lengths
    for k in (1, 2):
        pos = ends - k
        ok = (pos >= starts) & (pos < total - 2)
        valid[pos[ok]] = False
    cls = lut[win].astype(np.int64)
    cls[~valid] = 0
    hit = np.nonzero(cls)[0]
    txw = np.repeat(np.asarray(tx_ids, dtype=np.int64), lengths)[: total - 2]
    keys = np.unique(txw[hit] * 16384 + cls[hit])
    tpos = hit[cls[hit] == 1]
    tinfo = []
    for p in tpos:
        si = int(np.searchsorted(ends, p, side="right"))
        tinfo.append((si, int(p - starts[si])))
    return keys // 16384, keys % 16384, tinfo, total, int(valid.sum())


def read_jsonl(path):
    with lzma.open(path, "rt") as f:
        for line in f:
            if line.strip():
                yield json.loads(line)


def process_file(args):
    tx_path, lut_path = args
    lut = np.load(lut_path, mmap_mode="r")
    lut = np.asarray(lut)
    blk_path = tx_path.replace("enriched_transactions_", "blocks_")
    blocks = {b["number"]: b for b in read_jsonl(blk_path)}
    res = {"file": os.path.basename(tx_path), "tx": 0, "script_bytes": 0, "windows": 0,
           "script_bytes_nocb": 0, "windows_nocb": 0, "target_hits": [], "heights": [],
           "nonce_hits": [], "value_hits": []}
    for h, b in blocks.items():
        if START_TS <= b["timestamp"] < END_TS and int(b["nonce"], 16) == 2354411:
            res["nonce_hits"].append(h)
    scripts, owners, meta = [], [], []
    for t, tx in enumerate(read_jsonl(tx_path)):
        if not (START_TS <= tx["block_timestamp"] < END_TS):
            continue
        res["tx"] += 1
        res["heights"].append(tx["block_number"])
        gid = len(meta)
        meta.append((tx["block_number"], tx["index"], tx["hash"]))
        if tx["is_coinbase"]:
            cb = blocks[tx["block_number"]].get("coinbase_param") or ""
            scripts.append(bytes.fromhex(cb)); owners.append(gid)
            meta[-1] = meta[-1] + ([("coinbase", 0, len(scripts) - 1)],)
        else:
            meta[-1] = meta[-1] + ([],)
        for i, inp in enumerate(tx["inputs"]):
            scripts.append(bytes.fromhex(inp.get("script_hex") or "")); owners.append(gid)
            meta[-1][3].append(("in", i, len(scripts) - 1))
        for o in tx["outputs"]:
            scripts.append(bytes.fromhex(o.get("script_hex") or "")); owners.append(gid)
            meta[-1][3].append(("out", o["index"], len(scripts) - 1))
            if o.get("value") == 2354411:
                res["value_hits"].append([tx["block_number"], tx["index"], tx["hash"]])
    cb_flags = np.zeros(len(scripts), dtype=bool)
    for m in meta:
        for kind, _, si in m[3]:
            if kind == "coinbase":
                cb_flags[si] = True
    tx_a, cls_a, tinfo, total, nwin = scan_scripts(scripts, owners, lut)
    res["script_bytes"], res["windows"] = total, nwin
    counts_all = np.bincount(cls_a, minlength=N_CONTROLS + 2)
    nocb = [s for s, f in zip(scripts, cb_flags) if not f]
    nocb_own = [o for o, f in zip(owners, cb_flags) if not f]
    tx_b, cls_b, _, total_b, nwin_b = scan_scripts(nocb, nocb_own, lut)
    res["script_bytes_nocb"], res["windows_nocb"] = total_b, nwin_b
    counts_nocb = np.bincount(cls_b, minlength=N_CONTROLS + 2)
    si_to_loc = {}
    for gid, m in enumerate(meta):
        for kind, idx, si in m[3]:
            si_to_loc[si] = (gid, kind, idx)
    for si, off in tinfo:
        gid, kind, idx = si_to_loc[si]
        s = scripts[si]
        res["target_hits"].append({"height": meta[gid][0], "index": meta[gid][1], "txid": meta[gid][2],
                                   "script": kind, "script_index": idx, "offset": off,
                                   "pattern": s[off:off + 3].hex(), "script_len": len(s),
                                   "context": s[max(0, off - 6):off + 9].hex()})
    hs = res.pop("heights")
    res["hmin"], res["hmax"] = (min(hs), max(hs)) if hs else (None, None)
    return res, counts_all.tolist(), counts_nocb.tolist()


def selftest():
    controls = make_controls()
    lut = build_lookup(controls)
    c0 = controls[0].to_bytes(3, "big")
    scripts = [b"\x00\x23\xec", b"\xeb\x00",  # target split across boundary: must NOT count
               b"\x11\x23\xec\xeb\x22", b"\xeb\xec\x23",  # tx1: two hits, counts once
               c0[::-1] + b"\x00"]  # tx2: control 0 reversed
    owners = [0, 0, 1, 1, 2]
    tx, cls, tinfo, total, nwin = scan_scripts(scripts, owners, lut)
    pairs = sorted(zip(tx.tolist(), cls.tolist()))
    assert (0, 1) not in pairs, pairs
    assert (1, 1) in pairs and (2, 2) in pairs, pairs
    assert len([p for p in pairs if p[1] == 1]) == 1
    assert len(tinfo) == 2, tinfo
    # naive cross-check on random data
    rng = random.Random(1)
    scr = [bytes(rng.getrandbits(8) for _ in range(rng.randint(0, 40))) for _ in range(3000)]
    scr[17] = b"\x01\x23\xec\xeb"
    own = [i // 3 for i in range(len(scr))]
    tx, cls, _, _, _ = scan_scripts(scr, own, lut)
    got = set(zip(tx.tolist(), cls.tolist()))
    want = set()
    pats = {TARGET: 1, rev24(TARGET): 1}
    for j, x in enumerate(controls):
        pats[x] = j + 2; pats[rev24(x)] = j + 2
    for i, s in enumerate(scr):
        for p in range(len(s) - 2):
            v = int.from_bytes(s[p:p + 3], "big")
            if v in pats:
                want.add((own[i], pats[v]))
    assert got == want, (len(got), len(want))
    print("selftest OK", len(want), "pairs; target found in planted script")


def main():
    mode = sys.argv[1]
    if mode == "freeze":
        c = make_controls()
        json.dump({"seed": SEED, "n": len(c), "controls_hex": [f"{x:06x}" for x in c]},
                  open(sys.argv[2], "w"), indent=0)
        print("controls", len(c), "first", f"{c[0]:06x}")
    elif mode == "selftest":
        selftest()
    elif mode == "run":
        raw, cpath, out = sys.argv[2], sys.argv[3], sys.argv[4]
        workers = int(sys.argv[5]) if len(sys.argv) > 5 else 4
        controls = [int(h, 16) for h in json.load(open(cpath))["controls_hex"]]
        assert controls == make_controls(), "controls file differs from frozen generator"
        lut_path = out + ".lut.npy"
        np.save(lut_path, build_lookup(controls))
        files = sorted(glob.glob(os.path.join(raw, "**", "enriched_transactions_*.json.xz"), recursive=True))
        tot_a = np.zeros(N_CONTROLS + 2, np.int64); tot_b = np.zeros(N_CONTROLS + 2, np.int64)
        per_file, hits, nonce, value = [], [], [], []
        with Pool(workers) as pool:
            for k, (r, ca, cb) in enumerate(pool.imap_unordered(process_file, [(f, lut_path) for f in files])):
                tot_a += np.array(ca); tot_b += np.array(cb)
                hits += r.pop("target_hits"); nonce += r.pop("nonce_hits"); value += r.pop("value_hits")
                per_file.append(r)
                if k % 25 == 0:
                    print(f"{k + 1}/{len(files)} files", flush=True)
        os.remove(lut_path)

        def endpoint(tot):
            T = int(tot[1]); C = tot[2:]
            return {"T": T, "p_rank": (1 + int((C >= T).sum())) / (N_CONTROLS + 1),
                    "controls_ge_T": int((C >= T).sum()), "controls_with_any": int((C > 0).sum()),
                    "control_mean": float(C.mean()), "control_median": float(np.median(C)),
                    "histogram_0_to_15_plus": [int((C == i).sum()) for i in range(15)] + [int((C >= 15).sum())]}
        hmins = [r["hmin"] for r in per_file if r["hmin"] is not None]
        hmaxs = [r["hmax"] for r in per_file if r["hmax"] is not None]
        summary = {"protocol": "2011 holdout, frozen rule",
                   "files": len(files), "transactions": sum(r["tx"] for r in per_file),
                   "height_min": min(hmins), "height_max": max(hmaxs),
                   "script_bytes": sum(r["script_bytes"] for r in per_file),
                   "eligible_windows": sum(r["windows"] for r in per_file),
                   "script_bytes_nocb": sum(r["script_bytes_nocb"] for r in per_file),
                   "eligible_windows_nocb": sum(r["windows_nocb"] for r in per_file),
                   "primary_with_coinbase": endpoint(tot_a),
                   "secondary_without_coinbase": endpoint(tot_b),
                   "target_hits": sorted(hits, key=lambda h: (h["height"], h["index"])),
                   "nonce_eq_2354411": sorted(nonce), "output_value_eq_2354411": value,
                   "control_counts_primary": tot_a[2:].tolist()}
        json.dump(summary, open(out, "w"), indent=1)
        s = {k: v for k, v in summary.items() if k not in ("control_counts_primary",)}
        print(json.dumps(s, indent=1)[:4000])


if __name__ == "__main__":
    main()
