#!/usr/bin/env python3
"""Run the experiments again and compare every number with the stored result.

    python3 reproduce.py                  quick set: no download, a few minutes
    python3 reproduce.py --set chain      needs the 0.9 GB chain files (experiments/data/fetch_chain.py)
    python3 reproduce.py --set long       the two rewiring tests (about 100 CPU minutes)
    python3 reproduce.py --set all        everything
    python3 reproduce.py --only grid clock
    python3 reproduce.py --list
    python3 reproduce.py --selftest       proves that a wrong number makes the comparison fail

New results go to out/ and never replace the stored ones. The exit status is 0 only if every selected run matches.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.abspath(__file__))
EXP = os.path.join(ROOT, "experiments")
# Values that depend on the machine, not on the experiment.
MACHINE = {"python", "platform", "full_profile"}
CONTROLS = "holdout/holdout_2011_controls_v822_reconstructed.json"
CONTROLS_SHA = "0e2e766e52f887b9ca92dfc84e9c4e0267c0ce9c1197e4bac84214df84ed1d1e"

# name, set, question, command, {new file: stored file}. "{o}" = output folder, "{raw}" = chain files, "{w}" = workers.
# A stored file of None means that the command checks itself and its exit status is the result.
RUNS = [
    ("letters", "quick", "Letter arithmetic of the grid", "{py} ../lib8190.py", None),
    ("genesis", "quick", "Genesis block rebuilt from the constants of Bitcoin v0.1.0", "{py} ../bitcoin/genesis.py", None),
    ("clock", "quick", "Clock rule, its built-in answer, 105 word pairs", "{py} arithmetic/clock_and_word_pairs.py {o}/clock.json",
     {"clock.json": "arithmetic/clock_and_word_pairs.json"}),
    ("grid", "quick", "5,040 column orders and all 8-cell paths", "{py} grid/grid_counts.py {o}/grid.json",
     {"grid.json": "grid/grid_counts.json"}),
    ("bytes", "quick", "The exact bytes of the two matches of 2010", "{py} chain/byte_map.py {o}/bytes.json",
     {"bytes.json": "chain/byte_map.json"}),
    ("names", "quick", "How many other names pass the name rule", "{py} names/name_rule_rates.py {o}/names.json",
     {"names.json": "names/name_rule_rates.json"}),
    ("census", "quick", "I AM + initial + surname in 3,000 made-up names", "{py} names/census_twin.py {o}/census.json",
     {"census.json": "names/census_twin.json"}),
    ("words", "quick", "English words in rows built from other names", "{py} words/le1_rerun.py {o}/words.json {w}",
     {"words.json": "words/le1_rerun.json"}),
    ("expect", "quick", "Pattern hits expected by chance", "{py} chain/scan9_expectation.py chain/scan9_2009_2011.json {o}/expect.json",
     {"expect.json": "chain/scan9_expectation_v8261.json"}),
    ("power", "quick", "What the 2011 holdout could detect",
     "{py} holdout/holdout_power.py holdout/holdout_2011_v822controls.json {o}/power.json",
     {"power.json": "holdout/holdout_power_v8261.json"}),
    ("scanner", "quick", "The two scanners find planted patterns", "{py} chain/scan9.py selftest && {py} holdout/holdout_2011.py selftest", None),
    ("shuffle", "quick", "When a plain shuffle gives wrong error rates", "{py} calibration/stress.py > {o}/shuffle.json",
     {"shuffle.json": "calibration/stress.json"}),
    ("exact", "quick", "Exact match counts against full enumeration", "{py} calibration/check.py", None),
    ("rewire200", "quick", "Rewiring test, first 200 graphs", "{py} rewiring/rewire_10000.py {o}/rewire200.json --replicates 200 --workers {w}",
     {"rewire200.json": "rewiring/rewire_200.json"}),
    ("holm", "quick", "Correction for the number of tests", "{py} rewiring/multiplicity.py rewiring/rewire_10000.json {o}/holm.json",
     {"holm.json": "rewiring/multiplicity.json"}),
    ("verify", "chain", "Every header, Merkle root and transaction id of 160,190 blocks",
     "{py} chain/verify_chain.py --raw {raw} --out {o} --workers {w}",
     {f"{n}.json": f"chain/{n}.json" for n in ("chain_verification", "chain_dedupe", "tx_accounting", "chain_coverage")}),
    ("scan", "chain", "Nine byte forms of 2,354,411 in every block", "{py} chain/scan9.py run --raw {raw} --out {o} --workers {w}",
     {"scan9_2009_2011.json": "chain/scan9_2009_2011.json"}),
    ("holdout", "chain", "2011 holdout against 10,000 random patterns",
     "{py} holdout/holdout_v826.py --raw {raw} --out {o} --label v822controls --workers {w} --controls " + CONTROLS
     + " --expect-sha256 " + CONTROLS_SHA, {"holdout_2011_v822controls.json": "holdout/holdout_2011_v822controls.json"}),
    ("ancestry", "chain", "Family tree of the two transactions of 2010", "{py} chain/ancestry_check.py {raw} {o}/ancestry.json",
     {"ancestry.json": "../results/item4_chain.json"}),
    ("graph", "chain", "Transaction graph rebuilt from the chain files",
     "{py} rewiring/build_graph.py {raw} {o}/graph.npz --compare rewiring/graph.npz", None),
    ("rewire", "long", "Rewiring test, 10,000 graphs", "{py} rewiring/rewire_10000.py {o}/rewire10000.json --workers {w}",
     {"rewire10000.json": "rewiring/rewire_10000.json"}),
    ("matched", "long", "Rewiring test on 80 ordinary transactions", "{py} rewiring/rewire_matched_controls.py all 250 {o}/matched.json",
     {"matched.json": "rewiring/rewire_matched_controls.json"}),
]


def differences(new, old, at=""):
    """Every place where two JSON values differ. Floats may differ by 1 part in 10^9."""
    if isinstance(new, dict) and isinstance(old, dict):
        keys = (new.keys() | old.keys()) - MACHINE
        return [d for k in sorted(keys) for d in (
            differences(new[k], old[k], f"{at}/{k}") if k in new and k in old else [f"{at}/{k} is only in one file"])]
    if isinstance(new, list) and isinstance(old, list):
        if len(new) != len(old):
            return [f"{at} has {len(new)} items, stored {len(old)}"]
        return [d for i, (a, b) in enumerate(zip(new, old)) for d in differences(a, b, f"{at}/{i}")]
    number = all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in (new, old))
    if number and (isinstance(new, float) or isinstance(old, float)):
        same = abs(new - old) <= 1e-9 * max(abs(new), abs(old))
    else:
        same = new == old
    return [] if same else [f"{at} is {new!r}, stored {old!r}"]


def load(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def build_helper():
    lib = os.path.join(EXP, "rewiring", "libbfs.so")
    if os.path.exists(lib):
        return
    cc = shutil.which("cc") or shutil.which("gcc") or shutil.which("clang")
    if not cc:
        sys.exit("the rewiring test needs a C compiler (gcc or clang)")
    subprocess.run([cc, "-O2", "-shared", "-fPIC", "-o", lib, os.path.join(EXP, "rewiring", "bfs.c")], check=True)


def execute(run, args):
    name, _, _, command, files = run
    if "rewiring/rewire_" in command:
        build_helper()
    for f in files or ():                      # an old output can never pass as a new one
        if os.path.exists(os.path.join(args.out, f)):
            os.remove(os.path.join(args.out, f))
    q = lambda p: "'" + p.replace("'", "'\\''") + "'"  # noqa: E731
    cmd = command.format(py=q(sys.executable), o=q(args.out), raw=q(args.raw), w=args.workers)
    env = dict(os.environ, OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1", PYTHONDONTWRITEBYTECODE="1")
    start = time.time()
    with open(os.path.join(args.out, name + ".log"), "w", encoding="utf-8") as log:
        code = subprocess.run(cmd, shell=True, cwd=EXP, env=env, stdout=log, stderr=log).returncode
    if code:
        return False, f"exit status {code}, see {name}.log", time.time() - start
    bad = [f"{f}{d}" for f, stored in (files or {}).items()
           for d in differences(load(os.path.join(args.out, f)), load(os.path.join(EXP, stored)))]
    return not bad, "; ".join(bad[:3]), time.time() - start


def selftest():
    stored = load(os.path.join(EXP, "grid", "grid_counts.json"))
    assert differences(stored, stored) == []
    assert differences(dict(stored, column_orders=5041), stored)
    assert differences({k: v for k, v in stored.items() if k != "column_orders"}, stored)
    assert differences({"p": 0.05}, {"p": 0.0500001}) and not differences({"p": 0.05}, {"p": 0.05 + 1e-15})
    assert differences([1, 2], [1, 2, 3]) and differences({"a": True}, {"a": False})
    print("selftest OK: a changed, a missing and an extra value are each reported")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--set", choices=("quick", "chain", "long", "all"), default="quick")
    p.add_argument("--only", nargs="+", choices=[r[0] for r in RUNS], metavar="NAME")
    p.add_argument("--raw", default=os.path.join(EXP, "data", "raw"), help="folder with the chain files")
    p.add_argument("--out", default=os.path.join(ROOT, "out"))
    p.add_argument("--workers", type=int, default=min(4, os.cpu_count() or 1))
    p.add_argument("--list", action="store_true")
    p.add_argument("--selftest", action="store_true")
    args = p.parse_args()
    if args.selftest:
        return selftest()
    if args.list:
        for name, group, question, _, _ in RUNS:
            print(f"{name:10} {group:6} {question}")
        return
    args.raw, args.out = os.path.abspath(args.raw), os.path.abspath(args.out)
    chosen = [r for r in RUNS if (r[0] in args.only if args.only else args.set in (r[1], "all"))]
    if any(r[1] == "chain" for r in chosen) and not os.path.isdir(os.path.join(args.raw, "2010")):
        sys.exit(f"no chain files in {args.raw}\nrun: python3 experiments/data/fetch_chain.py")
    os.makedirs(args.out, exist_ok=True)
    lines, failed = ["| Run | Question | Result | Seconds |", "|---|---|---|---|"], 0
    for run in chosen:
        ok, why, seconds = execute(run, args)
        failed += not ok
        print(f"{'MATCH' if ok else 'FAIL ':5}  {run[0]:10} {run[2]}  ({seconds:.0f} s){'  <- ' + why if why else ''}", flush=True)
        lines.append(f"| {run[0]} | {run[2]} | {'match' if ok else 'FAIL: ' + why} | {seconds:.0f} |")
    with open(os.path.join(args.out, "REPORT.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    print(f"\n{len(chosen) - failed} of {len(chosen)} runs match the stored results")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
