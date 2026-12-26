"""Run: python3 demo.py  — three receipts: clean, tampered, duplicate."""
import json, os, tempfile
from receipt_sprite.agent import ReceiptSprite
from tests.test_checker import GOOD

sprite = ReceiptSprite(os.path.join(tempfile.mkdtemp(), "ledger.json"))
cases = [
    ("1. Clean receipt", {"receipt": GOOD}),
    ("2. Tampered total (13.23 -> 23.23)", {"receipt": {**GOOD, "total": "23.23", "reference": "R2"}}),
    ("3. Same clean receipt again (duplicate)", {"receipt": GOOD}),
    ("4. Wrong expected amount", {"receipt": {**GOOD, "reference": "R3"}, "expected_total": "10.00"}),
]
for name, msg in cases:
    r = sprite.handle(msg)
    print(f"\n{name}\n  verdict: {r['verdict']}\n  sprite:  {r['reply']}")
print(f"\nLedger remembers {len(sprite.seen)} receipt(s).")
