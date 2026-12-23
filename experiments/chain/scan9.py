"""P3: nine-pattern scan of 2354411 = 0x23ECEB over reconstructed serialized blocks, heights 0-160,189.

Every hit is mapped to its field. The method and the data source are in README.md.
Usage: python3 -I scan9.py selftest | run --raw DIR --out DIR [--workers N]"""
import argparse
import bisect
import glob
import hashlib
import json
import lzma
import os
import struct
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from multiprocessing import get_context

PATTERNS = {
    "P1_dec_ascii": b"2354411", "P2_hex_ascii_lower": b"23eceb", "P3_hex_ascii_upper": b"23ECEB",
    "P4_u24_be": bytes.fromhex("23eceb"), "P5_u24_le": bytes.fromhex("ebec23"),
    "P6_u32_be": bytes.fromhex("0023eceb"), "P7_u32_le": bytes.fromhex("ebec2300"),
    "P8_u64_be": bytes.fromhex("000000000023eceb"), "P9_u64_le": bytes.fromhex("ebec230000000000"),
}
SUPPLEMENTARY = {"S1_hex_ascii_rev_lower": b"ebec23", "S2_hex_ascii_rev_upper": b"EBEC23"}
ALL = {**PATTERNS, **SUPPLEMENTARY}
N = 2354411
HIT_CAP = 20000
PREV = {}  # height -> block hash (display hex); set before the pool forks


def dsha(b):
    return hashlib.sha256(hashlib.sha256(b).digest()).digest()


def varint(n):
    if n < 0xfd:
        return bytes([n])
    if n <= 0xffff:
        return b"\xfd" + struct.pack("<H", n)
    if n <= 0xffffffff:
        return b"\xfe" + struct.pack("<I", n)
    return b"\xff" + struct.pack("<Q", n)


def tx_segments(tx, coinbase_script):
    """Same byte layout as v8.25 chain_validate.tx_bytes, with a field label per segment."""
    inputs = tx["inputs"]
    if tx["is_coinbase"] and not inputs:
        inputs = [{"script_hex": coinbase_script, "sequence": 0xffffffff}]
    seg = [("tx_version", struct.pack("<I", tx["version"])), ("tx_in_count", varint(len(inputs)))]
    for i in inputs:
        if tx["is_coinbase"]:
            prev, idx, lab = b"\x00" * 32, 0xffffffff, "coinbase_script"
            script = bytes.fromhex(i.get("script_hex") or coinbase_script or "")
        else:
            prev, idx, lab = bytes.fromhex(i["spent_transaction_hash"])[::-1], i["spent_output_index"], "input_script"
            script = bytes.fromhex(i["script_hex"] or "")
        seg += [("prev_hash", prev), ("prev_index", struct.pack("<I", idx)), ("script_len", varint(len(script))),
                (lab, script), ("sequence", struct.pack("<I", i["sequence"]))]
    seg.append(("tx_out_count", varint(len(tx["outputs"]))))
    for o in tx["outputs"]:
        s = bytes.fromhex(o["script_hex"] or "")
        seg += [("value", struct.pack("<q", o["value"])), ("script_len", varint(len(s))), ("output_script", s)]
    seg.append(("lock_time", struct.pack("<I", tx["lock_time"])))
    return seg


def header_bytes(b, prev_hash):
    return (struct.pack("<I", b["version"]) + bytes.fromhex(prev_hash)[::-1] + bytes.fromhex(b["merkle_root"])[::-1]
            + struct.pack("<I", b["timestamp"]) + struct.pack("<I", int(b["bits"], 16)) + struct.pack("<I", int(b["nonce"], 16)))


def find_all(buf, pat):
    out, i = [], buf.find(pat)
    while i >= 0:
        out.append(i)
        i = buf.find(pat, i + 1)
    return out


def scan_buffer(buf):
    return {k: find_all(buf, p) for k, p in ALL.items()}


def read_jsonl(path):
    with lzma.open(path, "rt") as f:
        for line in f:
            if line.strip():
                yield json.loads(line)


def year_label(ts):
    return str(datetime.fromtimestamp(ts, timezone.utc).year)


