<img src="assets/logo.svg" width="84" alt="Receipt Sprite logo">

# Receipt Sprite — a receipt-checking agent with a memory

A tiny persistent agent that checks receipts before you reimburse, refund,
or record them. Built for Fly.io Hack-mas (https://fly.io/hackmas/).

## Judge path (30 seconds)

Open the demo, press the four numbered buttons in order: clean receipt
(`ok`) → same receipt again (`flagged: duplicate` — the Sprite
remembered it) → tampered total (`flagged: arithmetic mismatch`) →
Ed25519 signed credential, verifiable offline against the pinned
[`/public-key`](https://hackmas-receipt-camz4.sprites.app/public-key).
Demo: https://hackmas-receipt-camz4.sprites.app/

![Demo flow](assets/demo-flow.svg)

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
python3 -m unittest discover -s tests    # 61 tests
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
  `/parse-text`, `/convert`, `/credential`, `/verify-credential`, `/public-key`)
- `receipt_sprite/credential.py` — Ed25519 signed credentials (v2) + legacy HMAC v1
- `receipt_sprite/ed25519.py` — RFC 8032 Ed25519, pure stdlib, RFC test vectors in tests
- `verify_credential_offline.py` — verify a credential offline, no network, no secret
- `scenarios.py` / `SCENARIOS.md` — 12 documented realistic receipt scenarios, observed results
- `TEST-REPORT.md` — generated test evidence (real run, not CI)
- `demo.py`, `examples/` — runnable demo and sample payloads
- `tests/` — 61 unit tests, all passing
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
- No real users yet; scenarios are constructed, not traction.
- No public CI (see Test evidence); pure-Python Ed25519 signing is
  not constant-time (see Signed credentials).

## More endpoints

- `POST /parse-text` — OCR-free receipt text parser plus demo UI at `/`. Paste OCR/email/manual text; it does not read images.
- Receipt history persistence (summaries only), live ECB FX conversion via Frankfurter (NGN honestly unavailable), optional `SPRITE_TOKEN` write auth.
- `receipt_sprite/split.py` — exact integer split-bill (largest-remainder), per-currency history summary, near-duplicate detection.

## Signed credentials

`POST /credential {receipt}` checks the receipt server-side (the
client cannot dictate the verdict) and returns an Ed25519-signed
credential: `{kind, v:2, alg, receipt_hash, verdict, issued_at,
public_key, signature}`. Anyone can verify it offline — no network,
no secret, no trust in this server:

```bash
curl -s https://hackmas-receipt-camz4.sprites.app/public-key   # pin this key
python3 verify_credential_offline.py credential.json \
    --public-key <hex> --receipt examples/clean.json
```

Pinning matters: a credential's embedded key alone only proves
self-consistency (anyone can self-sign). `POST /verify-credential`
pins to this issuer's key and rejects self-signed forgeries; legacy
HMAC v1 credentials still verify there. The Ed25519 seed is derived
from `RECEIPT_SIGNING_SECRET` (minimum 16 characters), so there is
no extra key material to store; no secret means issuing fails
closed with HTTP 503. Ed25519 is implemented in pure Python
(`receipt_sprite/ed25519.py`, RFC 8032, pinned to the RFC test
vectors) to keep the zero-dependency promise. Honest limit: pure
Python signing is not constant-time; a production system should use
a vetted native library. Verification involves no secrets.

## Abuse guards on the public demo

Judges need no token, so writes are guarded instead: 30 writes/min
per IP (20/min for credential issuing, 30/min for connector check),
64 KiB body cap, 200-item and 20k-character text caps, security
headers, and `/history` is token-only — other people's receipt
summaries are never public.

## Test evidence

61 tests (`python3 -m unittest discover -s tests -t .`), including
RFC 8032 vectors, credential tamper/forgery rejection, and server
guard tests. `TEST-REPORT.md` is generated from a real run — it is
evidence, not CI: this repo has no GitHub Actions workflow (the
integration cannot push workflow files), and that gap is stated
rather than papered over. `SCENARIOS.md` documents 12 realistic
receipt scenarios with observed verdicts; they are constructed
scenarios, not users.
