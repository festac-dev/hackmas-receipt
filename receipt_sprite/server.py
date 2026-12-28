"""Stdlib HTTP front door.

GET  /  /health  /demo  /connector-check  /public-key
     /.well-known/receipt-sprite-key.json
POST /check  /parse-text  /convert  /credential  /verify-credential

Credentials are Ed25519-signed (v2, offline-verifiable against
/public-key); legacy HMAC v1 credentials still verify here.
Abuse guards (public demo stays frictionless for judges): per-IP
rate limits (writes 30/min, credential issuing 20/min, connector
check 30/min), 64 KiB body cap, receipt item/text caps, /history
requires the write token and is never public.
"""
from __future__ import annotations
import hmac, json, os, subprocess, threading, time, urllib.request, urllib.error
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from .agent import ReceiptSprite
from .textparse import parse_receipt_text
from .checker import check as _check
from .fx import convert as fx_convert
from .credential import (issue_credential, verify_credential,
                         issue_credential_v2, verify_credential_v2,
                         signing_public_key, public_key_fingerprint,
                         CredentialError)

sprite = ReceiptSprite(os.environ.get("LEDGER_PATH", "ledger.json"))
_lock = threading.Lock()  # sprite.handle mutates ledger/history files
_hits = {}  # (bucket, ip) -> [timestamps], in-memory rate limits
MAX_BODY = 65_536          # 64 KiB: receipts are small; anything bigger is abuse
MAX_ITEMS = 200
MAX_TEXT = 20_000
def _rate_ok(ip, limit=30, window=60, bucket="write"):
    now = time.time()
    key = (bucket, ip)
    hits = [x for x in _hits.get(key, []) if now - x < window]
    hits.append(now); _hits[key] = hits
    if len(_hits) > 10_000:  # bound memory under address churn
        _hits.clear(); _hits[key] = hits
    return len(hits) <= limit
DEMO = {"merchant": "Corner Store", "date": "2026-12-20", "currency": "USD",
        "items": [{"name": "Coffee", "qty": 2, "price": "4.50"},
                  {"name": "Bagel", "qty": 1, "price": "3.25"}],
        "tax": "0.98", "total": "13.23", "reference": "DEMO-1"}

def _connector_gateway():
    """Discover the Sprites connector gateway for the Fly Machines API.

    Sprites connectors keep the credential in the org, off the Sprite:
    the agent calls connector.gateway_base_url with NO Authorization
    header and the gateway adds the credential (docs.fly.io Sprites 2
    connectors). Discovery is `sprite-env connectors find <host>`.
    Returns (gateway_base_url | None, match_status)."""
    override = os.environ.get("RECEIPT_CONNECTOR_GATEWAY_URL")
    if override:
        return override.rstrip("/"), "connected"
    try:
        out = subprocess.run(
            ["sprite-env", "connectors", "find", "api.machines.dev"],
            capture_output=True, text=True, timeout=10)
        data = json.loads(out.stdout or "{}")
    except Exception:
        return None, "unavailable"
    if not isinstance(data, dict):
        return None, "unavailable"
    match = data.get("match") or "none"
    conn = data.get("connector") or {}
    gateway = conn.get("gateway_base_url") if isinstance(conn, dict) else None
    if match == "connected" and isinstance(gateway, str) and gateway:
        return gateway.rstrip("/"), match
    return None, match

def connector_check():
    """Use the read-only Fly Machines Sprites connector, if connected.

    Honest states: not-configured (no gateway: connector not connected
    to this Sprite, or not running on a Sprite), ok, error. No token
    is read from the environment and none is ever returned; the
    gateway URL itself (which carries a connection id) is not returned
    either."""
    gateway, match = _connector_gateway()
    if not gateway:
        return {"connector": "fly-machines", "status": "not-configured",
                "match": match,
                "detail": "no connector gateway for api.machines.dev; "
                          "connect it and grant this Sprite access"}
    path = "/apps" if gateway.endswith("/v1") else "/v1/apps"
    req = urllib.request.Request(
        f"{gateway}{path}?org_slug=festus-joseph",
        headers={"Accept": "application/json"})  # no Authorization: gateway adds it
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            apps = json.loads(r.read() or b"[]")
        return {"connector": "fly-machines", "status": "ok", "match": match,
                "apps_visible": len(apps) if isinstance(apps, list) else None}
    except urllib.error.HTTPError as e:
        return {"connector": "fly-machines", "status": "error", "http": e.code}
    except Exception as e:  # network etc. — report type only, no secrets
        return {"connector": "fly-machines", "status": "error", "detail": type(e).__name__}


