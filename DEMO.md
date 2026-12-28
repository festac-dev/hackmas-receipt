# Demo script (2-3 min)

Setup (no installs beyond the runtime; stdlib/zero-dep core):

```bash
python3 -m unittest discover -s tests -t .          # tests first, on camera
python3 -m receipt_sprite.server           # then open http://127.0.0.1:8080
```

Docker alternative: `docker build -t demo . && docker run -p 8080:8080 demo`.

Script: Paste receipt text, parse+check; resubmit to show duplicate flag; convert total via live ECB rate.

Say the limit out loud: no image OCR; HMAC credential is not public-key.

Also worth showing: exact integer split-bill, per-currency history summary, and near-duplicate detection (`receipt_sprite/split.py`).
