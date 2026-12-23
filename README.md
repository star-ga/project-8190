<p align="center"><img src="figures/hero.svg" alt="Project 8190: One Second. The 4 by 7 letter grid with one path marked" width="100%"></p>

<p align="center">
  <a href="https://star.ga/research/project-8190"><b>Interactive article</b></a> &nbsp;·&nbsp;
  <a href="Project-8190-v8.32.pdf"><b>Paper (PDF, 42 pages)</b></a> &nbsp;·&nbsp;
  <a href="https://youtu.be/gTu4Bst94fs"><b>Film (1 h 05 min)</b></a> &nbsp;·&nbsp;
  <a href="experiments/README.md"><b>Experiments</b></a>
</p>

<p align="center">
  <a href="https://github.com/star-ga/project-8190-one-second/actions/workflows/reproduce.yml"><img src="https://github.com/star-ga/project-8190-one-second/actions/workflows/reproduce.yml/badge.svg" alt="reproduce"></a>
</p>

Bitcoin's first block carries one second: 18:15:05 UTC, 3 January 2009. Exact arithmetic can tie the letters of the name
Satoshi Nakamoto to that second. This repository holds the patterns, and the controls that show how little they prove.

Paper v8.32, 22 December 2026. STARGA, Inc. Research preprint, **not peer reviewed**.

## Run it

```bash
git clone https://github.com/star-ga/project-8190-one-second && cd project-8190-one-second
python3 -m venv .venv && . .venv/bin/activate && pip install -r requirements.txt
python3 reproduce.py
```

This runs 15 experiments again and compares every number with the stored result. It needs Python 3.11 or later, a C compiler
and a few minutes. The same command runs on every push (the badge above).

| Command | What it runs | Needs |
|---|---|---|
| `python3 reproduce.py` | 15 quick runs: letters, clock, grid, names, words, byte positions, power, multiplicity | a few minutes |
| `python3 reproduce.py --set chain` | 5 runs on every block and transaction of 2009–2011 | 0.9 GB download, see below |
| `python3 reproduce.py --set long` | 10,000 rewired graphs, and the same test on 80 ordinary transactions | about 100 CPU minutes |
| `python3 reproduce.py --list` | Prints all 22 runs | |
| `python3 reproduce.py --selftest` | Proves that a wrong number makes the comparison fail | |

```bash
python3 experiments/data/fetch_chain.py      # 2,178 public files, each checked by SHA-256
python3 reproduce.py --set chain
```

## What we found

### 1. The arithmetic is exact, and it was built backwards

SATOSHI adds up to 91 and NAKAMOTO to 90 (A = 1), and 91 × 90 = 8,190. The timestamp of the first block leaves 365 when divided
by 8,190. But 365 was read from that timestamp, so the recorded second could not fail.

<img src="figures/clock.svg" alt="Timeline of 3 January 2009 with the 11 seconds that pass the name rule" width="100%">

The rule is not rare for names either: 1.4% to 3.8% of the names in our groups pass it. For the second rule, 26 of 105 pairs of
headline and name words leave 365. → [`arithmetic/`](experiments/arithmetic/), [`names/`](experiments/names/)

### 2. Random names speak too

Subtract the name words and BITCOIN from each other and the letter grid at the top appears. It seems to hold English words. So do most grids.

<img src="figures/words.svg" alt="Histogram of the word control for 20,000 random name pairs" width="100%">

→ [`words/`](experiments/words/), [`grid/`](experiments/grid/)

### 3. Two matches in the 2010 chain are real bytes, in random places

One row of the grid gives 2,354,411. That number sits in a public key on 9 October 2010 and, in reverse byte order, in a
signature on 21 November 2010.

<img src="figures/bytes.svg" alt="The two input scripts of 2010, byte by byte, with the three matching bytes marked" width="100%">

→ [`chain/byte_map.py`](experiments/chain/byte_map.py)

### 4. On new data, no excess

The same pattern was counted in the 1,901,765 transactions of 2011 under a fixed rule. It is an ordinary pattern there. The test
has limits: it finds an excess of 4 times with 71% power, and it would miss a small one.

<img src="figures/holdout.svg" alt="2011 holdout: the pattern against 10,000 random patterns" width="100%">

The two transactions of 2010 also share an unusually large family tree (p = 0.0002 against 10,000 rewired graphs). That is not
special to them: 20 of 20 ordinary pairs with the same chain length give p < 0.01.
→ [`holdout/`](experiments/holdout/), [`rewiring/`](experiments/rewiring/)

### 5. No test identifies the author

The name existed before both embedded dates examined. No validated method assigns it to a person or a group. The lead table holds 59
published leads: 9 hold as arithmetic, 21 weakened, 18 failed, 4 withdrawn, 4 superseded, 3 open. At least 7 more are not published.

## What is here

```
Project-8190-v8.32.pdf   the paper
reproduce.py             runs everything and compares it with the stored results
results.json             lead table, search ledger and chain figures of this edition
lib8190.py               letter arithmetic, with self-checks
experiments/             22 runs in 8 topics, each with script, data and stored result
experiments/data/        downloader and SHA-256 list for the public chain files
bitcoin/                 Bitcoin v0.1.0 source code, the Genesis block in hex, a script that rebuilds it
figures/                 the figures above, drawn from the stored results by make_figures.py
```

Useful beyond this project: a scanner for any byte pattern in every early block with the field it falls in
([`scan9.py`](experiments/chain/scan9.py)), a full check of headers, Merkle roots and transaction ids
([`verify_chain.py`](experiments/chain/verify_chain.py)), and the transaction graph of heights 0–100,409 as one NumPy file
([`graph.npz`](experiments/rewiring/), 218,014 transactions).

## Limits

- This is a retrospective investigation. The rules were chosen after the letters and the timestamp were seen, so the rates
  describe the rules and are not real-world probabilities.
- Two name lists hold real people and are not published. Their letter sums are, and they rebuild the name-rule rates exactly. The
  name-path counts on those lists cannot be rebuilt from this repository. `census_twin.py` asks the same question on open data.
- The registry of 515 p-values is stored as input. The programs behind its code-style rows are not here.
- The PDF cannot be rebuilt from here. Some counts in it come from earlier project records and are marked as reported.

## Cite

STARGA, Inc., *Project 8190: One Second*, v8.32, 2026. See [`CITATION.cff`](CITATION.cff).
Found an error or a control we missed? Open an issue, or write to ceo@star.ga.

## Disclaimer

Every reading in this work comes from stated operations on letters and numbers. Any likeness between a reading, or part of
one, and the name of a real person, company or product is coincidence. It is not a finding. For example, the letters RUHL in
IAMMRUHL are not related to any person named Mattias Ruhl. This work does not identify, accuse or imply anything about any
person, and it does not say who Satoshi Nakamoto is. It is a research preprint, not peer reviewed, and it is not legal,
financial or investment advice.

## License

Copyright © 2026 STARGA, Inc. All rights reserved. You may read this repository, quote it and run the code to check the results.
See [LICENSE](LICENSE). Third-party parts keep their own licence: `bitcoin/v0.1.0/` is MIT/X11, data derived from the public chain
files is CC BY-SA 4.0, and the word list in `experiments/words/` has the SCOWL licence.