def process_pair(tx_path):
    blk_path = tx_path.replace("enriched_transactions_", "blocks_")
    blocks = {b["number"]: b for b in read_jsonl(blk_path)}
    txs = defaultdict(list)
    for tx in read_jsonl(tx_path):
        txs[tx["block_number"]].append(tx)
    r = {"blocks": 0, "tx": 0, "bytes_by_year": Counter(), "blocks_by_year": Counter(), "header_fail": [], "txid_fail": 0,
         "count_fail": [], "hits": [], "nonce_hits": [], "value_hits": [], "bytes_by_height": {}}
    for n in sorted(blocks):
        b = blocks[n]
        prev = "00" * 32 if n == 0 else PREV[n - 1]
        hb = header_bytes(b, prev)
        if dsha(hb)[::-1].hex() != b["hash"]:
            r["header_fail"].append(n)
        tl = sorted(txs.get(n, []), key=lambda t: t["index"])
        if len(tl) != b["transaction_count"] or [t["index"] for t in tl] != list(range(len(tl))):
            r["count_fail"].append(n)
        segs = [("header", hb, -1), ("block_tx_count", varint(b["transaction_count"]), -1)]
        for t in tl:
            ts = tx_segments(t, b.get("coinbase_param"))
            if dsha(b"".join(s for _, s in ts))[::-1].hex() != t["hash"]:
                r["txid_fail"] += 1
            segs += [(lab, s, t["index"]) for lab, s in ts]
            for o in t["outputs"]:
                if o.get("value") == N:
                    r["value_hits"].append([n, t["index"], t["hash"], year_label(b["timestamp"])])
        if int(b["nonce"], 16) == N:
            r["nonce_hits"].append([n, year_label(b["timestamp"])])
        buf = b"".join(s for _, s, _ in segs)
        y = year_label(b["timestamp"])
        r["blocks"] += 1; r["tx"] += len(tl); r["bytes_by_year"][y] += len(buf); r["blocks_by_year"][y] += 1
        r["bytes_by_height"][n] = len(buf)
        found = scan_buffer(buf)
        if any(found.values()):
            starts, acc = [], 0
            for _, s, _ in segs:
                starts.append(acc); acc += len(s)
            for k, offs in found.items():
                for o in offs:
                    si = bisect.bisect_right(starts, o) - 1
                    end = o + len(ALL[k]) - 1
                    sj = bisect.bisect_right(starts, end) - 1
                    lab, s, txi = segs[si]
                    r["hits"].append({"pattern": k, "height": n, "year": y, "block_offset": o, "tx_index": txi,
                                      "txid": tl[txi]["hash"] if txi >= 0 else None, "field": lab,
                                      "field_offset": o - starts[si], "field_len": len(s),
                                      "crosses_field_boundary": si != sj,
                                      "end_field": segs[sj][0], "context": buf[max(0, o - 6):o + len(ALL[k]) + 6].hex()})
    r["bytes_by_year"], r["blocks_by_year"] = dict(r["bytes_by_year"]), dict(r["blocks_by_year"])
    return r


def selftest():
    expect = {"P1_dec_ascii": {"P1_dec_ascii": [5]}, "P2_hex_ascii_lower": {"P2_hex_ascii_lower": [5]},
              "P3_hex_ascii_upper": {"P3_hex_ascii_upper": [5]}, "P4_u24_be": {"P4_u24_be": [5]},
              "P5_u24_le": {"P5_u24_le": [5]}, "P6_u32_be": {"P6_u32_be": [5], "P4_u24_be": [6]},
              "P7_u32_le": {"P7_u32_le": [5], "P5_u24_le": [5]},
              "P8_u64_be": {"P8_u64_be": [5], "P6_u32_be": [9], "P4_u24_be": [10]},
              "P9_u64_le": {"P9_u64_le": [5], "P7_u32_le": [5], "P5_u24_le": [5]}}
    for k, want in expect.items():
        got = {a: v for a, v in scan_buffer(b"\x11" * 5 + PATTERNS[k] + b"\x11" * 5).items() if v}
        assert got == want, (k, got, want)
    assert not any(scan_buffer(b"\x11" + b"23ECeb" + b"235441" + b"\x23\xec" + b"\x11").values())
    two = scan_buffer(b"\x23\xec\xeb\x23\xec\xeb")
    assert two["P4_u24_be"] == [0, 3], two
    print("selftest OK: 9 planted patterns found at the expected offsets; negatives empty")


