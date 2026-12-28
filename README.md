# Receipt Sprite — a receipt-checking agent with a memory

A tiny persistent agent that checks receipts before you reimburse, refund,
or record them. Built for Fly.io Hack-mas (https://fly.io/hackmas/).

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
python3 -m unittest discover -s tests    # 49 tests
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
- `receipt_sprite/server.py` — HTTP front door (`/health`, `/demo`, `/check`,
  `/parse-text`, `/convert`, `/credential`, `/verify-credential`)
- `receipt_sprite/credential.py` — HMAC-SHA256 signed receipt credentials
- `demo.py`, `examples/` — runnable demo and sample payloads
- `tests/` — 49 unit tests, all passing
- `receipt_sprite/textparse.py` / `fx.py` / `split.py` — text parser, FX, split-bill
- `Dockerfile`, `fly.toml` — deploy shape

## How it runs on a Sprite

The agent runs inside a Fly.io Sprite, a persistent sandbox, so its
receipt ledger survives between calls with no database to provision.
`GET /connector-check` discovers the read-only Fly Machines connector
through the Sprites connector gateway
(`sprite-env connectors find api.machines.dev`) and calls the gateway
with no Authorization header — the credential stays with the Fly org,
never on the Sprite. Outside a Sprite it honestly reports
`not-configured`.

Demo: https://hackmas-receipt-camz4.sprites.app/ (paths `/`, `/demo`,
`/health`, `/connector-check`). Social post:
https://x.com/i_am_festac/status/2137176423726977243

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

## More endpoints

- `POST /parse-text` — OCR-free receipt text parser plus demo UI at `/`. Paste OCR/email/manual text; it does not read images.
- Receipt history persistence (summaries only), live ECB FX conversion via Frankfurter (NGN honestly unavailable), optional `SPRITE_TOKEN` write auth.
- `receipt_sprite/split.py` — exact integer split-bill (largest-remainder), per-currency history summary, near-duplicate detection.

## Signed credentials

`POST /credential {receipt}` checks the receipt server-side (the
client cannot dictate the verdict) and returns a signed credential:
`{kind, v, receipt_hash, verdict, issued_at, signature}`.
`POST /verify-credential {credential, receipt?}` returns `{valid}`.
Both sit behind the same `SPRITE_TOKEN` guard as the other POSTs.

Signing is HMAC-SHA256 over canonical JSON with the secret in
`RECEIPT_SIGNING_SECRET` (minimum 16 characters). No secret means no
credential: issuing and verifying fail closed with HTTP 503. There is
no default secret.

Honest limit: HMAC is not a public-key signature. Whoever can verify
holds the shared secret and could also forge, so verification is for
trusted parties or via this server's `/verify-credential` — the
general public cannot verify offline. Ed25519 would fix that, but it
is not in the Python standard library and this project is stdlib-only,
so that upgrade is future work, not a claim made here.
