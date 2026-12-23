"""Download the public chain files of 2009-2011 and check every file against MANIFEST.txt (SHA-256).

Source: FairOnChain raw data, https://files.deepmining.ch/files/bitcoin/raw/ (CC BY-SA 4.0). 2,178 files, about 0.9 GB.
The script uses the same anonymous visitor session as the web page of that server. It resumes: good files are kept.
Usage: python3 fetch_chain.py [--dest raw] [--only 2010/10/09 ...] [--workers 2]      download, then check
       python3 fetch_chain.py --check [--dest raw]                                    check only, no network
"""
import argparse
import hashlib
import os
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
HOST = "https://files.deepmining.ch"
AGENT = {"User-Agent": "chain-file-fetch/1.0"}


def manifest(only):
    with open(os.path.join(HERE, "MANIFEST.txt"), encoding="ascii") as fh:
        rows = [line.split() for line in fh]
    rows = [(sha, int(size), path) for sha, size, path in rows]
    return [r for r in rows if not only or any(r[2].startswith(o.rstrip("/") + "/") for o in only)]


def good(path, sha, size):
    if not os.path.isfile(path) or os.path.getsize(path) != size:
        return False
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest() == sha


def visitor_session():
    req = urllib.request.Request(HOST + "/api/login", data=b"{}", headers={**AGENT, "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read().decode("ascii")


def fetch(row, dest, session):
    sha, size, rel = row
    path = os.path.join(dest, rel)
    if good(path, sha, size):
        return None
    os.makedirs(os.path.dirname(path), exist_ok=True)
    error = "unknown"
    for attempt in range(4):
        try:
            req = urllib.request.Request(f"{HOST}/api/raw/bitcoin/raw/{rel}", headers={**AGENT, "X-Auth": session["token"]})
            with urllib.request.urlopen(req, timeout=120) as r:
                body = r.read()
            if hashlib.sha256(body).hexdigest() != sha:
                return f"{rel}: the server file differs from the manifest"
            with open(path + ".part", "wb") as fh:
                fh.write(body)
            os.replace(path + ".part", path)
            return None
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            error = str(e)
            time.sleep(2 ** attempt * 2)
            if getattr(e, "code", None) == 401:
                session["token"] = visitor_session()
    return f"{rel}: {error}"


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--dest", default=os.path.join(HERE, "raw"))
    p.add_argument("--only", nargs="*", default=[])
    p.add_argument("--workers", type=int, default=2)
    p.add_argument("--check", action="store_true")
    a = p.parse_args()
    rows = manifest(a.only)
    if not rows:
        sys.exit("no manifest entry matches --only")
    if a.check:
        bad = [r[2] for r in rows if not good(os.path.join(a.dest, r[2]), r[0], r[1])]
    else:
        session, bad = {"token": visitor_session()}, []
        with ThreadPoolExecutor(min(a.workers, 4)) as pool:
            for k, err in enumerate(pool.map(lambda r: fetch(r, a.dest, session), rows), 1):
                if err:
                    bad.append(err)
                if k % 100 == 0 or k == len(rows):
                    print(f"{k}/{len(rows)} files", flush=True)
    for b in bad[:20]:
        print("BAD", b)
    print(f"{len(rows) - len(bad)} of {len(rows)} files match the manifest")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
