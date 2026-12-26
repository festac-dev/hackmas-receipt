# Hack-mas submission form draft

Title: Receipt Sprite — a receipt-checking agent with a memory

Description:
Receipt Sprite is a persistent agent running on a Fly.io Sprite that
checks receipts before you reimburse, refund, or record them. Paste a
receipt as JSON and it verifies the arithmetic (items + tax = total, in
integer minor units), flags future dates, negative prices, odd
currencies and amounts that don't match what was approved — and because
the Sprite remembers every receipt it has checked, submitting the same
receipt twice gets flagged as a duplicate. That memory is the product:
the ledger lives with the agent in its sandbox, no database to
provision. It uses a read-only Fly.io Machines connector (scoped to my
org, authorized only for this Sprite) to verify its own deployment via
/connector-check while serving the public demo. Deterministic rules
only — no model guessing at arithmetic. Python standard library, 14
tests.

Connector used: Fly.io Machines (read-only)
Code: [repo URL]  Demo: [sprites.app URL]

Social post draft (Festus posts, tag @flydotio):
For @flydotio Hack-mas I built Receipt Sprite: a receipt-checking agent
living on a Sprite. It catches totals that don't add up — and because
it remembers, the same receipt claimed twice gets flagged. Try it:
[demo URL] Code: [repo URL]
