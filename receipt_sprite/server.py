"""Stdlib HTTP front door: GET /health, GET /demo, POST /check {receipt,...}"""
from __future__ import annotations
import json, os, urllib.request, urllib.error
from http.server import BaseHTTPRequestHandler, HTTPServer
from .agent import ReceiptSprite

sprite = ReceiptSprite(os.environ.get("LEDGER_PATH", "ledger.json"))
DEMO = {"merchant": "Corner Store", "date": "2026-12-20", "currency": "USD",
        "items": [{"name": "Coffee", "qty": 2, "price": "4.50"},
                  {"name": "Bagel", "qty": 1, "price": "3.25"}],
        "tax": "0.98", "total": "13.23", "reference": "DEMO-1"}

def connector_check():
    """Use the read-only Fly Machines connector if its token is injected.
    Honest states: not-configured (no token env), ok (HTTP status), error.
    Token env names checked: FLY_API_TOKEN, FLY_ACCESS_TOKEN, MACHINES_API_TOKEN.
    Never returns the token itself."""
    token = next((os.environ[k] for k in
                  ("FLY_API_TOKEN", "FLY_ACCESS_TOKEN", "MACHINES_API_TOKEN")
                  if os.environ.get(k)), None)
    if not token:
        return {"connector": "fly-machines", "status": "not-configured",
                "detail": "no connector token in environment; authorize the hackmas-receipt Sprite"}
    req = urllib.request.Request(
        "https://api.machines.dev/v1/apps?org_slug=festus-joseph",
        headers={"Authorization": f"Bearer {token}"})
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            apps = json.loads(r.read() or b"[]")
        return {"connector": "fly-machines", "status": "ok",
                "apps_visible": len(apps) if isinstance(apps, list) else None}
    except urllib.error.HTTPError as e:
        return {"connector": "fly-machines", "status": "error", "http": e.code}
    except Exception as e:  # network etc. — report type only, no secrets
        return {"connector": "fly-machines", "status": "error", "detail": type(e).__name__}

class Handler(BaseHTTPRequestHandler):
    def _send(self, code, obj):
        body = json.dumps(obj, indent=2).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers(); self.wfile.write(body)
    def do_GET(self):
        if self.path == "/health":
            self._send(200, {"ok": True, "remembered": len(sprite.seen)})
        elif self.path == "/connector-check":
            self._send(200, connector_check())
        elif self.path == "/demo":
            self._send(200, sprite.handle({"receipt": DEMO}))
        else:
            self._send(404, {"error": "try /health, /demo, POST /check"})
    def do_POST(self):
        if self.path != "/check":
            return self._send(404, {"error": "POST /check only"})
        try:
            msg = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
        except ValueError:
            return self._send(400, {"error": "body must be JSON"})
        self._send(200, sprite.handle(msg))
    def log_message(self, *a):
        pass

if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8080"))
    print(f"Receipt Sprite on :{port}")
    HTTPServer(("0.0.0.0", port), Handler).serve_forever()
