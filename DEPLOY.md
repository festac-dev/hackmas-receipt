# Deploying Receipt Sprite on a Fly.io Sprite

1. Install flyctl (https://fly.io/docs/flyctl/install/) and sign in
   with `flyctl auth login`.
2. Create or select a Sprite, clone this repository inside it, and run
   the tests: `python3 -m unittest discover -s tests -t .` (49 tests).
3. Grant the Sprite access to a read-only Fly.io Machines connector.
   The app discovers it through the Sprites connector gateway
   (`sprite-env connectors find api.machines.dev`); no token is stored
   on the Sprite.
4. Set a signing secret of at least 16 characters in
   `RECEIPT_SIGNING_SECRET` (never commit it). Without one, credential
   issuing and verification fail closed with HTTP 503.
5. Register the HTTP service on port 8080 inside the Sprite
   (`sprite-env service register http --port 8080 --protocol http`),
   then verify `/health`, `/demo`, `/connector-check`, a clean and a
   duplicate `POST /check`, and a tampered credential returning
   `{"valid": false}`.
