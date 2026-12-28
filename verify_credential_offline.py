#!/usr/bin/env python3
"""Verify a Receipt Sprite credential offline. No network, no secret.

Usage:
  python3 verify_credential_offline.py credential.json \
      --public-key <hex from GET /public-key> [--receipt receipt.json]

credential.json may be the credential object itself or the full
POST /credential response. Exit 0 = valid, 1 = invalid.
Pin the public key: compare its SHA-256 fingerprint with the one
published at /public-key before trusting it.
"""
import argparse
import json
import sys

from receipt_sprite.credential import (
    verify_credential_v2, public_key_fingerprint)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("credential")
    ap.add_argument("--public-key", required=True,
                    help="pinned Ed25519 public key, hex")
    ap.add_argument("--receipt", help="receipt JSON to bind the hash to")
    args = ap.parse_args()

    with open(args.credential) as f:
        data = json.load(f)
    cred = data.get("credential", data) if isinstance(data, dict) else data
    receipt = None
    if args.receipt:
        with open(args.receipt) as f:
            receipt = json.load(f)
        if isinstance(receipt, dict) and "receipt" in receipt:
            receipt = receipt["receipt"]

    print(f"pinned key fingerprint: "
          f"{public_key_fingerprint(args.public_key.lower())}")
    valid = verify_credential_v2(
        cred, receipt=receipt, pinned_public_key=args.public_key)
    print("VALID" if valid else "INVALID")
    return 0 if valid else 1


if __name__ == "__main__":
    sys.exit(main())
