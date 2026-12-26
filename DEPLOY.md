# Fly Hack-mas deploy prep — Receipt Sprite

Deadline: 2027-01-01 23:59 Pacific = 2027-01-02 09:00 WAT.
Account ready: festaccodes@gmail.com, org festus-joseph, $1 credit, no card.
Connector ready: "Fly.io Machines (Hack-mas Receipt)", read-only,
api.machines.dev, authorized for Sprites named hackmas-receipt*.
Code now actually uses it: GET /connector-check calls the Machines API
with the injected token (env FLY_API_TOKEN / FLY_ACCESS_TOKEN /
MACHINES_API_TOKEN) and reports ok / not-configured / error, never the token.

## Steps (CLI — Sprite creation is CLI/API only)
1. Install flyctl without the tar-ownership failure:
   `curl -L https://fly.io/install.sh | sh` failed on uid/gid; retry with
   `FLYCTL_INSTALL=$HOME/.fly sh -c 'curl -L https://fly.io/install.sh | sh'`
   or download the release tarball and extract with `--no-same-owner`.
2. Push this folder to a public repo first (code link + clone into Sprite).
3. `fly auth login` as festaccodes@gmail.com
4. `fly sprites create -o festus-joseph hackmas-receipt --service http:8080`
5. `fly sprites console -o festus-joseph -s hackmas-receipt`
   Inside: clone repo, `python3 -m unittest discover -s tests` (14 tests),
   `python3 demo.py`, check connector env is injected.
6. Register service inside Sprite:
   `sprite-env service register http --port 8080 --protocol http -- python3 -m receipt_sprite.server`
   Verify: `sprite-env service status http` → Ready: true.
7. Public URL:
   `fly sprites config update -o festus-joseph hackmas-receipt --url-auth public`
   `fly sprites url -o festus-joseph hackmas-receipt`
8. Verify live: /health, /demo, POST /check clean+tampered+duplicate,
   /connector-check → status ok (proves connector use).
9. Watch $1 credit; stop/delete Sprite after judging; never add a card.

## Submission (Google form, not yet submitted)
- Email festaccodes@gmail.com, Name Festus Joseph
- Title: Receipt Sprite — a receipt-checking agent with a memory
- Description: see SUBMISSION-FORM.md
- Code link: [public repo]  Demo link: [sprites.app URL]
- Social post tagging @flydotio: draft in SUBMISSION-FORM.md.
  Festus must post it (X password forgotten; LinkedIn/Reddit/Bluesky alternatives).
