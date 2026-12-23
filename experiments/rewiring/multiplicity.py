"""Does any p-value survive a correction for the number of tests?  Holm and Benjamini-Hochberg on the test registry.

p_values.json holds the 515 registered tests. Rows of kind "validity" are positive controls, so they are dropped.
The four "G2 rewire frozen" rows were first run with 200 graphs; their p-values are replaced by the 10,000-graph run.
F_primary            hypothesis rows of the primary family
F_collapsed          all hypothesis rows; near-copies (same source, same p, same test) count once
F_primary_two_looks  F_primary with the four rewiring p-values doubled, because that null was looked at twice
Looks at earlier editions cannot be counted, so no family here corrects for the whole study.
Usage: python3 multiplicity.py <rewire_10000.json> <out.json>
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REWIRE = "G2 rewire frozen "


def holm(ps):
    order, out, run = sorted(range(len(ps)), key=ps.__getitem__), [0.0] * len(ps), 0.0
    for k, i in enumerate(order):
        run = max(run, min(1.0, (len(ps) - k) * ps[i]))
        out[i] = run
    return out


def bh(ps):
    order, out, run = sorted(range(len(ps)), key=ps.__getitem__, reverse=True), [0.0] * len(ps), 1.0
    for k, i in enumerate(order):
        run = min(run, ps[i] * len(ps) / (len(ps) - k))
        out[i] = run
    return out


def family(rows):
    ps = [r["p"] for r in rows]
    h = holm(ps)
    return {"n": len(ps), "holm_lt_0.05_count": sum(x < 0.05 for x in h), "bh_lt_0.05_count": sum(x < 0.05 for x in bh(ps)),
            "holm_lt_0.05": [r["test"] for r, x in zip(rows, h) if x < 0.05],
            "min_p": min(ps), "holm_floor_n_times_min_p": len(ps) * min(ps)}


def main(rewire, out):
    with open(os.path.join(HERE, "p_values.json"), encoding="ascii") as fh:
        rows = json.load(fh)["rows"]
    with open(rewire, encoding="ascii") as fh:
        new = json.load(fh)
    rows = [dict(r, p=new["tests"][r["test"].split()[-1]]["p_two_sided"]) if r["test"].startswith(REWIRE) else r for r in rows]
    hyp = [r for r in rows if r["kind"] != "validity"]
    groups = {}
    for r in hyp:
        groups.setdefault((r["source"], f"{r['p']:.12g}", r["test"]), []).append(r)
    clones = [len(v) for v in groups.values() if len(v) > 1]
    prim = [r for r in hyp if r["family"] == "primary"]
    two = [dict(r, p=min(1.0, 2 * r["p"])) if r["test"].startswith(REWIRE) else r for r in prim]
    res = {"rows_total": len(rows), "validity_rows_dropped": len(rows) - len(hyp), "hypothesis_rows": len(hyp),
           "clone_groups": len(clones), "rows_in_clone_groups": sum(clones),
           "families": {"F_primary": family(prim), "F_collapsed": family([v[0] for v in groups.values()]),
                        "F_primary_two_looks": family(two)},
           "mc_p_floor_two_sided": 2 / (new["replicates"] + 1)}
    with open(out, "w", encoding="ascii") as fh:
        json.dump(res, fh, indent=1)
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
