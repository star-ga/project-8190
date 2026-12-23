# Experiments

Scripts and stored results behind printed numbers of the paper. Run the commands from this folder.
Needs Python 3.10 or later. `words/`, `chain/`, `calibration/` and `arithmetic/` use the standard library only. `holdout/` and
`rewiring/` need NumPy. `names/iam_paths.py` needs `names==0.3.0`.

| Folder | Question | Command | Stored result |
|---|---|---|---|
| `arithmetic/` | Clock rule, own-remainder check, 105 word pairs | `python3 arithmetic/clock_and_word_pairs.py` | `clock_and_word_pairs.json` |
| `grid/` | 5,040 column orders, 9,368 and 1,275,624 paths | `python3 grid/grid_counts.py` | `grid_counts.json` |
| `names/` | How many other names pass the name rule | `python3 names/name_rule_rates.py C1.json C2.json` | `name_rule_rates.json` |
| `names/` | Paths that read I AM + initial + surname | `python3 names/iam_paths.py C2.json out.json` | `iam_paths_C1.json`, `iam_paths_C2.json` |
| `words/` | Word control on 20,000 dictionary name pairs (67.24%) | `python3 words/le1_rerun.py out.json` | `le1_rerun.json` |
| `chain/` | Nine byte forms of 2,354,411 in every block | `python3 chain/scan9.py run --raw RAW --out OUT` | `scan9_2009_2011.json` |
| `chain/` | Expected hits under uniform bytes | `python3 chain/scan9_expectation.py chain/scan9_2009_2011.json out.json` | `scan9_expectation_v8261.json` |
| `chain/` | Ancestry of the two 2010 transactions | `python3 chain/ancestry_check.py ARCHIVES out.json` | `../results/item4_chain.json` |
| `holdout/` | 2011 holdout against 10,000 random patterns | see below | `holdout_2011_v822controls.json` |
| `holdout/` | What excess the holdout could detect | `python3 holdout/holdout_power.py holdout/holdout_2011_v822controls.json out.json` | `holdout_power_v8261.json` |
| `rewiring/` | Rewired graphs on A, B and matched real transactions | see below | `rewire_matched_controls.json` |
| `calibration/` | When a plain shuffle gives wrong error rates | `python3 stress.py` (in the folder) | `stress.json` |

Results without a script here: `chain/chain_verification.json`, `chain/chain_dedupe.json` and `chain/tx_accounting.json` (chain
checks), `rewiring/g2_rewire_10000_summary.json` (the 10,000-graph run) and `rewiring/multiplicity_v8261_families.json` (Holm).

## Long commands

```bash
python3 holdout/holdout_v826.py --raw RAW --out OUT --label v822controls \
  --controls holdout/holdout_2011_controls_v822_reconstructed.json \
  --expect-sha256 0e2e766e52f887b9ca92dfc84e9c4e0267c0ce9c1197e4bac84214df84ed1d1e

cd rewiring && gcc -O2 -shared -fPIC -o libbfs.so bfs.c
for w in 0 1 2 3; do python3 rewire_matched_controls.py $w 250 part$w.json & done; wait
python3 rewire_matched_controls.py merge out.json part0.json part1.json part2.json part3.json
```

## Data that is not here

- **Chain files.** FairOnChain raw data, JSON lines, one folder per day: <https://files.deepmining.ch/files/bitcoin/raw/>.
  RAW is the folder that holds `2009/`, `2010/`, `2011/` and `2012/`. The run used heights 0–160,189. The years 2009 to 2011 are
  heights 0–160,036: 160,037 blocks and 2,119,779 transactions. ARCHIVES is a folder with the same files of 2009 and 2010 in four
  ZIP files; the names are at the top of `ancestry_check.py`.
- **Name cohorts.** They are lists of real people, so only the counts are published. Wikidata query, English labels:
  C1 `?p wdt:P31 wd:Q5 ; wdt:P106 wd:Q82594` (limit 30,000), SHA-256 `a678b16e95e8924018b0bb2041fa2cd0ea2db71113628bd338e63d6ea9b7af7c`;
  C2 `?p wdt:P31 wd:Q5 ; wdt:P27 wd:Q17` (limit 100,000), SHA-256 `96fb160af58b7eae0329c8e8887271ee9203555f56855876a57c413939f0392c`.
  Input form: `{"rows": [{"label": "Given Family"}]}`. Wikidata changes, so a new query gives slightly different counts.
- **Word list.** `/usr/share/dict/american-english`, SHA-256 `9e66281f7e51445eab6857488ff6e3d768afffadb7fb1adbef5e4617bee4a53b`.

## How to read the results

- The rules were chosen after the letters and the timestamp were seen. The rates describe the rules, not an intention.
- The first control in `le1_rerun.json` (letter shuffles, 100%) cannot fail. The paper withdraws it. It is kept for the record.
- Rewiring: 20 of 20 real pairs matched on chain length also give p < 0.01 for shared ancestors. Without that match it is 7 of 20.
  The small p-value of A and B is therefore not special to them.

## Licence of derived chain data

`rewiring/graph.npz` and the chain result files derive from the FairOnChain data (CC BY-SA 4.0; Tovanich et al., "SoK: Unified
Blockchain Data Structure", BCCA 2025, doi 10.1109/BCCA66705.2025.11229695). They are available under CC BY-SA 4.0. `graph.npz`
is a changed form: it keeps heights, counts, values and parent links only.
