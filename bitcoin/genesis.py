"""Rebuild the Bitcoin Genesis block from the constants in v0.1.0 src/main.cpp and check it.

Usage: python3 bitcoin/genesis.py          (standard library only; reads genesis.json beside this file)
"""
import hashlib
import json
import os
import struct

HERE = os.path.dirname(os.path.abspath(__file__))
TIME, BITS, NONCE = 1231006505, 0x1D00FFFF, 2083236893
HEADLINE = b"The Times 03/Jan/2009 Chancellor on brink of second bailout for banks"
PUBKEY = bytes.fromhex("04678afdb0fe5548271967f1a67130b7105cd6a828e03909a67962e0ea1f61deb6"
                       "49f6bc3f4cef38c4f35504e51ec112de5c384df7ba0b8d578a4c702b6bf11d5f")


def dsha(b: bytes) -> bytes:
    return hashlib.sha256(hashlib.sha256(b).digest()).digest()


def build() -> dict:
    script_sig = bytes([4]) + struct.pack("<I", BITS) + bytes([1, 4, len(HEADLINE)]) + HEADLINE
    script_pubkey = bytes([len(PUBKEY)]) + PUBKEY + b"\xac"
    tx = (struct.pack("<I", 1) + b"\x01" + bytes(32) + b"\xff" * 4 + bytes([len(script_sig)]) + script_sig + b"\xff" * 4
          + b"\x01" + struct.pack("<Q", 50 * 10 ** 8) + bytes([len(script_pubkey)]) + script_pubkey + bytes(4))
    header = struct.pack("<I", 1) + bytes(32) + dsha(tx) + struct.pack("<III", TIME, BITS, NONCE)
    return {"header_hex": header.hex(), "coinbase_transaction_hex": tx.hex(), "coinbase_script_hex": script_sig.hex(),
            "block_hex": (header + b"\x01" + tx).hex(), "merkle_root": dsha(tx)[::-1].hex(),
            "block_hash": dsha(header)[::-1].hex(), "time": TIME, "bits": f"{BITS:08x}", "nonce": NONCE}


if __name__ == "__main__":
    got = build()
    # published constants: asserted in v0.1.0 src/main.cpp
    assert got["block_hash"] == "000000000019d6689c085ae165831e934ff763ae46a2a6c172b3f1b60a8ce26f"
    assert got["merkle_root"] == "4a5e1e4baab89f3a32518a88c31bc87f618f76673e2cc77ab2127b7afdeda33b"
    assert got["time"] % 8190 == 365
    with open(os.path.join(HERE, "genesis.json"), encoding="ascii") as fh:
        assert json.load(fh) == got, "genesis.json differs from the rebuilt block"
    print("Genesis block OK:", got["block_hash"])
