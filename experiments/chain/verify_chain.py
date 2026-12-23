"""Check the chain files from first principles: every header hash, proof of work, Merkle root and transaction id.

  * the Genesis block is checked too (previous hash = 32 zero bytes) against the constants of Bitcoin v0.1.0
  * blocks are deduplicated by block hash and transactions by (block hash, index) before any count
  * the two coinbase ids that occur twice in the real chain (BIP30) are kept as chain records
  * counts are per calendar year of the block time (UTC); 1 January 2012 is outside 2009-2011
Writes chain_verification.json, chain_dedupe.json, tx_accounting.json and chain_coverage.json.
Usage: python3 verify_chain.py --raw DIR --out DIR [--workers N]
"""
import glob
import json
import multiprocessing
import os
import re
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "holdout"))
import config  # noqa: E402
import chain_validate as cv  # noqa: E402

BIP30_HEIGHTS = {91722, 91812, 91842, 91880}   # known real-chain duplicate coinbase txids
FNAME = re.compile(r"^(blocks|enriched_transactions)_(\d+)_(\d+)\.json\.xz$")


def year_of(ts):
    return datetime.fromtimestamp(ts, timezone.utc).year


def list_files(raw):
    """Return {range: {"blocks": path, "tx": path}} plus a list of every file with its range."""
    rows, pairs = [], defaultdict(dict)
    for p in sorted(glob.glob(os.path.join(raw, "**", "*.json.xz"), recursive=True)):
        m = FNAME.match(os.path.basename(p))
        if not m:
            continue
        kind = "blocks" if m.group(1) == "blocks" else "tx"
        lo, hi = int(m.group(2)), int(m.group(3))
        rows.append((kind, lo, hi, os.path.relpath(p, raw)))
        pairs[(lo, hi)].setdefault(kind, []).append(p)
    return rows, pairs


def process_pair(args):
    """Worker: read one blocks file and its paired tx file; recompute every txid."""
    key, bpaths, tpaths = args
    rep = {"key": key, "blocks": [], "tx": [], "tx_hash_mismatch": 0, "tx_hash_mismatch_examples": [],
           "missing_script_hex": 0, "pair_block_missing": 0, "block_hash_field_mismatch": 0,
           "ts_field_mismatch": 0, "errors": []}
    cb, bhash, bts = {}, {}, {}
    for p in bpaths:
        try:
            for b in cv.read_jsonl_plain(p):
                rep["blocks"].append((b["number"], b["hash"], b["version"], b["merkle_root"], b["timestamp"],
                                      b["bits"], b["nonce"], b["transaction_count"]))
                cb[b["number"]], bhash[b["number"]], bts[b["number"]] = b.get("coinbase_param"), b["hash"], b["timestamp"]
        except Exception as e:  # corrupt xz: reported, never swallowed
            rep["errors"].append(f"{os.path.basename(p)}: {e}")
    for p in tpaths:
        try:
            for tx in cv.read_jsonl_plain(p):
                n = tx["block_number"]
                if n not in cb:
                    rep["pair_block_missing"] += 1
                    continue
                if tx["block_hash"] != bhash[n]:
                    rep["block_hash_field_mismatch"] += 1
                if tx["block_timestamp"] != bts[n]:
                    rep["ts_field_mismatch"] += 1
                if not tx["is_coinbase"]:
                    for io in tx["inputs"] + tx["outputs"]:
                        if io.get("script_hex") is None:
                            rep["missing_script_hex"] += 1
                h = cv.dsha(cv.tx_bytes(tx, cb[n]))[::-1].hex()
                if h != tx["hash"]:
                    rep["tx_hash_mismatch"] += 1
                    if len(rep["tx_hash_mismatch_examples"]) < 5:
                        rep["tx_hash_mismatch_examples"].append(tx["hash"])
                rep["tx"].append((tx["hash"], n, tx["index"]))
        except Exception as e:
            rep["errors"].append(f"{os.path.basename(p)}: {e}")
    return rep


