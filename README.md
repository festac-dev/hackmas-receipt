# Receipt Sprite — Fly.io Hack-mas concept

A tiny persistent agent that checks receipts before you reimburse, refund,
or record them. Built locally for Fly.io Hack-mas (submit by Jan 1,
midnight PST, per the event listing at https://fly.io/hackmas/).

## The idea

Expense fraud and honest mistakes look the same on paper: a total that
doesn't add up, the same receipt claimed twice, an amount that doesn't
match what was approved. Receipt Sprite sits in a Sprite — a persistent
sandbox — and remembers every receipt it has ever checked. That memory
is the product: no database to provision, the ledger file just lives
with the agent between calls and restarts.

## What it checks

Deterministic rules only. No model guessing at arithmetic.

- Items + tax must equal the stated total (integer minor units, no
  float drift)
- Missing fields, unreadable amounts, non-positive totals: rejected
- Future dates, negative item prices, odd currency codes: flagged
- Optional expected total / expected currency (the approved amount)
- Duplicate detection by receipt fingerprint against its ledger

Verdicts: `ok`, `flagged` (with plain-English reasons), `rejected`.

## Run it

```bash
python3 demo.py                          # clean / tampered / duplicate / mismatch
python3 -m unittest discover -s tests    # 12 tests
python3 -m receipt_sprite.server         # HTTP on :8080
curl localhost:8080/health
curl -X POST localhost:8080/check -H 'Content-Type: application/json' \
  -d @examples/clean.json
curl -X POST localhost:8080/check -H 'Content-Type: application/json' \
  -d @examples/tampered.json
```

Stdlib only, Python 3.12. No dependencies to install.

## Layout

- `receipt_sprite/checker.py` — the rules engine
- `receipt_sprite/agent.py` — the agent: memory ledger + replies
- `receipt_sprite/server.py` — HTTP front door (`/health`, `/demo`, `/check`)
- `demo.py`, `examples/` — runnable demo and sample payloads
- `tests/` — 12 unit tests, all passing
- `Dockerfile`, `fly.toml.example` — deploy shape, not yet deployed

## Connector needed (blocker before submission)

This is local-only so far. To enter Hack-mas it still needs:

1. **A Fly.io account / Sprite** to run the agent on, plus whatever
   connector the event requires to wire the Sprite into the submission.
   No Fly account has been created and nothing is deployed.
2. Confirm whether Fly usage beyond the event credit needs a card on
   file. Do not add a card without Festus approving it.
3. The event asks for a public demo post (X/LinkedIn/Reddit, tagging
   @flydotio). That post must come from Festus's own account.

Once the Sprite exists: copy `fly.toml.example` to `fly.toml`, set the
real app name, deploy, point `LEDGER_PATH` at the persistent volume,
then record the demo against the live URL.

## Demo script (60 seconds, text-only friendly)

1. POST the clean receipt → `ok`, "checks out".
2. POST the tampered one (total bumped by 10) → `flagged`, arithmetic
   mismatch spelled out.
3. POST the clean receipt again → `flagged`, duplicate. The Sprite
   remembered it. That's the whole pitch: an agent with a memory,
   living in its sandbox.

## Honest limits

- Receipts arrive as structured JSON. Photo/OCR extraction is a
  separate step (Sightledger prototype) and is not wired in here.
- Duplicate detection is exact-fingerprint; a re-typed receipt with a
  different reference would not match.
- Single-file ledger; fine for a hackathon, not for concurrent writers.
