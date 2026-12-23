"""2011 holdout with a supplied control list.

Uses the scanner functions of holdout_2011.py (build_lookup, process_file). Only the control loader differs: it accepts the v8.22 layout
(int list under "controls") or the v8.23 layout (hex list under "controls_hex"). The generator assertion of the
v8.23 runner is replaced by an exact SHA-256 check of the control file against --expect-sha256.
PRIMARY (v8.22 A.54) = coinbase input scripts EXCLUDED. SENSITIVITY (v8.23) = included.
Usage: python3 -I holdout_v826.py --controls FILE --expect-sha256 HEX --label L --out DIR [--raw DIR] [--workers N]"""
import glob
import hashlib
import json
import multiprocessing
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import config  # noqa: E402
import holdout_2011 as h  # noqa: E402


def load_controls(path, expect):
    raw = open(path, "rb").read()
    got = hashlib.sha256(raw).hexdigest()
    if got != expect:
        sys.exit(f"control file SHA-256 {got} != expected {expect}")
    j = json.loads(raw)
    vals = j["controls"] if "controls" in j else [int(x, 16) for x in j["controls_hex"]]
    if len(vals) != h.N_CONTROLS or len({frozenset((x, h.rev24(x))) for x in vals}) != h.N_CONTROLS:
        sys.exit("control list is not 10,000 distinct reversal classes")
    if any(frozenset((x, h.rev24(x))) == frozenset((h.TARGET, h.rev24(h.TARGET))) for x in vals):
        sys.exit("control list contains the target class")
    return [int(x) for x in vals], got


def endpoint(tot):
    T = int(tot[1]); C = tot[2:]
    return {"T": T, "p_rank": (1 + int((C >= T).sum())) / (h.N_CONTROLS + 1),
            "controls_ge_T": int((C >= T).sum()), "controls_with_any": int((C > 0).sum()),
            "control_mean": float(C.mean()), "control_median": float(np.median(C)),
            "control_min": int(C.min()), "control_max": int(C.max()),
            "control_quantiles_1_5_25_75_95_99": [float(np.percentile(C, q)) for q in (1, 5, 25, 75, 95, 99)],
            "full_histogram_value_count": {str(int(v)): int(c) for v, c in zip(*np.unique(C, return_counts=True))}}


def main():
    p = config.base_parser(__doc__)
    p.add_argument("--controls", required=True)
    p.add_argument("--expect-sha256", required=True)
    p.add_argument("--label", required=True)
    a = p.parse_args()
    out = config.out_dir(a.out)
    raw = config.raw_dir(a.raw)
    controls, ctl_sha = load_controls(a.controls, a.expect_sha256)
    h.START_TS, h.END_TS = config.TS_2011, config.TS_2012
    lut_path = os.path.join(out, f"{a.label}.lut.npy")
    np.save(lut_path, h.build_lookup(controls))
    files = sorted(glob.glob(os.path.join(raw, "**", "enriched_transactions_*.json.xz"), recursive=True))
    tot_a = np.zeros(h.N_CONTROLS + 2, np.int64); tot_b = np.zeros(h.N_CONTROLS + 2, np.int64)
    per_file, hits, nonce, value = [], [], [], []
    with multiprocessing.get_context("fork").Pool(min(a.workers, 4)) as pool:
        for k, (r, ca, cb) in enumerate(pool.imap_unordered(h.process_file, [(f, lut_path) for f in files])):
            tot_a += np.array(ca); tot_b += np.array(cb)
            hits += r.pop("target_hits"); nonce += r.pop("nonce_hits"); value += r.pop("value_hits")
            per_file.append(r)
            if k % 100 == 0:
                print(f"{k + 1}/{len(files)} files", flush=True)
    os.remove(lut_path)
    hmins = [r["hmin"] for r in per_file if r["hmin"] is not None]
    hmaxs = [r["hmax"] for r in per_file if r["hmax"] is not None]
    res = {"label": a.label, "controls_file_sha256": ctl_sha, "controls_first5": controls[:5],
           "window_utc": [h.START_TS, h.END_TS], "files": len(files),
           "transactions": sum(r["tx"] for r in per_file), "height_min": min(hmins), "height_max": max(hmaxs),
           "script_bytes": sum(r["script_bytes"] for r in per_file), "eligible_windows": sum(r["windows"] for r in per_file),
           "script_bytes_nocb": sum(r["script_bytes_nocb"] for r in per_file),
           "eligible_windows_nocb": sum(r["windows_nocb"] for r in per_file),
           "PRIMARY_v822_rule_coinbase_excluded": endpoint(tot_b),
           "SENSITIVITY_v823_rule_coinbase_included": endpoint(tot_a),
           "target_window_hits_total": len(hits),
           "distinct_tx_with_target_excluding_coinbase_scripts": len({(x["height"], x["index"]) for x in hits if x["script"] != "coinbase"}),
           "nonce_eq_2354411": sorted(nonce), "output_value_eq_2354411": value,
           "control_counts_primary_nocb": tot_b[2:].tolist(), "control_counts_sensitivity_cb": tot_a[2:].tolist()}
    with open(os.path.join(out, f"holdout_2011_{a.label}.json"), "w") as f:
        json.dump(res, f, indent=1)
    print(json.dumps({k: v for k, v in res.items() if not k.startswith("control_counts")}, indent=1)[:5000])


if __name__ == "__main__":
    main()