def pow_ok(hash_hex, bits_hex):
    bits = int(bits_hex, 16)
    exp, mant = bits >> 24, bits & 0xFFFFFF
    return int(hash_hex, 16) <= mant * (1 << (8 * (exp - 3)))


def verify_chain(blocks, txs_by_block, expect_genesis=True):
    """blocks: {height: (hash, version, merkle, ts, bits, nonce, txcount)}; txs_by_block: {height: [(index, txid)]}."""
    out = {"headers_verified": 0, "header_mismatch": [], "merkle_checked": 0, "merkle_mismatch": [],
           "tx_count_mismatch": [], "tx_index_gap_blocks": [], "pow_fail": [], "genesis_checked": False}
    for n in sorted(blocks):
        h, ver, mer, ts, bits, nonce, cnt = blocks[n]
        prev = "00" * 32 if n == 0 else blocks.get(n - 1, (None,))[0]
        if prev is None:
            out["header_mismatch"].append([n, "previous block absent"])
            continue
        rec = cv.header_hash({"version": ver, "merkle_root": mer, "timestamp": ts, "bits": bits, "nonce": nonce}, prev)
        out["headers_verified"] += 1
        if rec != h:
            out["header_mismatch"].append([n, "hash"])
        if not pow_ok(h, bits):
            out["pow_fail"].append(n)
        got = sorted(txs_by_block.get(n, []))
        if len(got) != cnt:
            out["tx_count_mismatch"].append([n, cnt, len(got)])
        elif [i for i, _ in got] != list(range(cnt)):
            out["tx_index_gap_blocks"].append(n)
        elif got:
            out["merkle_checked"] += 1
            if cv.merkle([bytes.fromhex(t)[::-1] for _, t in got]) != mer:
                out["merkle_mismatch"].append(n)
    if expect_genesis and 0 in blocks:
        out["genesis_checked"] = True
        out["genesis_hash_matches_constant"] = blocks[0][0] == config.GENESIS_HASH
        out["genesis_merkle_matches_constant"] = blocks[0][2] == config.GENESIS_MERKLE
    return out


def boundary_report(ts_by_h):
    rep = {}
    for label, b in (("2010-01-01", config.TS_2010), ("2011-01-01", config.TS_2011), ("2012-01-01", config.TS_2012)):
        ge = [h for h, t in ts_by_h.items() if t >= b]
        lt = [h for h, t in ts_by_h.items() if t < b]
        first_ge, last_lt = (min(ge) if ge else None), (max(lt) if lt else None)
        inversions = sorted(h for h in lt if first_ge is not None and h > first_ge)
        rep[label] = {"boundary_ts": b, "first_height_ts_ge": first_ge, "last_height_ts_lt": last_lt,
                      "blocks_before_boundary_but_higher_than_first_after": inversions}
    return rep