UI="""<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<title>Receipt Sprite — a receipt-checking agent with a memory</title>
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 240 240'%3E%3Crect width='240' height='240' rx='48' fill='%230d1117'/%3E%3Cpath d='M70 36h100v168l-12-10-13 10-13-10-12 10-13-10-12 10-13-10-12 10z' fill='%23161b22' stroke='%232f81f7' stroke-width='6'/%3E%3Ccircle cx='158' cy='158' r='34' fill='%230d1117' stroke='%233fb950' stroke-width='7'/%3E%3Cpath d='M142 158l11 11 22-24' fill='none' stroke='%233fb950' stroke-width='9' stroke-linecap='round'/%3E%3C/svg%3E">
<style>
/* Tokens (scope+when): --fs-display h1 only; --fs-title card titles;
   --fs-body default; --fs-ui buttons/badge; --fs-small meta/code only.
   --action blue = step-1 main action ONLY; status colours always pair
   with words (ok/flagged). Motion: none by design (low-RAM, judge demo);
   layout rule: one column, summary card then paste card, actions low. */
:root{color-scheme:dark;--fs-display:2.25rem;--fs-title:1.5rem;--fs-body:1rem;--fs-ui:.94rem;--fs-small:.84rem;--action:#2f81f7;--ink:#e8eef4;--dim:#9fb3c8;--line:#30363d;--panel:#161b22;--ground:#0d1117}
*{box-sizing:border-box}
body{font-family:system-ui,-apple-system,sans-serif;background:var(--ground);color:var(--ink);max-width:820px;margin:0 auto;padding:32px 20px 60px;line-height:1.55;font-size:var(--fs-body)}
h1{font-size:var(--fs-display);margin:.2em 0;line-height:1.12}h2{font-size:var(--fs-title);margin:.2em 0 .5em}.sub{color:var(--dim);max-width:62ch}
.badge{border:1px solid var(--line);color:var(--dim);border-radius:999px;padding:6px 12px;display:inline-block;font-size:var(--fs-ui)}
.card{background:var(--panel);border:1px solid var(--line);border-radius:16px;padding:20px;margin:18px 0}
textarea{width:100%;background:var(--ground);color:#fff;border:1px solid var(--line);border-radius:12px;padding:12px;font:var(--fs-ui) ui-monospace,monospace}
button{background:var(--action);color:#fff;border:0;border-radius:999px;padding:14px 22px;min-height:48px;font-size:var(--fs-ui);font-weight:650;cursor:pointer;margin:0 8px 8px 0}
button:active{transform:scale(.98)}
button.ghost{background:transparent;border:1px solid var(--line);color:var(--ink)}
button:focus-visible,a:focus-visible,textarea:focus-visible{outline:2px solid var(--action);outline-offset:3px}
pre{white-space:pre-wrap;word-break:break-word;background:var(--ground);border:1px solid var(--line);padding:16px;border-radius:12px;font-size:var(--fs-small);min-height:60px}
.ok{color:#3fb950}.flagged{color:#d29922}.rejected{color:#f85149}
ol{padding-left:1.3em}code{background:var(--panel);padding:1px 6px;border-radius:6px;font-size:var(--fs-small)}
a{color:#79c0ff}.small{color:var(--dim);font-size:var(--fs-small)}
@media(max-width:680px){body{padding:24px 16px 48px}button{width:100%;margin:0 0 8px}}
</style>
<span class=badge>Fly.io Sprite agent · Sprites connector · deterministic rules</span>
<h1>Receipt Sprite</h1>
<p class=sub>A receipt-checking agent that <b>remembers</b>. It lives in a persistent
Sprite sandbox, so its ledger survives between calls with no database to provision.
Same receipt twice? Flagged as a duplicate. Total bumped? Flagged, with the
arithmetic spelled out. Verdicts can be Ed25519-signed and verified offline
against the pinned <a href="/public-key">public key</a>.</p>
<div class=card><h2>Try it in 30 seconds</h2>
<ol><li><b>Check clean receipt</b> — verdict <span class=ok>ok</span>, and the Sprite remembers it.</li>
<li><b>Check it again</b> — <span class=flagged>flagged: duplicate</span>. That memory is the product.</li>
<li><b>Tampered total</b> — <span class=flagged>flagged: arithmetic mismatch</span>.</li>
<li><b>Signed credential</b> — Ed25519 credential for the clean receipt; verify it offline, no server trust needed.</li></ol>
<p><button id=clean>1 · Check clean receipt</button>
<button id=again class=ghost>2 · Check it again</button>
<button id=tamper class=ghost>3 · Tampered total</button>
<button id=cred class=ghost>4 · Signed credential</button></p>
<pre id=o>Nothing checked yet. Tap step 1 — one tap, verdict in seconds, and the Sprite remembers it for step 2. Each step is a real call to this Sprite.</pre></div>
<div class=card><h2>Paste receipt text</h2>
<p class=small>Sample receipt below — invented, labelled, edit or replace it with your own. From OCR, email, or typing. It parses, then checks. (Text only — it does not read images.)</p>
<textarea id=t rows=8>Corner Store
2026-12-20
2 x Coffee 9.00
Bagel 3.25
Tax 0.98
Total $13.23
Ref: DEMO-1</textarea>
<p><button id=parse>Parse + check</button></p></div>
<p class=small>Endpoints: <code>GET /health</code> · <code>GET /demo</code> ·
<code>GET /connector-check</code> · <code>GET /public-key</code> ·
<code>POST /check</code> · <code>POST /credential</code> ·
<code>POST /verify-credential</code>. Demo writes are rate-limited
(30/min per IP, 64 KiB cap); receipt history is never public.</p>
<script>
const receipt={merchant:"Corner Store",date:"2026-12-20",currency:"USD",
items:[{name:"Coffee",qty:2,price:"4.50"},{name:"Bagel",qty:1,price:"3.25"}],
tax:"0.98",total:"13.23",reference:"DEMO-"+Math.random().toString(36).slice(2,8)};
const o=document.getElementById("o");
async function post(path,body){o.textContent="Calling "+path+" …";
 const r=await fetch(path,{method:"POST",headers:{"content-type":"application/json"},body:JSON.stringify(body)});
 const j=await r.json();o.textContent=JSON.stringify(j,null,2);return j}
clean.onclick=()=>post("/check",{receipt});
again.onclick=()=>post("/check",{receipt});
tamper.onclick=()=>post("/check",{receipt:{...receipt,total:"23.23",reference:receipt.reference+"-T"}});
cred.onclick=async()=>{const j=await post("/credential",{receipt});
 if(j.credential){const v=await fetch("/verify-credential",{method:"POST",headers:{"content-type":"application/json"},body:JSON.stringify({credential:j.credential,receipt})}).then(r=>r.json());
 o.textContent+="

verify-credential → "+JSON.stringify(v)+"
(Or verify offline: pin /public-key, run verify_credential_offline.py from the repo.)"}};
parse.onclick=()=>post("/parse-text",{text:document.getElementById("t").value});
</script></html>"""