def main():
    if sys.argv[1] == "selftest":
        return selftest()
    p = argparse.ArgumentParser()
    p.add_argument("mode"); p.add_argument("--raw", required=True); p.add_argument("--out", required=True)
    p.add_argument("--workers", type=int, default=3)
    a = p.parse_args()
    selftest()
    for bp in sorted(glob.glob(os.path.join(a.raw, "**", "blocks_*.json.xz"), recursive=True)):
        for b in read_jsonl(bp):
            PREV[b["number"]] = b["hash"]
    files = sorted(glob.glob(os.path.join(a.raw, "**", "enriched_transactions_*.json.xz"), recursive=True))
    agg = {"blocks": 0, "tx": 0, "txid_fail": 0, "header_fail": [], "count_fail": [], "hits": [], "nonce_hits": [],
           "value_hits": [], "bytes_by_year": Counter(), "blocks_by_year": Counter()}
    bytes_by_height = {}
    with get_context("fork").Pool(min(a.workers, 4)) as pool:
        for k, r in enumerate(pool.imap_unordered(process_pair, files, chunksize=2)):
            for f in ("blocks", "tx", "txid_fail"):
                agg[f] += r[f]
            for f in ("header_fail", "count_fail", "hits", "nonce_hits", "value_hits"):
                agg[f] += r[f]
            agg["bytes_by_year"].update(r["bytes_by_year"]); agg["blocks_by_year"].update(r["blocks_by_year"])
            bytes_by_height.update(r["bytes_by_height"])
            if k % 200 == 0:
                print(f"{k + 1}/{len(files)}", flush=True)
    hits = sorted(agg["hits"], key=lambda h: (h["pattern"], h["height"], h["block_offset"]))
    summary = {}
    for k in ALL:
        hk = [h for h in hits if h["pattern"] == k]
        summary[k] = {"bytes_hex": ALL[k].hex(), "nine_pattern_set": k in PATTERNS,
                      "occurrences_by_year": dict(Counter(h["year"] for h in hk)),
                      "occurrences_2009_2011": sum(1 for h in hk if h["year"] in ("2009", "2010", "2011")),
                      "by_field_2009_2011": dict(Counter(h["field"] + ("+cross" if h["crosses_field_boundary"] else "")
                                                         for h in hk if h["year"] in ("2009", "2010", "2011"))),
                      "distinct_blocks_2009_2011": len({h["height"] for h in hk if h["year"] in ("2009", "2010", "2011")})}
    max_h = max(bytes_by_height)
    res = {"files": len(files), "blocks": agg["blocks"], "tx": agg["tx"],
           "height_range": [min(bytes_by_height), max_h],
           "heights_missing": [n for n in range(max_h + 1) if n not in bytes_by_height],
           "C1_block_bytes_heights_0_100409": sum(v for n, v in bytes_by_height.items() if n <= 100409),
           "C1_expected_v820": 60189378,
           "C2_header_hash_failures": agg["header_fail"], "C2_txid_failures": agg["txid_fail"],
           "tx_count_or_index_failures": agg["count_fail"],
           "bytes_by_year": dict(agg["bytes_by_year"]), "blocks_by_year": dict(agg["blocks_by_year"]),
           "summary": summary, "nonce_eq_2354411": sorted(agg["nonce_hits"]), "output_value_eq_2354411": sorted(agg["value_hits"]),
           "hits_total": len(hits), "hits": hits[:HIT_CAP], "hits_truncated": len(hits) > HIT_CAP}
    res["C1_pass"] = res["C1_block_bytes_heights_0_100409"] == 60189378
    with open(os.path.join(a.out, "scan9_2009_2011.json"), "w") as f:
        json.dump(res, f, indent=1)
    print(json.dumps({k: v for k, v in res.items() if k != "hits"}, indent=1))


if __name__ == "__main__":
    main()