def main():
    a = config.base_parser(__doc__).parse_args()
    raw, out = config.raw_dir(a.raw), config.out_dir(a.out)
    workers = max(1, min(a.workers, 4))
    rows, pairs = list_files(raw)
    if not rows:
        sys.exit(f"no chain files under {raw}")
    jobs = [(k, v.get("blocks", []), v.get("tx", [])) for k, v in sorted(pairs.items())]
    unpaired = [k for k, v in pairs.items() if "blocks" not in v or "tx" not in v]
    reps = []
    with multiprocessing.get_context("fork").Pool(workers) as pool:
        for i, r in enumerate(pool.imap_unordered(process_pair, jobs, chunksize=4)):
            reps.append(r)
            if i % 200 == 0:
                print(f"{i + 1}/{len(jobs)} file pairs", flush=True)
    reps.sort(key=lambda r: r["key"])

    # ---- dedupe: blocks by hash, transactions by (block hash, index) ----
    block_recs = [(b, r["key"]) for r in reps for b in r["blocks"]]
    by_hash, src_of = {}, {}
    for b, key in block_recs:
        by_hash.setdefault(b[1], b)
        src_of.setdefault(b[0], key)
    heights_to_hashes = defaultdict(set)
    for b, _ in block_recs:
        heights_to_hashes[b[0]].add(b[1])
    hash_of = {b[0]: b[1] for b in by_hash.values()}
    blocks = {b[0]: (b[1], b[2], b[3], b[4], b[5], b[6], b[7]) for b in by_hash.values()}
    seen, txs_by_block, txid_loc = set(), defaultdict(list), defaultdict(list)
    n_tx_records = 0
    for r in reps:
        for txid, n, idx in r["tx"]:
            n_tx_records += 1
            k = (hash_of[n], idx)
            if k in seen:
                continue
            seen.add(k)
            txs_by_block[n].append((idx, txid))
            txid_loc[txid].append((n, idx))
    dup_txid = {t: v for t, v in txid_loc.items() if len(v) > 1}
    expected = [t for t, v in dup_txid.items() if {n for n, _ in v} <= BIP30_HEIGHTS]
    dedupe = {
        "block_records_read": len(block_recs), "distinct_block_hashes": len(by_hash),
        "duplicate_block_records": len(block_recs) - len(by_hash),
        "heights_with_more_than_one_hash": sorted(h for h, s in heights_to_hashes.items() if len(s) > 1),
        "tx_records_read": n_tx_records, "distinct_tx_records_block_hash_index": len(seen),
        "duplicate_tx_records": n_tx_records - len(seen), "distinct_txids": len(txid_loc),
        "txids_in_more_than_one_block_or_index": len(dup_txid),
        "bip30_known_heights": sorted(BIP30_HEIGHTS),
        "bip30_duplicate_txids": [{"txid": t, "locations_height_index": dup_txid[t]} for t in sorted(expected)],
        "unexpected_duplicate_txids": [{"txid": t, "locations_height_index": v} for t, v in sorted(dup_txid.items())
                                       if t not in expected],
        "duplicate_txid_records_kept_as_real_chain_records": sum(len(dup_txid[t]) - 1 for t in expected),
        "distinct_txids_after_collapsing_bip30": len(txid_loc),
        "file_pair_count": len(jobs), "unpaired_height_ranges": unpaired,
    }
    overlaps = []
    for kind in ("blocks", "tx"):
        rs = sorted((lo, hi) for k, lo, hi, _ in rows if k == kind)
        for (a1, b1), (a2, b2) in zip(rs, rs[1:]):
            if a2 <= b1:
                overlaps.append({"kind": kind, "a": [a1, b1], "b": [a2, b2]})
    dedupe["height_range_overlaps_between_raw_files"] = overlaps
    dedupe["same_range_in_more_than_one_file"] = sorted(
        {f"{k[0]}-{k[1]}" for k, v in pairs.items() if len(v.get("blocks", [])) > 1 or len(v.get("tx", [])) > 1})

    ver = verify_chain(blocks, txs_by_block)
    heights = sorted(blocks)
    gaps = [h for h in range(heights[0], heights[-1] + 1) if h not in blocks]
    ver.update({
        "blocks": len(blocks), "height_min": heights[0], "height_max": heights[-1], "height_gaps": gaps[:100],
        "height_gap_count": len(gaps),
        "tx_hash_recomputed": sum(len(r["tx"]) for r in reps),
        "tx_hash_mismatch": sum(r["tx_hash_mismatch"] for r in reps),
        "tx_hash_mismatch_examples": [x for r in reps for x in r["tx_hash_mismatch_examples"]][:10],
        "missing_script_hex": sum(r["missing_script_hex"] for r in reps),
        "tx_block_hash_field_mismatch": sum(r["block_hash_field_mismatch"] for r in reps),
        "tx_timestamp_field_mismatch": sum(r["ts_field_mismatch"] for r in reps),
        "tx_without_paired_block": sum(r["pair_block_missing"] for r in reps),
        "read_errors": [e for r in reps for e in r["errors"]],
    })

    # ---- per calendar year ----
    ts_by_h = {h: blocks[h][3] for h in blocks}
    years = defaultdict(lambda: {"heights": [], "tx_records": 0, "tx_by_block_transaction_count": 0})
    for h in heights:
        y = year_of(ts_by_h[h])
        years[y]["heights"].append(h)
        years[y]["tx_records"] += len(txs_by_block.get(h, []))
        years[y]["tx_by_block_transaction_count"] += blocks[h][6]
    per_year = {}
    for y in sorted(years):
        hs = years[y]["heights"]
        per_year[str(y)] = {"first_height": min(hs), "last_height": max(hs), "blocks": len(hs),
                            "heights_contiguous": hs == list(range(min(hs), max(hs) + 1)),
                            "tx_records": years[y]["tx_records"],
                            "tx_by_block_transaction_count": years[y]["tx_by_block_transaction_count"],
                            "first_ts_utc": datetime.fromtimestamp(min(ts_by_h[h] for h in hs), timezone.utc).isoformat(),
                            "last_ts_utc": datetime.fromtimestamp(max(ts_by_h[h] for h in hs), timezone.utc).isoformat()}
    in_3y = sum(v["tx_records"] for y, v in per_year.items() if y in ("2009", "2010", "2011"))
    total_tx = len(seen)
    outside = {y: v for y, v in per_year.items() if y not in ("2009", "2010", "2011")}
    outside_blocks = [h for h in heights if str(year_of(ts_by_h[h])) in outside]
    src_files = Counter(f"{src_of[h][0]:08d}-{src_of[h][1]:08d}" for h in outside_blocks)
    acct = {"combined_distinct_tx_records": total_tx, "sum_of_2009_2010_2011_year_totals": in_3y,
            "difference": total_tx - in_3y,
            "difference_by_year_outside_2009_2011": {y: v["tx_records"] for y, v in outside.items()},
            "outside_blocks": {"count": len(outside_blocks), "height_min": min(outside_blocks, default=None),
                               "height_max": max(outside_blocks, default=None),
                               "ts_min_utc": datetime.fromtimestamp(min((ts_by_h[h] for h in outside_blocks), default=0), timezone.utc).isoformat(),
                               "ts_max_utc": datetime.fromtimestamp(max((ts_by_h[h] for h in outside_blocks), default=0), timezone.utc).isoformat(),
                               "source_height_range_files": dict(src_files),
                               "tx_in_those_blocks": sum(len(txs_by_block.get(h, [])) for h in outside_blocks)},
            "pre_2009_blocks": sum(1 for y in years if y < 2009)}
    cov = {"note": "calendar year = UTC year of the block timestamp; counts are after dedupe by block hash and (block hash, index)",
           "heights_present_min": heights[0], "heights_present_max": heights[-1], "blocks_present": len(blocks),
           "height_gap_count": len(gaps), "transactions_total": total_tx, "per_calendar_year": per_year,
           "boundaries": boundary_report(ts_by_h),
           "boundary_blocks_outside_2009_2011": {"count": len(outside_blocks), "heights": outside_blocks[:3] + (["..."] if len(outside_blocks) > 6 else []) + outside_blocks[-3:] if outside_blocks else [],
                                                 "years": sorted(outside)},
           "headers_verified_including_genesis": ver["headers_verified"],
           "header_mismatch": len(ver["header_mismatch"]), "merkle_mismatch": len(ver["merkle_mismatch"]),
           "tx_hash_recomputed": ver["tx_hash_recomputed"], "tx_hash_mismatch": ver["tx_hash_mismatch"]}
    for name, obj in (("chain_coverage.json", cov), ("chain_dedupe.json", dedupe),
                      ("chain_verification.json", ver), ("tx_accounting.json", acct)):
        with open(os.path.join(out, name), "w") as f:
            json.dump(obj, f, indent=1, sort_keys=True)
    print(json.dumps({"coverage": cov, "accounting": acct}, indent=1)[:6000])
    print(json.dumps({k: dedupe[k] for k in dedupe if not isinstance(dedupe[k], list) or len(dedupe[k]) < 6}, indent=1))
    print(json.dumps({k: ver[k] for k in ver if not isinstance(ver[k], list) or len(ver[k]) < 6}, indent=1))


if __name__ == "__main__":
    main()
