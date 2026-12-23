"""v8.26.1 (statistics MAJOR-3, methodology M1): what the frozen 2011 holdout could detect.

The frozen rule is unchanged: p_rank = (1 + #{C_j >= T}) / (n + 1), reject at 0.01. This script reads the
10,000 control counts of the primary endpoint and reports:
- the percentile of T among the controls;
- the smallest T that the frozen rule would reject (at 0.01, and at 0.05 for reference), in units of the control median;
- power under two stated excess models, each applied to a control count C drawn from the 10,000 controls as a
  stand-in for the count the target would have without excess: multiplicative (T = lambda * C) and additive
  (T = C + delta). Power = share of controls j with p_rank(model value) <= 0.01. The models are assumptions.
Usage: python3 -I scripts/holdout_power.py results/holdout_2011_v822controls.json <out.json>
"""
import json
import sys

import numpy as np

ALPHA = 0.01
LAMBDAS = [1.25, 1.5, 2.0, 2.5, 3.0, 4.0, 5.0]
DELTAS = [10, 25, 50, 75, 100, 150]


def main(src, out):
    d = json.load(open(src))
    C = np.sort(np.asarray(d["control_counts_primary_nocb"], dtype=np.int64))
    pri = d["PRIMARY_v822_rule_coinbase_excluded"]
    T, n = int(pri["T"]), len(C)
    ge = lambda t: n - np.searchsorted(C, t, side="left")          # #{C >= t}
    prank = lambda t: (1 + ge(t)) / (n + 1)
    if abs(prank(T) - pri["p_rank"]) > 1e-15:
        sys.exit("p_rank of the result file is not reproduced")
    crit = {a: int(next(t for t in range(int(C.max()) + 2) if prank(t) <= a)) for a in (0.01, 0.05)}
    med = float(np.median(C))

    def power(vals):
        return float(np.mean(prank(np.asarray(vals)) <= ALPHA))
    res = {"source": src, "T": T, "p_rank": pri["p_rank"], "controls": n, "control_median": med,
           "share_controls_below_T": float((C < T).mean()), "share_controls_le_T": float((C <= T).mean()),
           "min_T_rejected_alpha0.01": crit[0.01], "min_T_rejected_alpha0.05": crit[0.05],
           "min_T_rejected_alpha0.01_over_median": crit[0.01] / med,
           "power_multiplicative": {str(l): power(np.ceil(l * C)) for l in LAMBDAS},
           "power_additive": {str(x): power(C + x) for x in DELTAS},
           "reading": "non-rejection; the test detects only large excesses (see the power tables); not a proof of no excess"}
    lam80 = next((l for l in LAMBDAS if res["power_multiplicative"][str(l)] >= 0.8), None)
    res["lambda_for_power_0.8"] = lam80
    with open(out, "w") as fh:
        json.dump(res, fh, indent=1)
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
