# Project 8190: One Second

Satoshi Nakamoto, a timestamp and a letter matrix: what the patterns are, and what they are not.

Paper v8.32, 22 December 2026. STARGA, Inc. Research preprint, **not peer reviewed**.

- Paper: [`Project-8190-v8.32.pdf`](Project-8190-v8.32.pdf) (42 pages)
- Film: [One Second (1 h 05 min)](https://youtu.be/gTu4Bst94fs)

## What the paper shows

1. **The arithmetic is exact, and retrospective.** SATOSHI sums to 91 and NAKAMOTO to 90 (A = 1), so the name gives 8,190.
   The timestamp of the first Bitcoin block, 1,231,006,505, leaves 365 when divided by 8,190. On that day 11 seconds do.
   The number 365 was read from the timestamp, so the recorded second could not fail this rule.
   A second rule, chosen after we saw the data, leaves the recorded second. The name rule is not rare: 1.4% to 3.8% of names in real-name groups pass it.
2. **The name came first.** It existed before both embedded dates examined. No record explains why that second was chosen.
3. **No test identifies the author.** No validated method assigns the pseudonym to a person or a group.

With fresh dictionary names, 13,448 of 20,000 cases (67.24%) gave at least one whole-row phrase under the same broad rules.
The lead table holds 59 published leads: 9 hold as arithmetic, 21 weakened, 18 failed, 4 withdrawn, 4 superseded, 3 open.
At least 7 more leads are not published. The paper says so.

## Files

| File | Content |
|---|---|
| `Project-8190-v8.32.pdf` | The paper, 42 pages |
| `results.json` | Lead table, search ledger and chain figures of this edition |
| `results/item4_chain.json` | Ancestry check of the two 2010 transactions |
| `lib8190.py` | Letter arithmetic, with self-checks |
| [`experiments/`](experiments/) | Scripts and stored results: clock, grid, names, words, chain scans, holdout, rewiring, calibration |
| [`bitcoin/`](bitcoin/) | Bitcoin v0.1.0 source files, the Genesis block in hex, link and hash of the 2008 paper |

This repository does not rebuild the PDF: some source records are not published.

## Check it yourself

```bash
python3 -c "print(1231006505 % 8190, 1231006505 % 5915)"   # 365 365
pip install names==0.3.0 wordfreq==3.1.1
python3 lib8190.py                                         # lib8190 self-checks OK
python3 bitcoin/genesis.py                                 # rebuilds the Genesis block
python3 experiments/arithmetic/clock_and_word_pairs.py     # clock rule, 105 word pairs
python3 experiments/grid/grid_counts.py                    # column orders and paths
```

The other experiments, their data sources and commands are in [`experiments/README.md`](experiments/README.md).

## Limits

This is a retrospective investigation. Rates are rates under stated rules, not real-world probabilities. Some counts come from
earlier project records and are marked as reported.

## Disclaimer

Every reading in this work comes from stated operations on letters and numbers. Any likeness between a reading, or part of
one, and the name of a real person, company or product is coincidence. It is not a finding. For example, the letters RUHL in IAMMRUHL are not related to any person named Mattias Ruhl.
This work does not identify,
accuse or imply anything about any person, and it does not say who Satoshi Nakamoto is. It is a research preprint, not peer
reviewed, and it is not legal, financial or investment advice.

## License

Copyright © 2026 STARGA, Inc. All rights reserved. See [LICENSE](LICENSE).
Exception: `bitcoin/v0.1.0/` is MIT/X11, and data derived from the public chain files is CC BY-SA 4.0. See the README of each folder.

## Contact

ceo@star.ga
