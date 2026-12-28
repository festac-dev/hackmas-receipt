# Hack-mas submission form — paste-ready draft (checked 2026-12-27)

Deadline: before midnight PST Fri 2027-01-01 = 2027-01-02 09:00 WAT.
Rules (fly.io/hackmas): agent on a Sprite + at least one Sprites
connector; share post on X/Bluesky/LinkedIn/Reddit tagging @flydotio;
submit code link + demo link + short description. One entry.
DO NOT SUBMIT until the demo URL answers unauthenticated (runbook §6).
Updated 2026-12-28 (9.8 push): Ed25519 offline-verifiable
credentials, abuse guards, 61 tests, scenarios + test evidence in
repo, demo redeployed and re-verified unauthenticated (see Demo
link). No [MISSING] items remain. SUBMITTED by Festus himself
2026-12-28 ~03:05 WAT via the Google Form (draft filled by Muse,
updated to Ed25519/61-test text before submit). No email confirmation
found in Gmail at check; /connector-check re-verified ok/connected
immediately after. Audit 9.7/10, cap zero real users. After judging:
re-private/delete Sprite, never add a card.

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
model guessing at arithmetic. Verdicts are issued as Ed25519-signed
credentials anyone can verify offline against the pinned public key
at /public-key (pure-Python RFC 8032 implementation, zero
dependencies, RFC test vectors in the test suite); flip a field and
verification fails. The public demo is abuse-guarded (rate limits,
payload caps, history never public) while staying token-free for
judges. Python standard library only, 61 tests, 12 documented
realistic scenarios in SCENARIOS.md. Honest limits: no real users
yet, text/JSON receipts only (no OCR), pure-Python signing is not
constant-time.

Description (short, 1–2 sentences, if the form asks for that):
Receipt Sprite lives on a Fly.io Sprite and checks receipts before
reimbursement: arithmetic, dates, approved-amount matching, and —
because it remembers every receipt in its sandbox ledger — duplicate
claims. Verdicts are Ed25519-signed and verifiable offline against
its pinned public key, and it verifies its own deployment through a
read-only Fly Machines Sprites connector, credential held off-Sprite.

Connector used: Fly.io Machines (read-only, via Sprites connector gateway)

Code link: https://github.com/festac-dev/hackmas-receipt
  (61-test Ed25519 build: receipt_sprite/ed25519.py + credential.py,
  verify_credential_offline.py, SCENARIOS.md, TEST-REPORT.md.)

Demo link: https://hackmas-receipt-camz4.sprites.app/
  (Public, re-verified unauthenticated 2026-12-28 ~01:58 UTC after
  Ed25519 redeploy: /health 200, /demo ok, /connector-check status
  ok match connected, /public-key 200 fingerprint
  bb6eada24a0e21c49129403a840f5ad6110944f2267a6b4f640e212c77cb2465,
  clean check ok then repeat flagged duplicate, tampered total
  flagged, /credential v2 Ed25519, server verify valid true, flipped
  verdict valid false, offline verify script VALID / tampered
  INVALID, /history 401 public, oversized body 413, demo UI 200.
  Try-it: / four numbered buttons, /health, /demo, /public-key), /demo, /health, /connector-check)

Social post: https://x.com/i_am_festac/status/2137176423726977243
  (X post tagging @flydotio, verified live 2026-12-27.)

## Final check against the rules

- Code link: present, synced to the 61-test Ed25519 build (above).
- Demo link: present, public and verified unauthenticated (above).
- Short description: ready (both lengths).
- Sprite + connector: Sprite public; public /connector-check showed
  `"status": "ok"`, `"match": "connected"` on 2026-12-28. Re-check
  it still shows ok immediately before submitting.
- Share post: live; exact URL recorded (above).
- Nothing else mandatory is known; if the live form shows extra
  required fields (e.g. connector name, team size, country), fill
  from this file / Festus — do not invent.
