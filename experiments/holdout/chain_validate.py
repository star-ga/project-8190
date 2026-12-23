"""Chain validation: xz integrity, height continuity, tx counts, script completeness,
block header hash, transaction hash and Merkle root recomputation."""
import glob
import hashlib
import json
import lzma
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import config  # noqa: E402
from datetime import datetime, timezone  # noqa: E402

RAW = None  # set by configure()
ROOT = None


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def configure(raw=None, out=None):
    global RAW, ROOT
    RAW = config.raw_dir(raw)
    ROOT = config.out_dir(out)
    os.makedirs(os.path.join(ROOT, "logs"), exist_ok=True)

START_TS, END_TS = 1293840000, 1325376000  # 2011-01-01, 2012-01-01 UTC
PREV_END_HEIGHT = 100409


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


def tx_bytes(tx, coinbase_script):
    inputs = tx["inputs"]
    if tx["is_coinbase"] and not inputs:
        # coinbase input is not stored in the source; rebuilt from block coinbase_param, sequence assumed 0xffffffff
        inputs = [{"script_hex": coinbase_script, "sequence": 0xffffffff}]
    out = [struct.pack("<I", tx["version"]), varint(len(inputs))]
    for i in inputs:
        if tx["is_coinbase"]:
            prev, idx = b"\x00" * 32, 0xffffffff
            script = bytes.fromhex(i.get("script_hex") or coinbase_script or "")
        else:
            prev, idx = bytes.fromhex(i["spent_transaction_hash"])[::-1], i["spent_output_index"]
            script = bytes.fromhex(i["script_hex"] or "")
        out += [prev, struct.pack("<I", idx), varint(len(script)), script, struct.pack("<I", i["sequence"])]
    out.append(varint(len(tx["outputs"])))
    for o in tx["outputs"]:
        s = bytes.fromhex(o["script_hex"] or "")
        out += [struct.pack("<q", o["value"]), varint(len(s)), s]
    out.append(struct.pack("<I", tx["lock_time"]))
    return b"".join(out)


def merkle(hashes_le):
    layer = hashes_le
    while len(layer) > 1:
        if len(layer) % 2:
            layer = layer + [layer[-1]]
        layer = [dsha(layer[i] + layer[i + 1]) for i in range(0, len(layer), 2)]
    return layer[0][::-1].hex()


def header_hash(b, prev_hash):
    h = (struct.pack("<I", b["version"]) + bytes.fromhex(prev_hash)[::-1] + bytes.fromhex(b["merkle_root"])[::-1]
         + struct.pack("<I", b["timestamp"]) + struct.pack("<I", int(b["bits"], 16))
         + struct.pack("<I", int(b["nonce"], 16)))
    return dsha(h)[::-1].hex()


def read_jsonl_plain(path):
    """Strict reader, raises on a corrupt file instead of recording it."""
    with lzma.open(path, "rt") as f:
        for line in f:
            if line.strip():
                yield json.loads(line)


def read_jsonl(path, rep):
    try:
        with lzma.open(path, "rt") as f:
            for line in f:
                if line.strip():
                    yield json.loads(line)
    except Exception as e:
        rep["xz_errors"].append(f"{os.path.relpath(path, RAW)}: {e}")


def main():
    rep = {"xz_errors": [], "header_mismatch": [], "merkle_mismatch": [], "txhash_mismatch": 0,
           "txhash_examples": [], "missing_script_hex": 0, "count_mismatch": [], "tables_by_day": {}}
    blocks = {}
    for p in sorted(glob.glob(f"{RAW}/**/blocks_*.json.xz", recursive=True)):
        for b in read_jsonl(p, rep):
            blocks[b["number"]] = b
    for d in sorted(glob.glob(f"{RAW}/*/*/*")):
        rep["tables_by_day"][os.path.relpath(d, RAW)] = sorted({os.path.basename(x).split("_0")[0]
                                                               for x in os.listdir(d) if x.endswith(".xz")})
    year = sorted(n for n, b in blocks.items() if START_TS <= b["timestamp"] < END_TS)
    lo, hi = min(blocks), max(blocks)
    gaps = [n for n in range(lo, hi + 1) if n not in blocks]
    txs_by_block, n_tx = {}, 0
    tx_files = sorted(glob.glob(f"{RAW}/**/enriched_transactions_*.json.xz", recursive=True))
    if not tx_files:
        tx_files = sorted(glob.glob(f"{RAW}/**/transactions_*.json.xz", recursive=True))
    for p in tx_files:
        for tx in read_jsonl(p, rep):
            n_tx += 1
            b = blocks.get(tx["block_number"])
            for io in tx["inputs"] + tx["outputs"]:
                if io.get("script_hex") is None and not tx["is_coinbase"]:
                    rep["missing_script_hex"] += 1
            raw = tx_bytes(tx, b and b.get("coinbase_param"))
            h = dsha(raw)
            if h[::-1].hex() != tx["hash"]:
                rep["txhash_mismatch"] += 1
                if len(rep["txhash_examples"]) < 20:
                    rep["txhash_examples"].append(tx["hash"])
            txs_by_block.setdefault(tx["block_number"], []).append((tx["index"], bytes.fromhex(tx["hash"])[::-1]))
    for n in sorted(blocks):
        b = blocks[n]
        got = txs_by_block.get(n, [])
        if len(got) != b["transaction_count"]:
            rep["count_mismatch"].append([n, b["transaction_count"], len(got)])
        elif got and merkle([h for _, h in sorted(got)]) != b["merkle_root"]:
            rep["merkle_mismatch"].append(n)
        if n - 1 in blocks and header_hash(b, blocks[n - 1]["hash"]) != b["hash"]:
            rep["header_mismatch"].append(n)
    headers_checked = sum(1 for n in blocks if n - 1 in blocks)
    cov = {"generated_utc": now(), "heights_present_min": lo, "heights_present_max": hi,
           "blocks_present": len(blocks), "height_gaps": gaps[:100], "height_gap_count": len(gaps),
           "year_2011_first_height": year[0] if year else None, "year_2011_last_height": year[-1] if year else None,
           "year_2011_blocks": len(year), "previous_dataset_end": PREV_END_HEIGHT,
           "continuous_with_previous": bool(year) and year[0] == PREV_END_HEIGHT + 1 and not gaps,
           "transactions_total": n_tx,
           "transactions_2011": sum(blocks[n]["transaction_count"] for n in year),
           "headers_recomputed": headers_checked, "header_mismatch": len(rep["header_mismatch"]),
           "merkle_mismatch": len(rep["merkle_mismatch"]), "txhash_recomputed": n_tx,
           "txhash_mismatch": rep["txhash_mismatch"], "tx_count_mismatch_blocks": len(rep["count_mismatch"]),
           "missing_script_hex": rep["missing_script_hex"], "xz_errors": len(rep["xz_errors"]),
           "tx_table_used": os.path.basename(tx_files[0]).split("_0")[0] if tx_files else None}
    with open(os.path.join(ROOT, "BLOCKCHAIN_COVERAGE.json"), "w") as f:
        json.dump(cov, f, indent=1)
    with open(os.path.join(ROOT, "logs", "chain_validation_detail.json"), "w") as f:
        json.dump(rep, f, indent=1)
    print(json.dumps(cov, indent=1))


if __name__ == "__main__":
    main()
