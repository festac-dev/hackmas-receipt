# Demo script (60-90 seconds, dynamic — real calls, no slides)

Live demo: https://hackmas-receipt-camz4.sprites.app/

1. **Check clean receipt** → `ok`. The Sprite records its fingerprint.
2. **Check it again** → `flagged: duplicate`. That memory, living in
   the Sprite sandbox with no database, is the product.
3. **Tampered total** (+$10) → `flagged: arithmetic mismatch`, with
   the sums spelled out.
4. **Signed credential** → Ed25519 credential for the clean receipt,
   then verification. Say the strong part plainly: anyone can verify
   this offline against the pinned `/public-key` — no server trust,
   no shared secret. Flip the verdict and it fails.
5. Paste receipt text → parse + check. Say the limit out loud:
   text only, no image OCR.

Local equivalent:

```bash
python3 -m unittest discover -s tests -t .   # 61 tests
python3 scenarios.py                          # 12 scenarios, observed
python3 -m receipt_sprite.server              # http://127.0.0.1:8080
```
