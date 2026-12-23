"""v8.26.1 (methodology M5): chance expectation of the nine-pattern hits under uniform bytes.

Each pattern of L bytes has about sum over blocks of (block bytes - L + 1) / 256^L chance hits if bytes were
uniform. Block serializations are not uniform (opcodes, lengths, zero padding), so this is a reference scale,
not a null model. Reads scan9/results/scan9_2009_2011.json; writes the expectation next to the observed counts.
Usage: python3 -I scripts/scan9_expectation.py scan9/results/scan9_2009_2011.json <out.json>
"""
import json
import sys

LEN = {"P1_dec_ascii": 7, "P2_hex_ascii_lower": 6, "P3_hex_ascii_upper": 6, "P4_u24_be": 3, "P5_u24_le": 3,
       "P6_u32_be": 4, "P7_u32_le": 4, "P8_u64_be": 8, "P9_u64_le": 8}
YEARS = ("2009", "2010", "2011")


def main(src, out):
    d = json.load(open(src))
    nbytes = sum(d["bytes_by_year"][y] for y in YEARS)
    nblocks = sum(d["blocks_by_year"][y] for y in YEARS)
    rows = {}
    for k, L in LEN.items():
        rows[k] = {"length": L, "observed_2009_2011": d["summary"][k]["occurrences_2009_2011"],
                   "expected_uniform_bytes": (nbytes - (L - 1) * nblocks) / 256 ** L}
    res = {"source": src, "bytes_2009_2011": nbytes, "blocks_2009_2011": nblocks, "patterns": rows,
           "note": "uniform-byte reference scale; block bytes are not uniform"}
    with open(out, "w") as fh:
        json.dump(res, fh, indent=1)
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
