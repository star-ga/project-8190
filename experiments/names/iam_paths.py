"""How often does a real 7+8-letter name give a grid path that reads I AM + initial + surname?

For each name pair the 4 x 7 grid is built as in the paper (rows -S, N-S, S-B, N-B, common 1243 swap). A path visits
edge-adjacent, unused cells. The endpoint is any path that spells I, A, M, one free letter (the initial), and then a
surname of 4 or more letters from the US Census 1990 list (names package 0.3.0).
Usage: python3 iam_paths.py <cohort.json> <out.json>     (cohort: {"rows": [{"label": "Given Family"}, ...]})
"""
import json
import os
import sys
import unicodedata

B = "BITCOIN"
MIN_SURNAME = 4


def norm(label):
    if any(ch.isdigit() for ch in label) or any(ch in label for ch in ".,()"):
        return None
    toks = label.split()
    if len(toks) != 2:
        return None
    out = []
    for t in toks:
        t = "".join(c for c in unicodedata.normalize("NFKD", t) if not unicodedata.combining(c))
        t = t.replace("'", "").replace("\u2019", "").replace("-", "").upper()
        if len(t) < 2 or any(not "A" <= c <= "Z" for c in t):
            return None
        out.append(t)
    return tuple(out)


def grid(g, f):
    e = lambda w: [ord(c) - 65 for c in w]  # noqa: E731
    s, n, b = e(g[:7]), e(f[:7]), e(B)
    rows = [[-x for x in s], [y - x for x, y in zip(s, n)], [x - z for x, z in zip(s, b)], [y - z for y, z in zip(n, b)]]
    return ["".join(chr(65 + r[i] % 26) for i in (0, 1, 3, 2, 4, 5, 6)) for r in rows]


def trie(words):
    root = {}
    for w in words:
        node = root
        for c in w:
            node = node.setdefault(c, {})
        node["$"] = True
    return root


def readings(rows, root):
    """Every (initial, surname) that some path spells after I, A, M."""
    found = set()

    def step(r, c, seen):
        for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            a, b = r + dr, c + dc
            if 0 <= a < 4 and 0 <= b < 7 and (a, b) not in seen:
                yield a, b

    def surname(r, c, node, seen, initial, word):
        nxt = node.get(rows[r][c])
        if nxt is None:
            return
        word += rows[r][c]
        if "$" in nxt:
            found.add((initial, word))
        seen = seen | {(r, c)}
        for a, b in step(r, c, seen):
            surname(a, b, nxt, seen, initial, word)

    def prefix(r, c, i, seen):
        if rows[r][c] != "IAM"[i]:
            return
        seen = seen | {(r, c)}
        for a, b in step(r, c, seen):
            if i < 2:
                prefix(a, b, i + 1, seen)
            else:
                for a2, b2 in step(a, b, seen | {(a, b)}):
                    surname(a2, b2, root, seen | {(a, b)}, rows[a][b], "")

    for r in range(4):
        for c in range(7):
            prefix(r, c, 0, frozenset())
    return found


def main(cohort, out):
    import names  # US Census lists; only this step needs the package

    d = os.path.dirname(names.__file__)
    with open(os.path.join(d, "dist.all.last"), encoding="ascii") as fh:
        surnames = [ln.split()[0] for ln in fh if ln.strip()]
    root = trie(w for w in surnames if len(w) >= MIN_SURNAME)
    ref = readings(grid("SATOSHI", "NAKAMOTO"), root)
    with open(cohort, encoding="utf-8") as fh:
        rows = json.load(fh)["rows"]
    pairs = {p for p in (norm(r["label"]) for r in rows) if p and len(p[0]) == 7 and len(p[1]) == 8}
    pairs.discard(("SATOSHI", "NAKAMOTO"))
    res = [readings(grid(*p), root) for p in sorted(pairs)]
    k, k8 = sum(bool(x) for x in res), sum(any(len(s) == 4 for _, s in x) for x in res)
    # positive control: a planted grid must be found
    planted = readings(["IAMXQQQ", "QQQSMIQ", "QQQQQTH", "QQQQQQQ"], root)
    result = {"names": len(res), "with_I_AM_initial_surname_path": k, "share": k / len(res),
              "with_surname_of_exactly_4": k8,
              "reference_grid_surnames": sorted({s for _, s in ref}), "ruhl_in_census_list": "RUHL" in surnames,
              "planted_control_found": bool(planted), "surnames_used": sum(len(w) >= MIN_SURNAME for w in surnames)}
    with open(out, "w") as fh:
        json.dump(result, fh, indent=1)
    print(json.dumps(result, indent=1))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
