"""Regression (audit 2026-12-27): non-object JSON 400s; write token enforced."""
import os, threading, unittest, urllib.request, urllib.error
from http.server import HTTPServer
from receipt_sprite.server import Handler
class ServerGuards(unittest.TestCase):
    def _post(self,path,body,headers=None):
        httpd=HTTPServer(("127.0.0.1",0),Handler); port=httpd.server_address[1]
        threading.Thread(target=httpd.serve_forever,daemon=True).start()
        try:
            req=urllib.request.Request(f"http://127.0.0.1:{port}{path}",data=body,method="POST",
                headers={"content-type":"application/json",**(headers or {})})
            try:
                with urllib.request.urlopen(req,timeout=5) as r: return r.status,r.read().decode()
            except urllib.error.HTTPError as e: return e.code,e.read().decode()
        finally: httpd.shutdown()
    def test_array_body_400(self):
        code,body=self._post("/check",b"[]"); self.assertEqual(code,400); self.assertIn("JSON object required",body)
    def test_wrong_token_401(self):
        os.environ["SPRITE_TOKEN"]="audit-test-token"
        try:
            code,_=self._post("/check",b"{}",{"Authorization":"Bearer wrong"}); self.assertEqual(code,401)
            code,_=self._post("/check",b"{}",{"Authorization":"Bearer audit-test-token"}); self.assertEqual(code,200)
        finally: del os.environ["SPRITE_TOKEN"]
if __name__=="__main__": unittest.main()

class SensitiveGetGuards(unittest.TestCase):
    # Regression (2026-12-27 audit): /history + /connector-check ignored
    # SPRITE_TOKEN, leaking summaries / triggering outbound calls unauthenticated.
    def _get(self,path,headers=None):
        httpd=HTTPServer(("127.0.0.1",0),Handler); port=httpd.server_address[1]
        threading.Thread(target=httpd.serve_forever,daemon=True).start()
        try:
            req=urllib.request.Request(f"http://127.0.0.1:{port}{path}",headers=headers or {})
            try:
                with urllib.request.urlopen(req,timeout=5) as r: return r.status
            except urllib.error.HTTPError as e: return e.code
        finally: httpd.shutdown()
    def test_history_and_connector_require_token_when_set(self):
        os.environ["SPRITE_TOKEN"]="audit-test-token"
        try:
            self.assertEqual(self._get("/history"),401)
            self.assertEqual(self._get("/connector-check"),401)
            self.assertEqual(self._get("/history",{"Authorization":"Bearer "+os.environ["SPRITE_TOKEN"]}),200)
            self.assertEqual(self._get("/health"),200)
        finally: del os.environ["SPRITE_TOKEN"]

class WorkstreamDGuards(unittest.TestCase):
    # Regression (workstream D): GET /demo mutated the ledger; public bind
    # without SPRITE_TOKEN was fail-open.
    def _get(self,path):
        from http.server import ThreadingHTTPServer
        httpd=ThreadingHTTPServer(("127.0.0.1",0),Handler); port=httpd.server_address[1]
        threading.Thread(target=httpd.serve_forever,daemon=True).start()
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}{path}",timeout=5) as r:
                return r.status, r.read().decode()
        finally: httpd.shutdown()
    def test_demo_does_not_mutate(self):
        from receipt_sprite import server as srv
        before=(len(srv.sprite.seen), len(srv.sprite.history))
        code,body=self._get("/demo"); self.assertEqual(code,200)
        self.assertIn("nothing was stored",body)
        code,body=self._get("/demo"); self.assertEqual(code,200)
        self.assertEqual((len(srv.sprite.seen), len(srv.sprite.history)),before)
    def test_public_bind_without_token_refused(self):
        import subprocess, sys
        env={k:v for k,v in os.environ.items() if k not in ("SPRITE_TOKEN","ALLOW_OPEN")}
        env.update(HOST="0.0.0.0", PORT="0")
        r=subprocess.run([sys.executable,"-m","receipt_sprite.server"],env=env,
                         capture_output=True,text=True,timeout=10)
        self.assertNotEqual(r.returncode,0); self.assertIn("SPRITE_TOKEN",r.stderr+r.stdout)
