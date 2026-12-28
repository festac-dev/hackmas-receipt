# Hack-mas submission form — paste-ready draft (checked 2026-12-27)

Deadline: before midnight PST Fri 2027-01-01 = 2027-01-02 09:00 WAT.
Rules (fly.io/hackmas): agent on a Sprite + at least one Sprites
connector; share post on X/Bluesky/LinkedIn/Reddit tagging @flydotio;
submit code link + demo link + short description. One entry.
DO NOT SUBMIT until the demo URL answers unauthenticated (runbook §6).
Updated 2026-12-28: code link synced to the 49-test build and the
exact X post URL recorded below. Demo public access is the one
remaining [MISSING] item.

## Fields

Email: festaccodes@gmail.com
Name: Festus Joseph

Title: Receipt Sprite — a receipt-checking agent with a memory

Description (long, if the form allows):
Receipt Sprite is a persistent agent running on a Fly.io Sprite that
checks receipts before you reimburse, refund, or record them. Paste a
receipt as JSON (or plain receipt text) and it verifies the arithmetic
(items + tax = total, in integer minor units), flags future dates,
negative prices, odd currencies and amounts that don't match what was
approved — and because the Sprite remembers every receipt it has
checked, submitting the same receipt twice gets flagged as a
duplicate. That memory is the product: the ledger lives with the
agent in its sandbox, no database to provision. It uses a read-only
Fly.io Machines Sprites connector through the connector gateway
(credential held by the Fly org, never on the Sprite) to verify its
own deployment via /connector-check. Deterministic rules only — no
model guessing at arithmetic. It can also issue an HMAC-SHA256 signed
credential attesting a receipt's hash and server-computed verdict
(fail-closed without a signing secret); honestly, HMAC verification
needs the shared secret or the server's verify endpoint — it is not
public-key, so the public cannot verify offline. Python standard
library only, 49 tests.

Description (short, 1–2 sentences, if the form asks for that):
Receipt Sprite lives on a Fly.io Sprite and checks receipts before
reimbursement: arithmetic, dates, approved-amount matching, and —
because it remembers every receipt in its sandbox ledger — duplicate
claims. It verifies its own deployment through a read-only Fly
Machines Sprites connector, with the credential held off the Sprite.

Connector used: Fly.io Machines (read-only, via Sprites connector gateway)

Code link: https://github.com/festac-dev/hackmas-receipt
  (49-test signed-credential build, including
  receipt_sprite/credential.py; synced 2026-12-28.)

Demo link: https://hackmas-receipt-camz4.sprites.app/
  [MISSING until public: currently 302 to Fly auth. Paste only after
  runbook §6 unauthenticated checks pass. Try-it paths: / (UI),
  /demo, /health, /connector-check]

Social post: https://x.com/i_am_festac/status/2137176423726977243
  (X post tagging @flydotio, verified live 2026-12-27.)

## Final check against the rules

- Code link: present, synced to the 49-test build (above).
- Demo link: present, public-access pending (above).
- Short description: ready (both lengths).
- Sprite + connector: Sprite exists; connector must show
  `"status": "ok"` on the public /connector-check before claiming it.
  If it shows not-configured/restricted at submit time, fix the
  connector grant or do not submit — the connector is mandatory.
- Share post: live; exact URL recorded (above).
- Nothing else mandatory is known; if the live form shows extra
  required fields (e.g. connector name, team size, country), fill
  from this file / Festus — do not invent.
