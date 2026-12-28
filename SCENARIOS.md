# Receipt scenarios — observed results

Constructed scenarios run through the real checker and agent memory (`python3 scenarios.py`). These are not users and not traction; they document rule behaviour on realistic receipt shapes.

| # | Scenario | Expected | Observed | Reasons |
|---|----------|----------|----------|---------|
| 1 | Clean expense claim | ok | ok ✓ | — |
| 2 | Same receipt claimed twice (duplicate) | flagged | flagged ✓ | duplicate receipt (fingerprint cd25dfcf45c583cc already seen) |
| 3 | Total bumped by $10 (tamper or typo) | flagged | flagged ✓ | arithmetic mismatch: items 12.25 + tax 0.98 = 13.23, receipt says 23.23 |
| 4 | Tax line dropped, total kept | flagged | flagged ✓ | arithmetic mismatch: items 12.25 + tax 0.00 = 12.25, receipt says 13.23 |
| 5 | Approved amount differs ($12.00 approved) | flagged | flagged ✓ | total 13.23, expected 12.00 |
| 6 | Wrong currency vs approval (EUR claim, USD approved) | flagged | flagged ✓ | currency EUR, expected USD |
| 7 | Future-dated receipt | flagged | flagged ✓ | date 2027-06-01 is in the future |
| 8 | Negative item price (refund line smuggled in) | flagged | flagged ✓ | negative item price (refund or tamper?) |
| 9 | Missing total (incomplete submission) | rejected | rejected ✓ | missing field: total |
| 10 | Unreadable amount (OCR garble) | rejected | rejected ✓ | unreadable amounts: not a money value: '13.2x' |
| 11 | Naira receipt, kobo-exact arithmetic | ok | ok ✓ | — |
| 12 | Quantity fraud: 3 charged, arithmetic for 2 | flagged | flagged ✓ | arithmetic mismatch: items 16.75 + tax 0.98 = 17.73, receipt says 13.23 |

12/12 scenarios behaved as expected. Ledger remembered 9 receipts.
