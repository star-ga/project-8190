# Original Bitcoin material

| Path | What it is |
|---|---|
| `v0.1.0/src/` | Source files of the first public release, January 2009 (`VERSION = 101`), unchanged |
| `v0.1.0/readme.txt`, `v0.1.0/license.txt` | The two text files of the release folder, unchanged |
| `genesis.json` | Genesis block: raw header, coinbase transaction, coinbase script and full block in hex |
| `genesis.py` | Rebuilds that block from the constants in `v0.1.0/src/main.cpp` and checks both hashes |

Run `python3 bitcoin/genesis.py`. It needs only the standard library.

**Source.** `bitcoin-0.1.0.tgz` from the Satoshi Nakamoto Institute, <https://satoshi.nakamotoinstitute.org/code/>, SHA-256
`ce9da46516e3042741224a7f9061e3181a5a4d17abba72b6e82922af3753d756`. The archive also holds `bitcoin.exe` and two DLL files.
They are not copied here. The empty folder `src/obj/` is not kept.

**Places the paper uses.** `main.cpp` 1456–1470: headline, time and nonce. `main.cpp` 1164: a block may be up to two hours ahead.
`main.cpp` 2344–2355: the time is set again during the nonce search. `src/readme.txt`, section OpenSSL: the 0.9.8h build recipe.

**Licence.** Copyright (c) 2009 Satoshi Nakamoto, MIT/X11. See `v0.1.0/license.txt`. The licence of this repository does not
apply to `v0.1.0/`.

## The paper of 2008

We did not confirm a licence that allows redistribution, so the file is not here.

- Link: <https://bitcoin.org/bitcoin.pdf> (edition of March 2009)
- SHA-256: `b1674191a88ec5cdd733e4240a81803105dc412d6c6708d53ab94fc248f4f553`
