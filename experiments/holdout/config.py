"""Path configuration shared by every pipeline script (no absolute paths in code).

Raw chain directory (holds <year>/<month>/<day>/blocks_*.json.xz and enriched_transactions_*.json.xz),
first match wins:
  1. --raw <dir> on the command line
  2. env SATOSHI_RAW_DIR
  3. $SATOSHI_DATA_ROOT/blockchain_2011/raw
  4. <parent folder>/data/blockchain_2011/raw  (relative to this file)
Output directory: --out <dir>, else env SATOSHI_OUT_DIR, else <parent folder>/results.
"""
import argparse
import os

HERE = os.path.dirname(os.path.abspath(__file__))
PARENT = os.path.dirname(HERE)
CONTROLS_V823 = os.path.join(HERE, "data", "holdout_2011_controls_v823.json")

# UTC calendar boundaries
TS_2009 = 1230768000   # 2009-01-01
TS_2010 = 1262304000   # 2010-01-01
TS_2011 = 1293840000   # 2011-01-01
TS_2012 = 1325376000   # 2012-01-01

GENESIS_HASH = "000000000019d6689c085ae165831e934ff763ae46a2a6c172b3f1b60a8ce26f"
GENESIS_MERKLE = "4a5e1e4baab89f3a32518a88c31bc87f618f76673e2cc77ab2127b7afdeda33b"


def raw_dir(cli=None):
    if cli:
        return os.path.abspath(cli)
    env = os.environ.get("SATOSHI_RAW_DIR")
    if env:
        return os.path.abspath(env)
    root = os.environ.get("SATOSHI_DATA_ROOT")
    if root:
        return os.path.join(os.path.abspath(root), "blockchain_2011", "raw")
    return os.path.join(PARENT, "data", "blockchain_2011", "raw")


def out_dir(cli=None):
    d = os.path.abspath(cli or os.environ.get("SATOSHI_OUT_DIR") or os.path.join(PARENT, "results"))
    os.makedirs(d, exist_ok=True)
    return d


def base_parser(desc):
    p = argparse.ArgumentParser(description=desc)
    p.add_argument("--raw", help="raw chain directory (see config.py for defaults)")
    p.add_argument("--out", help="output directory")
    p.add_argument("--workers", type=int, default=3, help="worker processes (max 4)")
    return p
