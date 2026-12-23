"""Where exactly do the two byte matches sit?  Block 84,201 (9 Oct 2010) and block 93,091 (21 Nov 2010).

Reads the two raw transactions, checks their ids by double SHA-256, splits the input script into its fields and
finds 23 EC EB (big-endian 2,354,411) or EB EC 23 (little-endian). No chain download is needed.
Usage: python3 byte_map.py [out.json]
"""
import datetime
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
N = 2354411


def input_script(raw):
    """The one input script of a one-input transaction: version, count, previous output, length, script."""
    assert raw[4] == 1 and raw[41] < 0xFD
    return raw[42:42 + raw[41]]


def fields(script):
    """Split  <push> DER signature + hash type  <push> uncompressed public key  into named byte ranges."""
    out, at = [], 0

    def take(name, n):
        nonlocal at
        out.append({"field": name, "start": at, "length": n})
        at += n
    sig = script[0]
    take("push", 1); take("DER header", 2)
    for part in ("r", "s"):
        n = script[at + 1]
        take(f"DER header of {part}", 2); take(f"signature {part}", n)
    take("hash type", 1)
    assert at == 1 + sig and script[at] == 65 and script[at + 1] == 4
    take("push", 1); take("key prefix 04", 1); take("public key x", 32); take("public key y", 32)
    assert at == len(script)
    return out


def main():
    with open(os.path.join(HERE, "matched_transactions.json"), encoding="ascii") as fh:
        txs = json.load(fh)
    res = {}
    for label, t in txs.items():
        raw = bytes.fromhex(t["raw_hex"])
        assert hashlib.sha256(hashlib.sha256(raw).digest()).digest()[::-1].hex() == t["txid"]
        script = input_script(raw)
        parts, hits = fields(script), []
        for order in ("big", "little"):
            i = script.find(N.to_bytes(3, order))
            if i >= 0:
                f = next(p for p in parts if p["start"] <= i < p["start"] + p["length"])
                assert i + 3 <= f["start"] + f["length"]
                hits.append({"byte_order": order, "bytes": script[i:i + 3].hex(" "), "script_offset": i,
                             "field": f["field"], "offset_in_field": i - f["start"]})
        when = datetime.datetime.fromtimestamp(t["block_time"], datetime.timezone.utc)
        res[label] = {"block": t["block"], "block_time_utc": when.strftime("%Y-%m-%d %H:%M:%S"), "txid": t["txid"],
                      "input_script_bytes": len(script), "hits": hits, "fields": parts}
    return res


if __name__ == "__main__":
    text = json.dumps(main(), indent=1)
    print(text)
    if len(sys.argv) > 1:
        with open(sys.argv[1], "w", encoding="ascii") as fh:
            fh.write(text + "\n")