class Handler(BaseHTTPRequestHandler):
    def _send(self, code, obj):
        body = json.dumps(obj, indent=2).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Security-Policy", "default-src 'none'")
        self.send_header("Referrer-Policy", "no-referrer")
        self.end_headers(); self.wfile.write(body)
    def _token_ok(self):
        token = os.environ.get("SPRITE_TOKEN")
        return not token or hmac.compare_digest(
            self.headers.get("Authorization", ""), f"Bearer {token}")
    def do_GET(self):
        if self.path == "/":
            body=UI.encode(); self.send_response(200)
            self.send_header("Content-Type","text/html; charset=utf-8")
            self.send_header("Content-Length",str(len(body)))
            self.send_header("X-Content-Type-Options","nosniff")
            self.send_header("Content-Security-Policy","default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'self'; base-uri 'none'; frame-ancestors 'none'")
            self.end_headers(); self.wfile.write(body)
        elif self.path == "/health":
            self._send(200, {"ok": True, "remembered": len(sprite.seen)})
        elif self.path == "/connector-check":
            if not _rate_ok(self.client_address[0], limit=30, bucket="connector"):
                return self._send(429, {"error": "rate limited"})
            if not self._token_ok():
                return self._send(401, {"error": "token required"})
            self._send(200, connector_check())
        elif self.path == "/history":
            # Summaries of other people's receipts: token-only, even in
            # the open judging demo. No token configured = unavailable.
            if not os.environ.get("SPRITE_TOKEN") or not self._token_ok():
                return self._send(401, {"error": "token required"})
            self._send(200, {"history": sprite.history[-50:],
                             "note": "summaries only; full receipts are not stored"})
        elif self.path in ("/public-key", "/.well-known/receipt-sprite-key.json"):
            pub = signing_public_key()
            if not pub:
                return self._send(503, {"error": "signing key not configured"})
            self._send(200, {"alg": "Ed25519", "public_key": pub,
                             "fingerprint_sha256": public_key_fingerprint(pub),
                             "kind": "receipt-sprite-credential", "v": 2,
                             "note": "pin this key; credentials verify offline "
                                     "with verify_credential_offline.py"})
        elif self.path == "/demo":
            # Non-mutating: a GET must not write the ledger/history.
            out = _check(DEMO); out["remembered"] = len(sprite.seen)
            out["note"] = "demo only; nothing was stored. POST /check to record."
            self._send(200, out)
        else:
            self._send(404, {"error": "try /health, /demo, POST /check"})
    def do_POST(self):
        limit = 20 if self.path == "/credential" else 30
        if not _rate_ok(self.client_address[0], limit=limit):
            return self._send(429, {"error": "rate limited; demo limit is "
                                             "30 writes/min per IP"})
        if self.path not in ("/check","/parse-text","/convert","/credential","/verify-credential"):
            return self._send(404, {"error": "POST /check, /parse-text, /convert, /credential or /verify-credential"})
        token = os.environ.get("SPRITE_TOKEN")
        if token and not hmac.compare_digest(self.headers.get("Authorization",""), f"Bearer {token}"):
            return self._send(401, {"error": "write token required"})
        try:
            length = int(self.headers.get("Content-Length", 0))
        except ValueError:
            return self._send(400, {"error": "bad Content-Length"})
        if length < 0 or length > MAX_BODY:
            return self._send(413, {"error": "body too large"})
        try:
            msg = json.loads(self.rfile.read(length) or b"{}")
        except ValueError:
            return self._send(400, {"error": "body must be JSON"})
        if not isinstance(msg, dict):
            return self._send(400, {"error": "JSON object required"})
        if self.path == "/convert":
            try:
                return self._send(200, fx_convert(msg.get("amount"), msg.get("from"), msg.get("to")))
            except (ValueError, TypeError) as e:
                return self._send(400, {"error": str(e)})
            except Exception as e:
                return self._send(502, {"error": f"FX lookup failed: {type(e).__name__}"})
        if self.path == "/parse-text":
            if not isinstance(msg.get("text", ""), str) or len(msg.get("text", "")) > MAX_TEXT:
                return self._send(413, {"error": f"text capped at {MAX_TEXT} characters"})
            try:
                parsed=parse_receipt_text(msg.get("text",""))
            except (ValueError, TypeError, AttributeError) as e:
                return self._send(400, {"error": str(e)})
            parsed["check"]=_check(parsed["receipt"]) if not parsed["missing"] else None
            return self._send(200, parsed)
        if self.path == "/credential":
            # The verdict is computed here, never taken from the client:
            # a caller must not get an "ok" credential for a bad receipt.
            receipt = msg.get("receipt")
            if not isinstance(receipt, dict):
                return self._send(400, {"error": "receipt object required"})
            if isinstance(receipt.get("items"), list) and len(receipt["items"]) > MAX_ITEMS:
                return self._send(413, {"error": f"items capped at {MAX_ITEMS}"})
            result = _check(receipt)
            try:
                cred = issue_credential_v2(receipt, result)
            except CredentialError as e:
                return self._send(503, {"error": str(e)})
            return self._send(200, {"credential": cred, "check": result,
                "note": "Ed25519-signed. Verify offline against the pinned "
                        "key at /public-key, or POST /verify-credential."})
        if self.path == "/verify-credential":
            receipt = msg.get("receipt")
            if "receipt" in msg and not isinstance(receipt, dict):
                return self._send(400, {"error": "receipt must be an object when given"})
            cred = msg.get("credential")
            if isinstance(cred, dict) and cred.get("v") == 2:
                # Pin to this issuer's key: an embedded key alone would
                # let anyone self-sign a "valid" credential.
                valid = verify_credential_v2(
                    cred, receipt=receipt,
                    pinned_public_key=signing_public_key())
                return self._send(200, {"valid": valid, "alg": "Ed25519"})
            if not os.environ.get("RECEIPT_SIGNING_SECRET"):
                return self._send(503, {"error": "signing secret not configured; cannot verify"})
            valid = verify_credential(cred, receipt=receipt)
            return self._send(200, {"valid": valid, "alg": "HMAC-SHA256 (legacy v1)"})
        receipt = msg.get("receipt")
        if isinstance(receipt, dict) and isinstance(receipt.get("items"), list) \
                and len(receipt["items"]) > MAX_ITEMS:
            return self._send(413, {"error": f"items capped at {MAX_ITEMS}"})
        with _lock:
            self._send(200, sprite.handle(msg))
    def log_message(self, *a):
        pass

if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8080"))
    host = os.environ.get("HOST", "127.0.0.1")
    # Fail closed: a public bind without a token would expose writes,
    # history and the connector check. Fly deploy sets HOST=0.0.0.0 and
    # must also set the SPRITE_TOKEN secret (see DEPLOY.md).
    if host not in ("127.0.0.1", "localhost", "::1") and not os.environ.get("SPRITE_TOKEN") \
            and os.environ.get("ALLOW_OPEN") != "1":
        raise SystemExit("refusing public bind without SPRITE_TOKEN (set it, or ALLOW_OPEN=1 to override)")
    print(f"Receipt Sprite on {host}:{port}")
    ThreadingHTTPServer((host, port), Handler).serve_forever()
