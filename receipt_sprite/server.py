"""Stdlib HTTP front door: GET /health, /demo; POST /check, /parse-text,
/convert, /credential, /verify-credential (HMAC, see credential.py)."""
from __future__ import annotations
import hmac, json, os, subprocess, threading, time, urllib.request, urllib.error
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from .agent import ReceiptSprite
from .textparse import parse_receipt_text
from .checker import check as _check
from .fx import convert as fx_convert
from .credential import issue_credential, verify_credential, CredentialError

sprite = ReceiptSprite(os.environ.get("LEDGER_PATH", "ledger.json"))
_lock = threading.Lock()  # sprite.handle mutates ledger/history files
_hits = {}  # ip -> [timestamps], simple in-memory rate limit
def _rate_ok(ip, limit=120, window=60):
    now = time.time(); hits = [x for x in _hits.get(ip, []) if now - x < window]
    hits.append(now); _hits[ip] = hits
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
<title>Receipt Sprite demo</title><style>body{font-family:system-ui;background:#101418;color:#e8eef4;max-width:780px;margin:40px auto;padding:0 20px}
.badge{border:1px solid #7fd4ff;color:#a8e2ff;border-radius:999px;padding:4px 12px;display:inline-block}
textarea{width:100%;box-sizing:border-box;background:#18202a;color:#fff;border:1px solid #33506b;border-radius:12px;padding:12px}
button{background:#7fd4ff;border:0;border-radius:999px;padding:12px 22px;font-weight:700;cursor:pointer}
pre{white-space:pre-wrap;background:#18202a;padding:16px;border-radius:12px}</style>
<h1>Receipt Sprite</h1><p><span class=badge>Receipt Sprite on Fly.io Sprites; text parser, no OCR</span></p>
<p>Paste receipt text (from OCR, email, or typing). It parses, then checks the arithmetic.</p>
<textarea id=t rows=9>Corner Store
2026-12-20
2 x Coffee 9.00
Bagel 3.25
Tax 0.98
Total $13.23
Ref: DEMO-1</textarea><p><button id=b>Parse + check</button></p><pre id=o></pre>
<script>b.onclick=async()=>{const r=await fetch('/parse-text',{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({text:t.value})});o.textContent=JSON.stringify(await r.json(),null,2)};</script></html>"""

class Handler(BaseHTTPRequestHandler):
    def _send(self, code, obj):
        body = json.dumps(obj, indent=2).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cache-Control", "no-store")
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
            if not _rate_ok(self.client_address[0], limit=30):
                return self._send(429, {"error": "rate limited"})
            if not self._token_ok():
                return self._send(401, {"error": "token required"})
            self._send(200, connector_check())
        elif self.path == "/history":
            if not self._token_ok():
                return self._send(401, {"error": "token required"})
            self._send(200, {"history": sprite.history[-50:],
                             "note": "summaries only; full receipts are not stored"})
        elif self.path == "/demo":
            # Non-mutating: a GET must not write the ledger/history.
            out = _check(DEMO); out["remembered"] = len(sprite.seen)
            out["note"] = "demo only; nothing was stored. POST /check to record."
            self._send(200, out)
        else:
            self._send(404, {"error": "try /health, /demo, POST /check"})
    def do_POST(self):
        if not _rate_ok(self.client_address[0]):
            return self._send(429, {"error": "rate limited"})
        if self.path not in ("/check","/parse-text","/convert","/credential","/verify-credential"):
            return self._send(404, {"error": "POST /check, /parse-text, /convert, /credential or /verify-credential"})
        token = os.environ.get("SPRITE_TOKEN")
        if token and not hmac.compare_digest(self.headers.get("Authorization",""), f"Bearer {token}"):
            return self._send(401, {"error": "write token required"})
        try:
            length = int(self.headers.get("Content-Length", 0))
        except ValueError:
            return self._send(400, {"error": "bad Content-Length"})
        if length < 0 or length > 1_000_000:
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
            result = _check(receipt)
            try:
                cred = issue_credential(receipt, result)
            except CredentialError as e:
                return self._send(503, {"error": str(e)})
            return self._send(200, {"credential": cred, "check": result,
                "note": "HMAC-signed; verification needs the shared secret "
                        "or POST /verify-credential here. Not public-key."})
        if self.path == "/verify-credential":
            if not os.environ.get("RECEIPT_SIGNING_SECRET"):
                return self._send(503, {"error": "signing secret not configured; cannot verify"})
            receipt = msg.get("receipt")
            if "receipt" in msg and not isinstance(receipt, dict):
                return self._send(400, {"error": "receipt must be an object when given"})
            valid = verify_credential(msg.get("credential"), receipt=receipt)
            return self._send(200, {"valid": valid})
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
