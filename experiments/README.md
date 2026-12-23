# Experiments

Run them from the top folder with `python3 reproduce.py`, or one by one from this folder. `reproduce.py --only NAME` runs one row.
Each stored result was written by the script in the same row.

## Quick: no download

| Name | Question | Script | Stored result |
|---|---|---|---|
| `letters` | Letter arithmetic of the grid | `../lib8190.py` | self-check |
| `genesis` | Genesis block rebuilt from the constants of Bitcoin v0.1.0 | `../bitcoin/genesis.py` | `../bitcoin/genesis.json` |
| `clock` | Clock rule, its built-in answer, 105 word pairs | `arithmetic/clock_and_word_pairs.py` | `clock_and_word_pairs.json` |
| `grid` | 5,040 column orders, 9,368 and 1,275,624 paths | `grid/grid_counts.py` | `grid_counts.json` |
| `bytes` | The exact bytes of the two matches of 2010 | `chain/byte_map.py` | `byte_map.json` |
| `names` | How many other names pass the name rule | `names/name_rule_rates.py` | `name_rule_rates.json` |
| `census` | "I AM + initial + surname" in 3,000 made-up names (not in the paper) | `names/census_twin.py` | `census_twin.json` |
| `words` | English words in rows from 20,000 other names (67.24%) | `words/le1_rerun.py` | `le1_rerun.json` |
| `expect` | Pattern hits expected by chance | `chain/scan9_expectation.py` | `scan9_expectation_v8261.json` |
| `power` | What excess the 2011 holdout could detect | `holdout/holdout_power.py` | `holdout_power_v8261.json` |
| `scanner` | The two scanners find planted patterns | `chain/scan9.py`, `holdout/holdout_2011.py` | self-check |
| `shuffle` | When a plain shuffle gives wrong error rates | `calibration/stress.py` | `stress.json` |
| `exact` | Exact match counts against full enumeration | `calibration/check.py` | self-check |
| `rewire200` | Rewiring test, first 200 graphs | `rewiring/rewire_10000.py` | `rewire_200.json` |
| `holm` | Correction for the number of tests | `rewiring/multiplicity.py` | `multiplicity.json` |

## Chain: needs the public files (0.9 GB)

```bash
python3 data/fetch_chain.py            # resumes; checks each of the 2,178 files against data/MANIFEST.txt
python3 data/fetch_chain.py --check    # checks only
```

| Name | Question | Script | Stored result |
|---|---|---|---|
| `verify` | Every header, proof of work, Merkle root and transaction id | `chain/verify_chain.py` | `chain_verification.json`, `chain_dedupe.json`, `tx_accounting.json`, `chain_coverage.json` |
| `scan` | Nine byte forms of 2,354,411 in every block | `chain/scan9.py` | `scan9_2009_2011.json` |
| `holdout` | 2011 holdout against 10,000 random patterns | `holdout/holdout_v826.py` | `holdout_2011_v822controls.json` |
| `ancestry` | Family tree of the two transactions of 2010 | `chain/ancestry_check.py` | `../results/item4_chain.json` |
| `graph` | Transaction graph of heights 0–100,409 | `rewiring/build_graph.py` | `graph.npz` |

The files cover heights 0–160,189 (2,124,780 transactions). The last 153 blocks are from 1 January 2012. The years 2009 to 2011
are heights 0–160,036: 160,037 blocks and 2,119,779 transactions.

## Long: about 100 CPU minutes

| Name | Question | Script | Stored result |
|---|---|---|---|
| `rewire` | Rewiring test of A and B, 10,000 graphs | `rewiring/rewire_10000.py` | `rewire_10000.json` |
| `matched` | The same test on 80 ordinary transactions | `rewiring/rewire_matched_controls.py` | `rewire_matched_controls.json` |

The result does not depend on the number of workers. The seeds are in the scripts.

## How to read the results

- The rules were chosen after the letters and the timestamp were seen. The rates describe the rules, not an intention.
- The first control in `le1_rerun.json` (letter shuffles, 100%) cannot fail. The paper withdraws it. It is kept for the record.
- Rewiring: 20 of 20 real pairs matched on chain length also give p < 0.01 for shared ancestors. Without that match it is 7 of 20.
  The small p-value of A and B is therefore not special to them.
- `rewiring/p_values.json` lists the 515 registered tests as input. Its four rewiring rows hold the first run with 200 graphs.

## Name lists

`names/letter_sums.json` holds only the letter sums (A = 1) of two groups of real people from Wikidata. That is enough to rebuild
the rates of the name rule exactly. The names themselves are not published, so `iam_paths_C1.json` and `iam_paths_C2.json` are the
only two stored results that cannot be rebuilt from this repository. With your own lists:

```bash
python3 names/fetch_names.py C2 C2.json       # Wikidata changes: expect slightly different counts
python3 names/iam_paths.py C2.json out.json
```

SHA-256 of the lists used: C1 `a678b16e95e8924018b0bb2041fa2cd0ea2db71113628bd338e63d6ea9b7af7c`,
C2 `96fb160af58b7eae0329c8e8887271ee9203555f56855876a57c413939f0392c` (fetched on 13 December 2026).

## Licences of the data

- **Chain data:** FairOnChain (CC BY-SA 4.0; Tovanich et al., "SoK: Unified Blockchain Data Structure", BCCA 2025,
  doi 10.1109/BCCA66705.2025.11229695), <https://files.deepmining.ch/files/bitcoin/raw/>. `rewiring/graph.npz`,
  `chain/matched_transactions.json` and the chain result files derive from it and are available under CC BY-SA 4.0. `graph.npz` is a
  changed form: it keeps heights, counts, values and parent links only.
- **Word list:** `words/american-english` is the Debian `wamerican` list, unchanged. See `words/american-english.LICENSE.txt`.
