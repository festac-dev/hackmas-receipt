#!/usr/bin/env python3
"""Documented realistic receipt scenarios, run against the real
checker + agent memory. These are constructed scenarios, NOT users
and NOT traction: they show the rules behave on the shapes of
receipts a reimbursement desk actually sees. Output is published in
SCENARIOS.md; regenerate with: python3 scenarios.py > SCENARIOS.md
"""
import tempfile

from receipt_sprite.agent import ReceiptSprite

BASE = {"merchant": "Corner Store", "date": "2026-12-20",
        "currency": "USD",
        "items": [{"name": "Coffee", "qty": 2, "price": "4.50"},
                  {"name": "Bagel", "qty": 1, "price": "3.25"}],
        "tax": "0.98", "total": "13.23", "reference": "EXP-1001"}


def variant(**kw):
    r = {**BASE, **kw}
    return r


SCENARIOS = [
    ("Clean expense claim", {"receipt": BASE}, "ok"),
    ("Same receipt claimed twice (duplicate)",
     {"receipt": BASE}, "flagged"),
    ("Total bumped by $10 (tamper or typo)",
     {"receipt": variant(total="23.23", reference="EXP-1002")}, "flagged"),
    ("Tax line dropped, total kept",
     {"receipt": variant(tax="0", reference="EXP-1003")}, "flagged"),
    ("Approved amount differs ($12.00 approved)",
     {"receipt": variant(reference="EXP-1004"),
      "expected_total": "12.00"}, "flagged"),
    ("Wrong currency vs approval (EUR claim, USD approved)",
     {"receipt": variant(currency="EUR", reference="EXP-1005"),
      "expected_currency": "USD"}, "flagged"),
    ("Future-dated receipt",
     {"receipt": variant(date="2027-06-01", reference="EXP-1006")},
     "flagged"),
    ("Negative item price (refund line smuggled in)",
     {"receipt": variant(items=[{"name": "Coffee", "qty": 2,
                                  "price": "4.50"},
                                 {"name": "Bagel", "qty": 1,
                                  "price": "-3.25"}],
                         tax="0.98", total="6.73", reference="EXP-1007")},
     "flagged"),
    ("Missing total (incomplete submission)",
     {"receipt": {k: v for k, v in variant(reference="EXP-1008").items()
                  if k != "total"}}, "rejected"),
    ("Unreadable amount (OCR garble)",
     {"receipt": variant(total="13.2x", reference="EXP-1009")},
     "rejected"),
    ("Naira receipt, kobo-exact arithmetic",
     {"receipt": {"merchant": "Akure Market", "date": "2026-12-21",
                  "currency": "NGN",
                  "items": [{"name": "Rice 5kg", "qty": 1,
                             "price": "8500.00"},
                            {"name": "Beans 2kg", "qty": 1,
                             "price": "4200.50"}],
                  "tax": "0", "total": "12700.50",
                  "reference": "NG-2001"}}, "ok"),
    ("Quantity fraud: 3 charged, arithmetic for 2",
     {"receipt": variant(items=[{"name": "Coffee", "qty": 3,
                                  "price": "4.50"},
                                 {"name": "Bagel", "qty": 1,
                                  "price": "3.25"}],
                         reference="EXP-1010")}, "flagged"),
]


def main():
    sprite = ReceiptSprite(tempfile.mktemp(suffix=".json"))
    print("# Receipt scenarios — observed results\n")
    print("Constructed scenarios run through the real checker and "
          "agent memory (`python3 scenarios.py`). These are not "
          "users and not traction; they document rule behaviour on "
          "realistic receipt shapes.\n")
    print("| # | Scenario | Expected | Observed | Reasons |")
    print("|---|----------|----------|----------|---------|")
    passed = 0
    for i, (name, msg, expected) in enumerate(SCENARIOS, 1):
        out = sprite.handle(msg)
        ok = out["verdict"] == expected
        passed += ok
        reasons = "; ".join(out["reasons"]) or "—"
        print(f"| {i} | {name} | {expected} | {out['verdict']} "
              f"{'✓' if ok else '✗ MISMATCH'} | {reasons} |")
    print(f"\n{passed}/{len(SCENARIOS)} scenarios behaved as expected. "
          f"Ledger remembered {len(sprite.seen)} receipts.")


if __name__ == "__main__":
    main()
